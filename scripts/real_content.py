"""E6 (docs/research, H8): score each real slide with the unchanged content rubric prompt and judge.
Usage: uv run python scripts/real_content.py [--root corpus] [--judge opus]. Writes <root>/bench/real-content.jsonl; resumable."""
import argparse
import json
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from firm_memory import judge, llm
from firm_memory.tasks import load_tasks

p = argparse.ArgumentParser()
p.add_argument("--root", type=Path, default=Path("corpus"))
p.add_argument("--judge", default="opus")
a = p.parse_args()
out = a.root / "bench/real-content.jsonl"
done = {json.loads(l)["task"] for l in out.read_text().splitlines()} if out.exists() else set()


def one(t):
    rubric = "\n".join(f"{i}. {r}" for i, r in enumerate(t["rubric"], 1))
    prompt = judge.CONTENT_PROMPT.replace("{rubric}", rubric).replace("{n}", str(len(t["rubric"])))
    job = {"kind": "content", "order": None, "subject": "real"}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copyfile(a.root / t["slide"], Path(tmp) / "S.jpg")
            res = judge._validate(job, llm.extract_json(llm.ask(prompt, Path(tmp), a.judge)), t)
    except Exception as e:
        return print(t["id"], "failed:", e)
    with out.open("a") as f:
        f.write(json.dumps({"task": t["id"], "judge": a.judge, "subject": "real", "result": res}) + "\n")


todo = [t for t in load_tasks(a.root) if t.get("approved") and t["id"] not in done]
with ThreadPoolExecutor(3) as ex:
    list(ex.map(one, todo))
print(len(todo), "real slides scored")
