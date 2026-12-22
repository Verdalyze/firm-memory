"""Exploratory cross-page raster test for recurrent wordmarks."""

from collections import defaultdict
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.type_shift import ROOT, Page, matches, sources, title


def reject(key, siblings, lower, *, guard=True):
    repeats = [body for heading, body in siblings if heading == key]
    if len(repeats) < 3:
        return False
    return not guard or (lower and len(set(repeats)) >= 3)


def strips(pix, x, y, h):
    def band(top, depth):
        i = round(top * h) * 960 + min(750, max(0, round(x * 960)))
        return b"".join(pix[j : j + 210] for j in range(i, i + round(depth * h) * 960, 960))

    return band(y, 0.035), band(y + 0.05, 0.065)


def run():
    import pymupdf as fitz

    from scripts.modern_type_probe import heading_profile

    jobs = defaultdict(list)
    for name, path, n in sources():
        jobs[path].append((name, n))
    for n in range(7, 12):
        jobs[ROOT / "design-history/9.pdf"].append((f"C{n}", n))
    with TemporaryDirectory() as folder:
        dst = Path(folder) / "image.png"
        for path, group in jobs.items():
            with fitz.open(path) as doc:
                cache = {}
                for name, n in group:
                    page = doc[n - 1]
                    profile = heading_profile(page)
                    if not profile:
                        continue
                    (_, _, x, _), top = profile
                    scale = 960 / page.rect.width
                    mat = fitz.Matrix(scale, scale)
                    page.get_pixmap(matrix=mat).save(dst)
                    image = Page(dst)
                    candidates = {title(image, *arm) for arm in product((False, True), repeat=3)} - {None}
                    choices = [candidates, [], [], [], []]
                    crops = []
                    for j in range(max(0, n - 5), min(len(doc), n + 4)):
                        sibling = doc[j]
                        if sibling.rect != page.rect:
                            continue
                        if j not in cache:
                            clip = fitz.Rect(0, 0, page.rect.width, page.rect.height * 0.42)
                            pix = sibling.get_pixmap(matrix=mat, colorspace=fitz.csGRAY, clip=clip)
                            assert pix.width == 960
                            cache[j] = pix.samples
                        if j != n - 1:
                            crops.append(cache[j])
                    for cx, cy in candidates:
                        key = strips(cache[n - 1], cx, cy, image.h)[0]
                        siblings = [strips(p, cx, cy, image.h) for p in crops]
                        lower = any(0.04 < y - cy < 0.12 for _, y in candidates)
                        shifted = [strips(p, cx + 1 / 960, cy, image.h) for p in crops]
                        aligned = []
                        for p, fallback in zip(crops, shifted, strict=True):
                            options = (strips(p, cx + offset / 960, cy, image.h) for offset in (1, 0, 2))
                            aligned.append(next((pair for pair in options if pair[0] == key), fallback))
                        for arm, windows in enumerate((siblings, siblings, shifted, aligned), 1):
                            if not reject(key, windows, lower, guard=arm != 1):
                                choices[arm].append((cx, cy))
                    print(
                        name,
                        *(
                            "".join(str(int(matches((x / 960, top + dy), cs))) for cs in choices)
                            for dy in (0, -0.075, -0.05, 0.05)
                        ),
                        flush=True,
                    )


if __name__ == "__main__":
    run()
