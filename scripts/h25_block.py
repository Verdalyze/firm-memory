"""H25 fresh block (Claude): html, native, html, native on set R, each judged twice, resumable after a service stop.

usage: python -m scripts.h25_block STATE.json   (rerun the same command to continue the same block)
Generator and judge are pinned model ids (H25 amendment 2); llm.ask refuses a reply from any other model.
"""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from firm_memory import llm

ROUTES = ["html", "native", "html", "native"]
GENERATOR, JUDGE = "claude-sonnet-5-5", "claude-opus-5-5"
ROOT, PACK, TASKS = Path("corpus"), Path("corpus/packs/xbank-v3b.md"), Path("corpus/bench/set-r.txt")


def advance(state_path: Path, run, started, complete, judge, rejudge) -> dict:
    """Do the next undone step, repeatedly, saving state after each; a service stop leaves a resumable state."""
    state_path = Path(state_path)
    s = json.loads(state_path.read_text()) if state_path.exists() else {
        "generator": GENERATOR, "judge": JUDGE, "runs": [{"route": r, "run": None, "judged": False, "rejudge": None,
                                                          "rejudged": False} for r in ROUTES]}

    def save():
        state_path.write_text(json.dumps(s, indent=1))
    save()
    for slot in s["runs"]:
        if not slot["run"] or not complete(slot["run"]):
            since = datetime.now().isoformat()
            try:
                slot["run"] = run(slot["route"], resume=slot["run"])
            except llm.ModelCallError:
                slot["run"] = slot["run"] or started(slot["route"], since)
                save()
                raise
            if not complete(slot["run"]):
                raise RuntimeError(f"{slot['run']}: generation still incomplete after resume")
            save()
        if not slot["judged"]:
            judge(slot["run"])
            slot["judged"] = True
            save()
        if not slot["rejudge"]:
            slot["rejudge"] = rejudge(slot["run"])
            save()
        if not slot["rejudged"]:
            judge(slot["rejudge"])
            slot["rejudged"] = True
            save()
    return s


def _real():
    from firm_memory import generate, judge, perturb
    runs = ROOT / "bench" / "runs"

    def run(route, resume=None):
        return generate.run_bench(ROOT, GENERATOR, PACK, task_ids=TASKS, route=route, resume=resume)

    def started(route, since):
        found = [d.name for d in runs.iterdir() if (d / "run.json").exists()
                 and (m := json.loads((d / "run.json").read_text()))["model"] == GENERATOR
                 and m.get("route") == route and m["date"] >= since[:19]]
        return max(found) if found else None

    def complete(name):
        d = runs / name
        failed = {json.loads(l)["task"] for l in (d / "failures.jsonl").read_text().splitlines() if l.strip()} \
            if (d / "failures.jsonl").exists() else set()
        return all((d / f"{t}.jpg").exists() or t in failed for t in json.loads((d / "run.json").read_text())["tasks"])

    def judge_fn(name):
        judge.judge_run(ROOT, name, judge=JUDGE)  # skips finished jobs; raises ModelCallError on a service stop
        bad = [l for l in (runs / name / "judge_failures.jsonl").read_text().splitlines()] \
            if (runs / name / "judge_failures.jsonl").exists() else []
        print(f"{name}: judged, {len(bad)} malformed judge replies logged")

    def rejudge(name):
        if (runs / f"{name}-rejudge" / "run.json").exists():
            return f"{name}-rejudge"
        return perturb.perturb_run(ROOT, name, kind="rejudge")
    return dict(run=run, started=started, complete=complete, judge=judge_fn, rejudge=rejudge)


def main(state: str) -> None:
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    for m in (GENERATOR, JUDGE):  # preflight: both pinned models answer as themselves
        llm.ask("Reply with the single word: ok", Path("."), m, tools="")
    s = advance(Path(state), **_real())
    s["commit"] = commit
    Path(state).write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
