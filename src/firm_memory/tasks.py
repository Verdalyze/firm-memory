"""Benchmark tasks: facts cut from the proxy plus a model-drafted rubric, approved by a human before use."""
import json
from pathlib import Path

from .harvest import atomic_write
from .llm import ask, extract_json
from .proxy import cut_section

RUBRIC_PROMPT = """Read the image file {image} in the current directory. It is one slide of an investment-bank board presentation.
Below are the facts from the proxy statement that the slide is built on.

Facts:
{facts}

Write 10 to 15 short, self-contained yes/no criteria that a good version of this slide meets. Cover: numbers that tie to the facts, methods and ranges shown, sources or footnotes, and whether the logic of the takeaway holds.
Reply with ONLY a JSON object: {{"rubric": ["...", "..."]}}"""


def _ask(prompt: str, cwd: Path) -> str:
    return ask(prompt, cwd, "sonnet")


def new_task(root: Path, slide: Path, start: str, end: str, run=None) -> dict:
    root, slide = Path(root), Path(slide)
    info = json.loads(slide.read_text())
    acc = slide.parent.parent.name
    edgar = root / "edgar"
    row = next(r for r in map(json.loads, (edgar / "manifest.jsonl").read_text().splitlines()) if r["accession"] == acc)
    proxy = json.loads((edgar / acc / "proxy.json").read_text())
    facts = cut_section((edgar / acc / "proxy.txt").read_text(), start, end)
    image = next(p for p in slide.parent.glob(slide.stem + ".*") if p.suffix != ".json")
    reply = (run or _ask)(RUBRIC_PROMPT.format(image=image.name, facts=facts), cwd=slide.parent)
    rubric = extract_json(reply).get("rubric")
    if not isinstance(rubric, list) or not all(isinstance(c, str) for c in rubric) or not 10 <= len(rubric) <= 15:
        raise ValueError("rubric must be a list of 10 to 15 strings")
    task = {"id": f"{acc}-{slide.stem}", "accession": acc, "company": row["company"], "bank": info.get("bank"),
            "slide": str(image.relative_to(root)), "slide_type": info["slide_type"], "audience": "board",
            "facts": facts, "facts_source": proxy["url"], "start": start, "end": end,
            "rubric": rubric, "approved": False}
    (root / "bench" / "tasks").mkdir(parents=True, exist_ok=True)
    atomic_write(root / "bench" / "tasks" / f"{task['id']}.json", json.dumps(task, indent=1).encode())
    return task


def approve(root: Path, task_id: str) -> None:
    path = Path(root) / "bench" / "tasks" / f"{task_id}.json"
    task = json.loads(path.read_text())
    atomic_write(path, json.dumps({**task, "approved": True}, indent=1).encode())


def load_tasks(root: Path) -> list[dict]:
    return sorted((json.loads(p.read_text()) for p in (Path(root) / "bench" / "tasks").glob("*.json")), key=lambda t: t["id"])
