"""Explore raster heading ablations against reviewed public PDF headings."""

import json
from copy import copy
from hashlib import sha256
from itertools import product
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from firm_memory.style_extract import Page, _lead, _line, _segment
from scripts.type_evidence import CASES

ROOT = Path("corpus/research")


def contrast(luma, ink):
    if median(luma) >= 128:
        return ink
    return bytes(v >= 180 for v in luma)


def title(original, invert, left, short):
    p = copy(original)
    w, h = p.w, p.h
    if invert:
        p.ink = [contrast(l, m) for l, m in zip(p.L[: int(0.3 * h)], p.ink)] + p.ink[int(0.3 * h) :]
    x0, x1 = (int(0.02 * w), int(0.54 * w)) if left else (int(0.16 * w), int(0.75 * w))
    for a, b, peak in p.runs(0, int(0.3 * h), x0, x1, floor=0.02):
        if a <= 0.005 * h or b - a <= (0.008 if short else 0.018) * h or peak < 0.1 * (x1 - x0):
            continue
        start, stop = _segment(p, a, b, max(6, int(1.2 * (b - a)))) or (x0, x1)
        line = _line(p, a, b, start, stop)
        x = _lead(p, line, stop)
        return x / w, a / h


def sources():
    paths = {
        sha256(p.read_bytes()).hexdigest(): p
        for p in [*(ROOT / "design-history").glob("*.pdf"), *(ROOT / "type-26").glob("ms??.pdf")]
    }
    for i, e in enumerate(json.loads((ROOT / "design-history/observations.json").read_text())):
        yield f"H{i + 1}", paths[e["source"]], e["page"]
    for i, (book, n) in enumerate(CASES, 1):
        (src,) = ROOT.glob(f"coverage-*/{book}.pdf")
        yield f"R{i}", src, n


def matches(origin, candidates):
    if origin is None:
        return False
    x, y = origin
    return any(p is not None and abs(p[0] - x) <= 0.015 and abs(p[1] - y) <= 0.015 for p in candidates)


def run():
    import pymupdf

    from scripts.modern_type_probe import heading_profile

    flags = list(product((False, True), repeat=3))
    with TemporaryDirectory() as folder:
        dst = Path(folder) / "ink.png"
        for name, path, n in sources():
            with pymupdf.open(path) as doc:
                page = doc[n - 1]
                profile = heading_profile(page)
                if not profile:
                    continue
                (_, _, x, _), top = profile
                scale = 960 / page.rect.width
                page.get_pixmap(matrix=pymupdf.Matrix(scale, scale)).save(dst)
                image = Page(dst)
                results = [title(image, *arm) for arm in flags]

                origin = x / 960, top
                shifts = [
                    (origin[0] + dx, top + dy) for dx, dy in ((0, 0.05), (0, -0.05), (0.1, 0), (0, -0.075))
                ]
                print(
                    name,
                    "".join(str(int(matches(origin, [p]))) for p in results),
                    int(matches(origin, results)),
                    "".join(str(int(matches(offset, results[:1]))) for offset in shifts),
                    "".join(str(int(matches(offset, results))) for offset in shifts),
                    flush=True,
                )


if __name__ == "__main__":
    run()
