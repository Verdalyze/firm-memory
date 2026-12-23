"""Compactness measures and opt-in export checks for a rendered page (CM-compactness study).

Works on an ink mask (rows of 0/1) from a page image, plus optional words with boxes. Nothing in the default
pipeline calls this module. Measures: content frame (page ink box minus title and footer zones), panels by XY-cut,
internal whitespace between and inside panels, outer margin, and detail against type scale. Thresholds in
THRESHOLDS come from bank pages; see docs/research/2026-12-23-compactness.md.
"""
from __future__ import annotations

import re
from pathlib import Path

TOP, BOTTOM = 0.15, 0.90   # fixed band, used when no title or footer zone is found (AUTO-bench band)
ZONE_GAP = 0.01            # a row gap this tall (share of page height) separates title / footer from the body
TITLE_MAX, FOOTER_MIN = 0.22, 0.85
WIN_W, WIN_H, STRIDE = 0.04, 0.03, 0.01
NUM = re.compile(r"\d+(?:[.,]\d+)*")
GAP = 0.05                 # panel gap, chosen on the DT calibration set (study doc)


def mask_of(img) -> list[bytearray]:
    """(w, h, rows, n) BGR rows as fidelity._load returns them -> ink mask (min channel < 215 or chroma > 60)."""
    w, h, rows, n = img
    out = []
    for row in rows[:h]:
        m = bytearray(w)
        for x in range(w):
            b, g, r = row[x * n], row[x * n + 1], row[x * n + 2]
            lo, hi = min(r, g, b), max(r, g, b)
            m[x] = lo < 215 or hi - lo > 60
        out.append(m)
    return out


def load(path, width=400) -> list[bytearray]:
    from firm_memory import fidelity
    return mask_of(fidelity._load(Path(path), width=width))


def _runs(flags):
    """[(start, length)] of runs of False in a list of booleans."""
    runs, start = [], None
    for i, v in enumerate(list(flags) + [True]):
        if not v and start is None:
            start = i
        elif v and start is not None:
            runs.append((start, i - start))
            start = None
    return runs


def _box(mask):
    h, w = len(mask), len(mask[0])
    rows = [any(r) for r in mask]
    cols = [any(mask[y][x] for y in range(h)) for x in range(w)]
    ys = [y for y in range(h) if rows[y]]
    xs = [x for x in range(w) if cols[x]]
    return (xs[0], ys[0], xs[-1] + 1, ys[-1] + 1) if ys else (0, 0, w, h)


def content_frame(mask) -> dict:
    """Page ink box, title and footer zones, and the content frame F, as fractions of the page."""
    h, w = len(mask), len(mask[0])
    x0, y0, x1, y1 = _box(mask)
    rows = [any(r) for r in mask]
    gaps = [(s, c) for s, c in _runs(rows[y0:y1]) if c >= ZONE_GAP * h]
    gaps = [(s + y0, c) for s, c in gaps]
    title = [g for g in gaps if g[0] <= TITLE_MAX * h]
    footer = [g for g in gaps if g[0] + g[1] >= FOOTER_MIN * h]
    top = (title[0][0] + title[0][1]) / h if title else TOP
    bottom = footer[-1][0] / h if footer else BOTTOM
    if bottom <= top:  # one gap is both: keep the fixed band
        top, bottom, title, footer = TOP, BOTTOM, [], []
    return {"page": (x0 / w, y0 / h, x1 / w, y1 / h), "frame": (x0 / w, top, x1 / w, bottom),
            "title": bool(title), "footer": bool(footer),
            "outer margin": 1 - (x1 - x0) * (y1 - y0) / (w * h)}


