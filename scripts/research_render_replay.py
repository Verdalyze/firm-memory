"""Offline H25-GPT diagnostics. No model calls or edits to historical runs."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from firm_memory import render_pptx, spec, tasks
from firm_memory.generate import real_size

ROOT = Path("corpus/bench/h25-chatgpt")


def replay(folder, task, expected, out):
    key = task["id"]
    data = json.loads((folder / f"{key}.spec.json").read_text())
    original = Path("corpus") / task["slide"]
    width, height = real_size(original)
    size = (1600, round(1600 * height / width))
    result = dict(run=folder.name, task=key, original=str(original))
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "slide.pptx"
        try:
            problems = spec.check(data, task["facts"])
            if problems:
                raise ValueError("spec failed its checks after one repair: " + "; ".join(problems[:10]))
            render_pptx.render(data, path, size)
        except (ValueError, TypeError) as exc:
            error = f"{type(exc).__name__}: {exc}"
            if error != expected:
                raise RuntimeError(f"{key}: baseline mismatch: {error}") from exc
        else:
            if expected:
                raise RuntimeError(f"{key}: expected failure")
            with ZipFile(path) as new, ZipFile(folder / f"{key}.pptx") as old:
                if new.namelist() != old.namelist() or any(new.read(n) != old.read(n) for n in old.namelist()):
                    raise RuntimeError(f"{key}: package changed")
            return dict(result, status="unchanged")

    result["error"] = expected
    slide = data["slides"][0]
    if not expected.startswith("ValueError: text does not fit") or slide["layout"] != "football_field":
        return dict(result, status="blocked")
    path = out / f"{folder.name}-{key}.pptx"
    try:
        render_pptx.render(data, path, size, horizontal_bands=True)
    except ValueError as exc:
        return dict(result, status="blocked", retry=str(exc))
    image, = render_pptx.to_png(path, out)
    return dict(result, status="exported", image=str(image))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    name = parser.parse_args().name
    if Path(name).name != name:
        parser.error("Use a new directory name under corpus/research")
    out = Path("corpus/research") / name
    out.mkdir(parents=True)
    selected = {t["id"]: t for t in tasks.load_tasks(Path("corpus"))}
    rows = []
    for index in (1, 3):
        folder = ROOT / "bench/runs" / (ROOT / f"{index}-native/run.txt").read_text().strip()
        failures = [json.loads(line) for line in (folder / "failures.jsonl").read_text().splitlines()]
        errors = {f["task"]: f["error"] for f in failures}
        keys = sorted(p.name.removesuffix(".spec.json") for p in folder.glob("*.spec.json"))
        if set(keys) != set(Path("corpus/bench/set-r.txt").read_text().splitlines()):
            raise RuntimeError("Unexpected task set")
        for key in keys:
            row = replay(folder, selected[key], errors.get(key), out)
            rows.append(row)
            if row["status"] != "unchanged":
                print(index, key, row["status"], row.get("retry", ""), flush=True)
    (out / "report.json").write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
