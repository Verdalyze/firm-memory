"""Screen local PDF spans on a common 960 point canvas. No text leaves the file."""

import sys
from collections import Counter
from pathlib import Path
from statistics import median

import pymupdf


def profile(page):
    result = heading_profile(page)
    return result[0] if result else None


def heading_profile(page):
    """Existing profile plus estimated cap top in displayed coordinates."""
    scale = 960 / page.rect.width
    h = page.rect.height
    rotation = page.rotation_matrix
    spans = [
        {**s, "bbox": pymupdf.Rect(s["bbox"]) * rotation}
        for b in page.get_text("dict", flags=0)["blocks"]
        for line in b.get("lines", [])
        for s in line["spans"]
        # Require a visible fill or stroke. OCR overlays can name unrelated fonts.
        if s["text"].strip() and s["alpha"] and s["char_flags"] & (8 | 16)
    ]
    top = [s for s in spans if s["bbox"][1] < 0.22 * h and len(s["text"].strip()) >= 5]
    body = [s for s in spans if 0.22 * h <= s["bbox"][1] < 0.89 * h]
    if not top or sum(len(s["text"].strip()) for s in body) < 150:
        return None
    heading = max(top, key=lambda s: s["size"])
    if heading["size"] * scale < 15:
        return None
    sizes = Counter()
    for s in body:
        sizes[round(s["size"] * scale, 1)] += len(s["text"].strip())
    origin = pymupdf.Point(heading["origin"]) * rotation
    return (
        heading["font"],
        heading["size"] * scale,
        heading["bbox"][0] * scale,
        sizes.most_common(1)[0][0],
    ), (origin.y - 0.716 * heading["size"]) / h


def summary(path):
    with pymupdf.open(path) as doc:
        rows = [r for page in doc if (r := profile(page))]
        if not rows:
            return path.stem, len(doc), 0
        font, n = Counter(r[0] for r in rows).most_common(1)[0]
        return (
            path.stem,
            len(doc),
            len(rows),
            font,
            n,
            *(round(median(r[i] for r in rows), 1) for i in (1, 2, 3)),
        )


if __name__ == "__main__":
    for filename in sys.argv[1:]:
        print(*summary(Path(filename)))
