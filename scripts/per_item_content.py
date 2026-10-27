"""E7 (docs/research, H10): judge each rubric item of a run's candidates in its own call.
Usage: uv run python scripts/per_item_content.py RUN [--root corpus] [--judge opus]. Writes <run>/per-item-content.jsonl; resumable."""
import argparse
import json
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from firm_memory import judge, llm
from firm_memory.tasks import load_tasks

p = argparse.ArgumentParser()
p.add_argument("run")
p.add_argument("--root", type=Path, default=Path("corpus"))
p.add_argument("--judge", default="opus")
a = p.parse_args()
run_dir = a.root / "bench/runs" / a.run
out = run_dir / "per-item-content.jsonl"
done = {(d["task"], d["item"]) for d in map(json.loads, out.read_text().splitlines())} if out.exists() else set()
wanted = set(json.loads((run_dir / "run.json").read_text())["tasks"])
jobs = [(t, i) for t in load_tasks(a.root) if t["id"] in wanted and t.get("approved") and (run_dir / f"{t['id']}.jpg").exists()
        for i in range(len(t["rubric"])) if (t["id"], i) not in done]


def one(job):
    t, i = job
    prompt = judge.CONTENT_PROMPT.replace("{rubric}", f"1. {t['rubric'][i]}").replace("{n}", "1")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copyfile(run_dir / f"{t['id']}.jpg", Path(tmp) / "S.jpg")
            met = judge._validate({"kind": "content"}, llm.extract_json(llm.ask(prompt, Path(tmp), a.judge)),
                                  {"rubric": [t["rubric"][i]]})["met"][0]
    except Exception as e:
        return print(t["id"], i, "failed:", e)
    with out.open("a") as f:
        f.write(json.dumps({"task": t["id"], "item": i, "judge": a.judge, "met": met}) + "\n")


with ThreadPoolExecutor(3) as ex:
    list(ex.map(one, jobs))
print(len(jobs), "items judged")
