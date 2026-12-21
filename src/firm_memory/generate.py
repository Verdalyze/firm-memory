import json
from html import escape
import os
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import partial
from pathlib import Path

from . import llm
from .harvest import atomic_write

TEMPLATE = (
    "Style: investment-banking board-book slide. White page, dark navy text and headings, one accent colour, "
    "a source footnote line at the bottom, a page number, a 'Confidential' footer, no logo. "
    "Fixed size {w}x{h} pixels."
)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
_log_lock = threading.Lock()


def build_prompt(task: dict, pack: str | None, size: tuple[int, int] = (1600, 900)) -> str:
    # Only these task fields may enter the prompt: the model must never see the answer slide.
    parts = [
        f"Design one board-book slide for {task['audience']} members about {task['company']}.",
        f"Slide type: {task['slide_type']}.",
    ]
    if pack:  # before the facts: the house standard binds, and overrides default habits
        parts.append(f"House standard (binding; follow it over any habit of your own):\n{pack}")
    parts += [f"Facts to use (use only these):\n{task['facts']}", TEMPLATE.format(w=size[0], h=size[1])]
    parts.append("Reply with one self-contained HTML file: inline CSS, no external assets, no images or fonts to download.")
    return "\n\n".join(parts)


def render(html_path: Path, png_path: Path, size: tuple[int, int] = (1600, 900)) -> None:
    chrome = os.environ.get("CHROME", CHROME)
    # Own profile per call: parallel headless runs sharing one profile hand off and exit without a screenshot.
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(
            [chrome, "--headless", f"--user-data-dir={profile}", f"--screenshot={png_path}",
             f"--window-size={size[0]},{size[1]}", "--hide-scrollbars", f"file://{Path(html_path).resolve()}"],
            check=True, capture_output=True, timeout=120,
        )
    if not Path(png_path).exists() or Path(png_path).stat().st_size == 0:
        raise RuntimeError(f"Chrome wrote no screenshot for {html_path}")


def parse_sips_size(out: str) -> tuple[int, int]:
    """(width, height) from `sips -g pixelWidth -g pixelHeight` output."""
    d = dict(l.strip().split(": ", 1) for l in out.splitlines() if ": " in l)
    return int(d["pixelWidth"]), int(d["pixelHeight"])


def real_size(real: Path) -> tuple[int, int]:
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(real)],
                         check=True, capture_output=True, text=True).stdout
    return parse_sips_size(out)


def match_real(png: Path, real: Path, out_jpg: Path) -> None:
    w, h = real_size(real)
    subprocess.run(["sips", "-z", str(h), str(w), "-s", "format", "jpeg",
                    "-s", "formatOptions", "80", str(png), "--out", str(out_jpg)],
                   check=True, capture_output=True)


def _render_native(spec, pptx, size):
    from . import render_pptx
    render_pptx.render(spec, pptx, size=size)


def _pptx_png(pptx: Path, png: Path) -> None:
    import shutil
    import tempfile
    from . import render_pptx
    with tempfile.TemporaryDirectory() as tmp:
        shutil.move(render_pptx.to_png(pptx, Path(tmp))[0], png)


def run_bench(root: Path, model: str, pack: Path | None, limit: int | None = None, workers: int = 3,
              gen=None, render_fn=render, match_fn=match_real, load=None, size_fn=real_size,
              task_ids: Path | None = None, route: str = "html", native_fn=None, png_fn=None,
              resume: str | None = None) -> str:
    if load is None:
        from .tasks import load_tasks as load  # built in parallel (Task 3)
    root = Path(root)
    if resume:  # continue a stopped run under its own recorded conditions
        meta = json.loads((root / "bench" / "runs" / resume / "run.json").read_text())
        model, route = meta["model"], meta.get("route", "html")
        pack = Path(meta["pack"]) if meta.get("pack") else None
    pack_text = Path(pack).read_text() if pack else None  # before mkdir: a bad path leaves no empty run
    tasks = load(root)
    if task_ids:  # a frozen task set (one id per line), e.g. the held-out set R
        want = [l.strip() for l in Path(task_ids).read_text().splitlines() if l.strip()]
        missing = set(want) - {t["id"] for t in tasks}
        if missing:
            raise ValueError(f"task set lists unknown tasks: {sorted(missing)}")
        tasks = [t for t in tasks if t["id"] in set(want)]
    tasks = tasks[:limit]
    if resume:
        run, run_dir = resume, root / "bench" / "runs" / resume
        by_id = {t["id"]: t for t in load(root)}
        failed = {json.loads(l)["task"] for l in (run_dir / "failures.jsonl").read_text().splitlines()
                  if l.strip()} if (run_dir / "failures.jsonl").exists() else set()
        # candidate failures stay final; only tasks never attempted to completion are tried again
        tasks = [by_id[t] for t in meta["tasks"] if not (run_dir / f"{t}.jpg").exists() and t not in failed]
    else:
        now = datetime.now()
        tag = "-native" if route == "native" else ""
        run = f"{model}-{pack.stem if pack else 'nopack'}{tag}-{now:%Y%m%d%H%M%S}"
        run_dir = root / "bench" / "runs" / run
        run_dir.mkdir(parents=True)
        atomic_write(run_dir / "run.json", json.dumps(
            {"run": run, "model": model, "pack": str(pack) if pack else None, "date": now.isoformat(),
             "route": route, "tasks": [t["id"] for t in tasks]}, indent=2).encode())
    gen = gen or partial(llm.ask, model=model, tools="")

    def _native(task, size):  # H25: the model writes a spec; our renderer draws native PowerPoint
        from . import spec as spec_mod
        tid = task["id"]
        spec, probs = spec_mod.make_spec(task, pack_text, lambda p: gen(p, cwd=run_dir))
        atomic_write(run_dir / f"{tid}.spec.json", json.dumps(spec, indent=1).encode())
        if probs:
            raise ValueError("spec failed its checks after one repair: " + "; ".join(probs[:10]))
        words = " ".join(escape(t) for t in spec_mod._strings(spec.get("slides", [])))
        atomic_write(run_dir / f"{tid}.html", f"<html><body><p>{words}</p></body></html>".encode())  # words for flaws/100
        (native_fn or _render_native)(spec, run_dir / f"{tid}.pptx", size)
        (png_fn or _pptx_png)(run_dir / f"{tid}.pptx", run_dir / f"{tid}.png")

    stopped = threading.Event()

    def one(task):
        if stopped.is_set():
            return
        tid = task["id"]
        try:
            rw, rh = size_fn(root / task["slide"])  # candidate keeps the real slide's aspect ratio
            size = (1600, round(1600 * rh / rw))
            if route == "native":
                _native(task, size)
            else:
                html = llm.extract_html(gen(build_prompt(task, pack_text, size), cwd=run_dir))
                atomic_write(run_dir / f"{tid}.html", html.encode())
                render_fn(run_dir / f"{tid}.html", run_dir / f"{tid}.png", size)
            match_fn(run_dir / f"{tid}.png", root / task["slide"], run_dir / f"{tid}.jpg")
        except llm.ModelCallError:
            stopped.set()
            raise
        except Exception as e:  # one bad task must not sink the batch
            with _log_lock, open(run_dir / "failures.jsonl", "a") as f:
                f.write(json.dumps({"task": tid, "error": f"{type(e).__name__}: {e}"}) + "\n")

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, tasks))
    return run
