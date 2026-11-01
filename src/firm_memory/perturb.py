"""Controlled corruptions of generated slides, to test whether the judges notice (docs/research/)."""
import json
import shutil
import random
import re
import subprocess
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path

from .generate import match_real, real_size, render
from .harvest import atomic_write

_NUM = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(?![\d,]*\d)")


def _scale(m: re.Match, rng: random.Random) -> str:
    whole, frac = m.group(1), m.group(2) or ""
    value = float(whole.replace(",", "") + frac)
    if not frac and (value < 10 or 1990 <= value <= 2049):  # footnote markers and years stay
        return m.group(0)
    f = rng.uniform(0.6, 0.8) if rng.random() < 0.5 else rng.uniform(1.25, 1.5)
    new = value * f
    dec = len(frac) - 1 if frac else 0
    s = f"{new:,.{dec}f}" if "," in whole else f"{new:.{dec}f}"
    return s


def corrupt_figures(html: str, seed: int = 0, consistent: bool = False) -> str:
    """Scale every figure in visible text (not CSS or scripts) by 0.6–0.8 or 1.25–1.5, keeping its format.
    consistent=True maps equal figures to equal new figures, so the slide stays internally coherent."""
    rng, out, skip, seen = random.Random(seed), [], [0], {}

    def sub(m):
        if not consistent:
            return _scale(m, rng)
        return seen.setdefault(m.group(0), _scale(m, rng))

    class P(HTMLParser):
        def handle_starttag(self, tag, attrs):
            skip[0] += tag in ("style", "script")
            out.append(self.get_starttag_text())

        def handle_startendtag(self, tag, attrs):
            out.append(self.get_starttag_text())

        def handle_endtag(self, tag):
            skip[0] -= tag in ("style", "script") and skip[0] > 0
            out.append(f"</{tag}>")

        def handle_data(self, data):
            out.append(data if skip[0] else _NUM.sub(sub, data))

        def handle_entityref(self, name):
            out.append(f"&{name};")

        def handle_charref(self, name):
            out.append(f"&#{name};")

        def handle_comment(self, data):
            out.append(f"<!--{data}-->")

        def handle_decl(self, decl):
            out.append(f"<!{decl}>")

    p = P(convert_charrefs=False)
    p.feed(html)
    p.close()
    return "".join(out)


OFFICE_CSS = ("*{font-family:Arial,Helvetica,sans-serif!important;letter-spacing:normal!important;"
              "text-transform:none!important;border-radius:0!important;box-shadow:none!important;"
              "text-shadow:none!important;background-image:none!important}")


def office_style(html: str) -> str:
    """Same content, PowerPoint-default styling: Arial, no web flourishes. Injected last so it wins."""
    tag = f"<style>{OFFICE_CSS}</style>"
    i = html.lower().rfind("</head>")
    return html[:i] + tag + html[i:] if i >= 0 else tag + html


def degrade(jpg: Path) -> None:
    """Halve the resolution and scale back up at JPEG quality 60, in place (macOS sips, as match_real uses)."""
    w, h = real_size(jpg)
    for args in (["-z", str(h // 2), str(w // 2)], ["-z", str(h), str(w), "-s", "formatOptions", "60"]):
        subprocess.run(["sips", *args, str(jpg), "--out", str(jpg)], check=True, capture_output=True)


def perturb_run(root: Path, source: str, kind: str = "figures", seed: int = 0,
                render_fn=render, match_fn=match_real, size_fn=real_size, degrade_fn=None, palette_fn=None) -> str:
    """Copy a run with every candidate corrupted; returns the new run name."""
    root = Path(root)
    src = root / "bench/runs" / source
    meta = json.loads((src / "run.json").read_text())
    run = f"{source}-{kind}"
    dst = root / "bench/runs" / run
    dst.mkdir(parents=True)
    tasks = {t["id"]: t for t in map(json.loads, (p.read_text() for p in (root / "bench/tasks").glob("*.json")))}
    order = meta["tasks"]

    def donor(i):  # H19 control: the next task in run order from a different deal
        deal = tasks[order[i]].get("accession")
        return next(order[(i + k) % len(order)] for k in range(1, len(order) + 1)
                    if tasks[order[(i + k) % len(order)]].get("accession") != deal or k == len(order))
    for i, tid in enumerate(order):
        if not (src / f"{tid}.html").exists():
            continue
        real = root / tasks[tid]["slide"]
        w, h = size_fn(real)
        size = (1600, round(1600 * h / w))
        text = (src / f"{tid}.html").read_text()
        if kind == "rejudge" and (src / f"{tid}.jpg").exists():  # the very image judged before (also native slides)
            atomic_write(dst / f"{tid}.html", text.encode())
            shutil.copyfile(src / f"{tid}.jpg", dst / f"{tid}.jpg")
            continue
        if kind == "office-css":
            text = office_style(text)
        elif kind in ("palette-real", "palette-other"):  # H19: same slide, colours from a real banker slide
            from .palette import palette_of, recolour
            pid = tid if kind == "palette-real" else donor(i)
            text = recolour(text, (palette_fn or palette_of)(root / tasks[pid]["slide"]))
        elif kind not in ("rejudge", "degrade"):  # rejudge: identical slides, so a second judging pass measures judge noise alone
            text = corrupt_figures(text, seed, kind == "figures-consistent")
        atomic_write(dst / f"{tid}.html", text.encode())
        render_fn(dst / f"{tid}.html", dst / f"{tid}.png", size)
        match_fn(dst / f"{tid}.png", real, dst / f"{tid}.jpg")
        if kind == "degrade":  # same slide, softer image: tests whether crispness alone sways the judges
            (degrade_fn or degrade)(dst / f"{tid}.jpg")
    atomic_write(dst / "run.json", json.dumps({**meta, "run": run, "perturbation": kind, "source": source,
                                               "seed": seed, "date": datetime.now().isoformat()}, indent=2).encode())
    return run
