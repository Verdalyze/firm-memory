"""Score-free input manifests for the H25 cross-review, and hash-verified copies into a separate judging root.

python -m scripts.h25_manifest build RUNS_DIR OUT.json RUN [RUN ...]      (task metadata from corpus/bench/tasks)
python -m scripts.h25_manifest copy MANIFEST.json SRC_RUNS_DIR DST_RUNS_DIR
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path


def _sha(p: Path):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def build(runs_dir: Path, runs: list[str], tasks: dict) -> list[dict]:
    out = []
    for run in runs:
        d = Path(runs_dir) / run
        meta = json.loads((d / "run.json").read_text())
        fails = {}
        if (d / "failures.jsonl").exists():
            for l in (d / "failures.jsonl").read_text().splitlines():
                if l.strip():
                    f = json.loads(l)
                    fails[f["task"]] = f["error"]
        for t in meta["tasks"]:
            img = _sha(d / f"{t}.jpg")
            out.append({"task": t, "accession": tasks.get(t, {}).get("accession"), "run": run,
                        "route": meta.get("route", "html"), "model": meta["model"], "image_sha256": img,
                        "html_sha256": _sha(d / f"{t}.html") if img else None,
                        "missing": None if img else fails.get(t, "no image")})
    return out


def copy_verified(manifest: list[dict], src: Path, dst: Path) -> None:
    """Copy each run's run.json and each rendered task's image and HTML; stop on any hash mismatch."""
    src, dst = Path(src), Path(dst)
    if dst.exists():  # a fresh root only: a leftover image could otherwise enter the judge jobs
        raise ValueError(f"{dst} exists; copy into a new directory")
    for run in dict.fromkeys(e["run"] for e in manifest):
        (dst / run).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src / run / "run.json", dst / run / "run.json")
    for e in manifest:
        if not e["image_sha256"]:
            continue
        for ext, key in (("jpg", "image_sha256"), ("html", "html_sha256")):
            if _sha(src / e["run"] / f"{e['task']}.{ext}") != e[key]:
                raise ValueError(f"{e['run']}/{e['task']}.{ext}: hash differs from the manifest")
            shutil.copyfile(src / e["run"] / f"{e['task']}.{ext}", dst / e["run"] / f"{e['task']}.{ext}")
            if _sha(dst / e["run"] / f"{e['task']}.{ext}") != e[key]:
                raise ValueError(f"{e['run']}/{e['task']}.{ext}: copy hash differs")


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    if cmd == "build":
        tasks = {p.stem: json.loads(p.read_text()) for p in Path("corpus/bench/tasks").glob("*.json")}
        Path(args[1]).write_text(json.dumps(build(Path(args[0]), args[2:], tasks), indent=1))
    elif cmd == "copy":
        copy_verified(json.loads(Path(args[0]).read_text()), Path(args[1]), Path(args[2]))
