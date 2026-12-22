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


def server(path, sheet, address, units, title, target, *, timing):
    if timing not in ("snapshot", "effective"):
        raise ValueError("Specify the meaning of each date")
    path, target = Path(path).absolute(), Path(target).absolute()
    if path.suffix.lower() != ".xlsx" or target.suffix.lower() != ".pptx" or target.exists():
        raise ValueError("Expected a workbook and a new presentation")

    def read():
        return read_range(path, sheet, address)

    snapshot = read()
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    parser.add_argument("--sheet", required=True)
    parser.add_argument("--range", dest="address", required=True)
    parser.add_argument("--units", required=True, choices=("fraction", "usd_m", "number"))
    parser.add_argument("--timing", required=True, choices=("snapshot", "effective"))
    parser.add_argument("--title", required=True)
    parser.add_argument("--out", dest="target", required=True)
    args = parser.parse_args()
    try:
        session = server(**vars(args))
    except Exception:
        parser.error("Check the workbook, visible literal range and unused output path.")
    session.run(sys.stdin, sys.stdout)


if __name__ == "__main__":
    main()