def _split(mask, box, gx, gy):
    """Tight ink box of box, and the widest blank gap that qualifies as a cut: (direction, at, width) or None."""
    x0, y0, x1, y1 = box
    ys = [y for y in range(y0, y1) if any(mask[y][x0:x1])]
    if not ys:
        return None, None
    y0, y1 = ys[0], ys[-1] + 1
    xs = [x for x in range(x0, x1) if any(mask[y][x] for y in range(y0, y1))]
    x0, x1 = xs[0], xs[-1] + 1
    best = None
    for s, c in _runs([any(mask[y][x] for y in range(y0, y1)) for x in range(x0, x1)]):
        if c >= gx and (best is None or c > best[2]):
            best = ("side by side", x0 + s, c)
    for s, c in _runs([any(mask[y][x0:x1]) for y in range(y0, y1)]):
        if c >= gy and (best is None or c > best[2]):
            best = ("stacked", y0 + s, c)
    return (x0, y0, x1, y1), best


def _cut(mask, box, gx, gy, depth):
    box, best = _split(mask, box, gx, gy)
    if box is None:
        return []
    if depth == 0 or best is None:
        return [box]
    x0, y0, x1, y1 = box
    d, at, c = best
    parts = [(x0, y0, at, y1), (at + c, y0, x1, y1)] if d == "side by side" else [(x0, y0, x1, at), (x0, at + c, x1, y1)]
    return [b for p in parts for b in _cut(mask, p, gx, gy, depth - 1)]


def panels(mask, box, gap=GAP, depth=3):
    """Leaf blocks of a recursive XY-cut of pixel box on blank gaps >= gap (of page width / height), and the
    direction of the first cut ("single", "side by side" or "stacked")."""
    h, w = len(mask), len(mask[0])
    gx, gy = max(1, round(gap * w)), max(1, round(gap * h))
    leaves = _cut(mask, box, gx, gy, depth)
    best = _split(mask, box, gx, gy)[1]
    return leaves, best[0] if best and len(leaves) > 1 else "single"


def _integral(mask):
    h, w = len(mask), len(mask[0])
    S = [[0] * (w + 1) for _ in range(h + 1)]
    for y in range(h):
        acc, row, prev, cur = 0, mask[y], S[y], S[y + 1]
        for x in range(w):
            acc += row[x]
            cur[x + 1] = prev[x + 1] + acc
    return S


def _sum(S, x0, y0, x1, y1):
    return S[y1][x1] - S[y0][x1] - S[y1][x0] + S[y0][x0]


def _empty_share(S, boxes, w, h):
    ww, wh = max(1, round(WIN_W * w)), max(1, round(WIN_H * h))
    sx, sy = max(1, round(STRIDE * w)), max(1, round(STRIDE * h))
    n = e = 0
    for x0, y0, x1, y1 in boxes:
        for y in range(y0, y1 - wh + 1, sy):
            for x in range(x0, x1 - ww + 1, sx):
                n += 1
                e += _sum(S, x, y, x + ww, y + wh) == 0
    return e / n if n else 0.0


def measure(mask, gap=GAP) -> dict:
    """Geometry measures of one page mask: frame, panels, between / inside / frame-wide empty share, cover."""
    h, w = len(mask), len(mask[0])
    f = content_frame(mask)
    fx0, fy0, fx1, fy1 = f["frame"]
    box = (round(fx0 * w), round(fy0 * h), round(fx1 * w), round(fy1 * h))
    area = max(1, (box[2] - box[0]) * (box[3] - box[1]))
    S = _integral(mask)
    blocks, first = panels(mask, box, gap)
    in_panels = sum((b[2] - b[0]) * (b[3] - b[1]) for b in blocks)
    cw, ch = max(1, round(0.01 * w)), max(1, round(0.01 * h))
    cells = inked = 0
    for y in range(box[1], box[3], ch):
        for x in range(box[0], box[2], cw):
            cells += 1
            inked += _sum(S, x, y, min(x + cw, box[2]), min(y + ch, box[3])) > 0
    return {**f, "frame share": area / (w * h), "panels": len(blocks), "arrangement": first,
            "panel boxes": [(b[0] / w, b[1] / h, b[2] / w, b[3] / h) for b in blocks],
            "between": max(0.0, 1 - in_panels / area),
            "inside empty": _empty_share(S, blocks, w, h),
            "frame empty": _empty_share(S, [box], w, h),
            "frame cover": inked / cells if cells else 0.0}


