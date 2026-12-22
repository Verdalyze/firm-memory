"""Local, single-selection chart export. Keep separate from the memory server."""
import argparse
import io
import json
import secrets
import sys
from pathlib import Path

from .chart_range import read_range
from .mcp import Server


def _render(rows, units, title, out, timing):
    from .step_series import render_series
    render_series(rows, units, title, out, timing=timing)


def server(path, sheet, address, units, title, target, *, timing, review=None, as_of=None):
    if timing not in ("snapshot", "effective"):
        raise ValueError("Specify the meaning of each date")
    path, target = Path(path).absolute(), Path(target).absolute()
    if path.suffix.lower() != ".xlsx" or target.suffix.lower() != ".pptx" or target.exists():
        raise ValueError("Expected a workbook and a new presentation")

    def read():
        return read_range(path, sheet, address)

    if (review is None) != (as_of is None):
        raise ValueError("Review and as-of date must be supplied together")
    if review is None:
        snapshot = read()
    else:
        from .chart_review import check_review
        snapshot = check_review(review, path, sheet, address, units, timing, as_of)
    revision = secrets.token_hex(16)

    def status(args):
        if args:
            raise ValueError
        if read() != snapshot:
            return json.dumps(dict(state="changed"))
        return json.dumps(dict(state="ready", revision=revision))

    def export(args):
        if args != {"revision": revision}:
            raise ValueError
        if read() != snapshot:
            return "changed"
        buf = io.BytesIO()
        _render(snapshot, units, title, buf, timing)
        if read() != snapshot:
            return "changed"
        with target.open("xb") as stream:
            stream.write(buf.getvalue())
        return "exported"

    return Server("firm-memory-charts", "0.1", [
        dict(name="chart_status", description="Check whether the locally pinned selection is unchanged.",
             inputSchema=dict(type="object", properties={}, additionalProperties=False), fn=status),
        dict(name="export_chart", description="Write the pinned chart once to its approved local destination.",
             inputSchema=dict(type="object", properties={"revision": {"type": "string"}},
                              required=["revision"], additionalProperties=False), fn=export),
    ])


def read_brief(stream, units, timing):
    """Accept a proposed heading only when the local analyst agrees on semantics."""
    def unique(pairs):
        if len(dict(pairs)) != len(pairs):
            raise ValueError("Duplicate key")
        return dict(pairs)

    raw = stream.read(4097)
    if len(raw) > 4096:
        raise ValueError("Oversized brief")
    raw = raw.removeprefix("\ufeff").strip()
    # Accept one complete Markdown block, never extract JSON from prose.
    lines = raw.split("\n")
    if len(lines) >= 3 and lines[0].rstrip("\r") in ("```json", "```") and lines[-1] == "```":
        raw = "\n".join(lines[1:-1])
    data = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(data, dict) or set(data) != {"title", "units", "timing"}:
        raise ValueError("Expected title, units and timing")
    title = data["title"]
    if not isinstance(title, str) or not title.strip() or len(title) > 150 or not title.isprintable():
        raise ValueError("Invalid heading")
    if data["units"] != units or data["timing"] != timing:
        raise ValueError("Inconsistent units or dates")
    return title


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    parser.add_argument("--sheet", required=True)
    parser.add_argument("--range", dest="address", required=True)
    parser.add_argument("--units", required=True, choices=("fraction", "usd_m", "number"))
    parser.add_argument("--timing", required=True, choices=("snapshot", "effective"))
    parser.add_argument("--review", type=Path, help="Local selection receipt captured before this session")
    parser.add_argument("--as-of", help="Analyst-confirmed source date for the receipt")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--title", help="Serve this heading over local MCP")
    mode.add_argument("--brief", type=Path, help="Export once from a reviewed JSON brief instead of starting MCP")
    parser.add_argument("--out", dest="target", required=True)
    args = parser.parse_args()
    brief = vars(args).pop("brief")
    try:
        if brief is not None:
            with brief.open(encoding="utf-8") as stream:
                args.title = read_brief(stream, args.units, args.timing)
        session = server(**vars(args))
        if brief is not None:
            state = json.loads(session.tools["chart_status"]["fn"]({}))
            result = session.tools["export_chart"]["fn"]({"revision": state["revision"]})
            if result != "exported":
                parser.error("Selection changed during export.")
            print(result)
            return
    except Exception:
        parser.error("Check the source, review date, selected range, brief and unused output path.")
    session.run(sys.stdin, sys.stdout)


if __name__ == "__main__":
    main()
