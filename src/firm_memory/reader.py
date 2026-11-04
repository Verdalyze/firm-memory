"""Turn board-book slide images into structured JSON with headless Claude (the user's own subscription)."""
import json
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

from .harvest import atomic_write

FIELDS = {"title": str, "title_is_action_title": bool, "slide_type": str, "chart_types": list,
          "text": str, "layout": str, "footnotes": bool, "bank": (str, type(None))}

PROMPT = """Read the image file {name} in the current directory. It is one slide of an investment-bank board presentation.
Reply with ONLY a JSON object with exactly these keys:
- "title": the slide title, verbatim ("" if none)
- "title_is_action_title": true if the title is a full sentence stating the takeaway, false if it is a topic label
- "slide_type": short label, e.g. cover, agenda, transaction overview, trading comps, precedent transactions, DCF, football field, disclaimer
- "chart_types": list of chart or table types on the slide, e.g. ["football field", "comps table"]; [] if none
- "text": all visible text, in reading order
- "layout": one or two sentences on the arrangement: title position, columns, panels, colour use, footers
- "footnotes": true if the slide has footnotes or a source line
- "bank": the adviser bank named or shown on the slide, or null"""


def parse_slide_json(text: str) -> dict:
    """First {...} object in `text`, checked against FIELDS; ValueError if absent or malformed."""
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in reply")
    try:
        data = json.loads(text[start:end + 1])
    except json.JSONDecodeError as e:
        raise ValueError(f"invalid JSON: {e}") from e
    for key, typ in FIELDS.items():
        if key not in data or not isinstance(data[key], typ):
            raise ValueError(f"missing or wrong type: {key}")
    return {k: data[k] for k in FIELDS}


def claude_runner(image: Path) -> str:
    # Slides are third-party content: only the Read tool, no MCP servers, none of the user's settings or hooks.
    cmd = ["claude", "-p", PROMPT.format(name=image.name), "--model", "haiku",
           "--tools", "Read", "--allowedTools", "Read", "--strict-mcp-config", "--setting-sources", "",
           "--output-format", "json"]
    r = subprocess.run(cmd, cwd=image.parent, capture_output=True, text=True, timeout=180)
    return json.loads(r.stdout).get("result", "") if r.stdout.strip().startswith("{") else r.stdout + r.stderr


def read_slides(root: Path, deals: int | None, workers: int = 4,
                run: Callable[[Path], str] = claude_runner) -> tuple[int, int]:
    """Write imgNNN.json beside each unread slide of the newest `deals` filings; return (ok, failed)."""
    out = Path(root) / "edgar"
    rows = [json.loads(l) for l in (out / "manifest.jsonl").read_text().splitlines()]
    accessions = sorted({(r["date"], r["accession"]) for r in rows}, reverse=True)
    keep = {a for _, a in accessions[:deals]} if deals is not None else {a for _, a in accessions}
    todo = [out / r["accession"] / Path(r["exhibit"]).stem / img
            for r in rows if r["accession"] in keep for img in r["images"]]
    todo = [p for p in todo if p.exists() and not p.with_suffix(".json").exists()]

    lock = threading.Lock()

    def one(image: Path) -> bool:
        error = ""
        for _ in range(2):  # one retry
            try:
                data = parse_slide_json(run(image))
                atomic_write(image.with_suffix(".json"), json.dumps(data, indent=1).encode())
                return True
            except (ValueError, subprocess.SubprocessError, OSError) as e:
                error = str(e)
        with lock, (out / "failures.jsonl").open("a") as f:
            f.write(json.dumps({"image": str(image.relative_to(out)), "error": error}) + "\n")
        return False

    with ThreadPoolExecutor(workers) as pool:
        results = list(pool.map(one, todo))
    return sum(results), len(results) - sum(results)