def detail(words, frame) -> dict:
    """words = [(text, x0, y0, x1, y1)] as page fractions; counts and type scale for words inside frame."""
    fx0, fy0, fx1, fy1 = frame
    inside = [wd for wd in words if fx0 <= (wd[1] + wd[3]) / 2 <= fx1 and fy0 <= (wd[2] + wd[4]) / 2 <= fy1]
    nums = [n.replace(",", "") for wd in inside for n in NUM.findall(wd[0])]
    hs = sorted(wd[4] - wd[2] for wd in inside)
    s = (hs[len(hs) // 2] if len(hs) % 2 else (hs[len(hs) // 2 - 1] + hs[len(hs) // 2]) / 2) if hs else 0.0
    area = max(1e-9, (fx1 - fx0) * (fy1 - fy0))
    return {"words": len(inside), "numbers": len(nums), "distinct numbers": len(set(nums)),
            "numbers per 10%": len(nums) / (area / 0.1), "words per 10%": len(inside) / (area / 0.1),
            "type scale": s, "type to room": s / (area / len(inside)) ** 0.5 if inside else 0.0}


# Per role, from the bank "fit" half (CM study): numbers per 10 % of page below which a page has "too little data"
# (p10), and OCR word height / page height above which type is "enlarged" (p90). Bank "check" half false-flag
# rates 9.2 % and 13.7 %. "too empty" (frame empty share > p90) flagged 21.9 % of check-half bank pages, above the
# registered 15 % bar, so it needs judgement and has no default threshold. Range pages: too few bank pages.
THRESHOLDS: dict[str, dict[str, float]] = {
    "peer": {"numbers per 10%": 1.936, "type scale": 0.01667},
    "time series": {"numbers per 10%": 3.559, "type scale": 0.01562},
    "composition": {"numbers per 10%": 2.548, "type scale": 0.01736},
    "other": {"numbers per 10%": 1.532, "type scale": 0.01632},
    "single kpi": {"type scale": 0.02361},
}


def check(m: dict, thresholds=None) -> list[str]:
    """Flags for one page's measures (needs "role"); a role without thresholds gets none."""
    t = (THRESHOLDS if thresholds is None else thresholds).get(m.get("role"))
    if not t:
        return []
    flags = []
    if "frame empty" in t and m.get("frame empty", 0) > t["frame empty"]:
        flags.append("too empty")
    if "numbers per 10%" in t and m.get("numbers per 10%", 1e9) < t["numbers per 10%"]:
        flags.append("too little data")
    if "type scale" in t and m.get("type scale", 0) > t["type scale"]:
        flags.append("enlarged type")
    return flags


def unresolved_footnotes(body: list[str], notes: list[str]) -> list[str]:
    """Footnote markers "(n)" used in body text that no note defines (a note may hold several "(n)" entries)."""
    # shortcut: single-digit markers right after a word; "(16)" deal counts and "(6)" negative cells are not notes.
    # Upgrade with superscript runs from the PPTX when the renderer marks them.
    used = {m.group(1) for t in body for m in re.finditer(r"[A-Za-z%\]]\s?\(([1-9])\)", t)}
    have = {m.group(1) for t in notes for m in re.finditer(r"(?:^|[\s.;])\((\d{1,2})\)\s", t)}
    return sorted(used - have, key=int)


_MARKET = re.compile(r"share price|stock price|market (?:cap|value|data)|\b\d+(?:\.\d+)?x\b|premium|52-week|VWAP",
                     re.I)
_AS_OF = re.compile(r"\bas of\b|\bas at\b|\bclosing price on\b", re.I)


def missing_as_of(texts: list[str]) -> bool:
    """True when the page shows market data (prices, multiples, premiums) but no "as of" date."""
    t = " ".join(texts)
    return bool(_MARKET.search(t)) and not _AS_OF.search(t)
