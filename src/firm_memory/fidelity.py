"""Cheap, model-free page-shape measures for comparing a rendered slide with a real bank page (stdlib only).

A pixel is ink if it is dark (min channel < 215, so mid-grey bars count) or saturated (max - min > 60): text, rules, bars and strong fills.
Pale tints and JPEG noise are not ink. Images other than BMP are converted with macOS `sips` at 800 px wide, so
every measure is on the same scale. The measures see layout and density only: not content, alignment, type or colour.

  ink    share of the page that is ink
  dark   share of the page that is dark (min channel < 128): text, rules and solid bars, not tinted fills
  bbox   (left, top, right, bottom) of the inked area, fractions of width and height
  gap    tallest run of empty rows between the first and last inked row, fraction of page height
         (a half-empty page with a footer scores about 0.4+)
  bands  runs of inked rows in the busiest vertical third: a proxy for text lines and table rows (lines that touch,
         or that a row rule or fill joins, merge into one)
  lower  share of the ink that sits in the lower half of the page
"""
import struct
import subprocess
import tempfile
from collections import Counter
from pathlib import Path


def _read_bmp(data: bytes):
    off, = struct.unpack_from("<I", data, 10)
    w, h, _, bpp = struct.unpack_from("<iiHH", data, 18)
    if bpp not in (24, 32):
        raise ValueError(f"unsupported BMP depth {bpp}")
    n = bpp // 8
    stride = (w * n + 3) & ~3
    rows = [data[off + y * stride: off + y * stride + w * n] for y in range(abs(h))]
    return w, abs(h), rows if h < 0 else rows[::-1], n


def _load(path: Path, width: int = 800):
    path = Path(path)
    if path.suffix.lower() == ".bmp":
        return _read_bmp(path.read_bytes())
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "page.bmp"
        subprocess.run(["sips", "-s", "format", "bmp", "--resampleWidth", str(width), str(path), "--out", str(out)],
                       check=True, capture_output=True)
        return _read_bmp(out.read_bytes())


def measure(path) -> dict:
    return measure_loaded(_load(path))


def measure_loaded(img) -> dict:
    w, h, rows, n = img
    row_ink, col_ink, thirds, dark = [0] * h, [0] * w, [[0] * h for _ in range(3)], 0
    for y, row in enumerate(rows):
        for x in range(w):
            b, g, r = row[x * n], row[x * n + 1], row[x * n + 2]
            lo, hi = min(r, g, b), max(r, g, b)
            if lo < 215 or hi - lo > 60:
                row_ink[y] += 1
                col_ink[x] += 1
                thirds[3 * x // w][y] += 1
                dark += lo < 128
    total = sum(row_ink)
    ys = [y for y in range(h) if row_ink[y]]
    xs = [x for x in range(w) if col_ink[x]]
    runs = lambda prof: sum(1 for y in range(h) if prof[y] and (y == 0 or not prof[y - 1]))
    gap = run = 0
    for y in range(ys[0], ys[-1] + 1) if ys else ():
        run = 0 if row_ink[y] else run + 1
        gap = max(gap, run)
    return {"ink": total / (w * h), "dark": dark / (w * h),
            "bbox": (xs[0] / w, ys[0] / h, (xs[-1] + 1) / w, (ys[-1] + 1) / h) if total else (0, 0, 0, 0),
            "gap": gap / h, "bands": max(runs(t) for t in thirds),
            "lower": sum(row_ink[h // 2:]) / total if total else 0.0}


def heading(path) -> dict:
    return _heading(*_load(path))


def side_gutter(col, w):
    """A side-title page (PJT; docs/research/2026-12-23-title-position.md): the title sits in a left column, cut off
    from the body by an empty vertical gutter that runs the full page height. `col(x)` says whether column x has ink
    between 2% and 92% of the height. Returns the widest empty run of columns between 15% and 30% of the width,
    (x0, x1) px, if it is at least 0.6% of the width wide with ink on both sides; else None. A top title that
    crosses that band breaks the gutter, so top-title pages are not read as side-titled."""
    a, b = int(0.15 * w), int(0.30 * w)
    best, run = None, None
    for x in range(a, b + 1):
        if x < b and not col(x):
            run = (run[0], x + 1) if run else (x, x + 1)
        elif run:
            best = max(best or run, run, key=lambda r: r[1] - r[0])
            run = None
    if (not best or best[1] - best[0] < max(3, 0.006 * w)
            or not any(col(x) for x in range(int(0.01 * w), best[0])) or not any(col(x) for x in range(best[1], w))):
        return None
    return best


def same_line(b, i0, i1, width):
    """b: per-row ink counts of a strip `width` px wide just right of a gutter, over a band of rows; [i0, i1): the
    band rows of the title's first line, found left of the gutter. True when the strip holds a run of text rows
    (not a near-solid band, such as a table header level with the title) that starts with that line (within 2 px or
    12% of its height; row breaks up to 15% of it bridged) and is 0.7 to 1.5 times as tall (descenders may show on one side
    only; a smaller panel heading level with the title is shorter): the title runs on across
    the gutter (it was a word space), so the page is not side-titled."""
    tol, gap, y = max(2, 0.12 * (i1 - i0)), max(1, 0.15 * (i1 - i0)), 0
    while y < len(b):
        if b[y]:
            e = y
            while e < len(b) and (b[e] or any(b[e:e + int(gap) + 1])):  # light text breaks for a row or two
                e += 1
            if (abs(y - i0) <= tol and 0.7 <= (e - y) / (i1 - i0) <= 1.5
                    and sorted(b[y:e])[(e - y) // 2] < 0.8 * width):
                return True
            y = e
        else:
            y += 1
    return False


def boxy(counts, span, w):
    """A title candidate that is a filled badge, not text: its rows are mostly ink across its own span (median 80% or
    more; heavy bold titles reach about 65%). Wide bands (half the page or more) are left alone: a title can sit in
    a full-width band."""
    if not counts or span <= 0 or span >= 0.5 * w:
        return False
    return sorted(c / span for c in counts)[len(counts) // 2] >= 0.8


def _heading(w, h, rows, n) -> dict:
    """The page title: the topmost inked row run in the top 30% of the page, between 16% and 75% of the width (clear
    of corner logos, badges and right-hand marks), that is taller than 1.8% of the page and inks at least a tenth of
    that width on some row (rules and stray wordmark edges fail one test or the other); filled badges (`boxy`) are
    skipped. On a side-title page (`side_gutter`) the window is the left column instead.
    Returns its top and height as fractions of page height and its core colour: the per-channel median of the
    darkest 30% of its ink pixels."""
    ink = lambda p: min(p) < 160 or max(p) - min(p) > 60
    px = lambda x, y: (rows[y][x * n + 2], rows[y][x * n + 1], rows[y][x * n])
    ys = range(int(0.02 * h), int(0.92 * h))
    gut = side_gutter(lambda x: any(ink(px(x, y)) for y in ys), w)
    runs = []
    for x0, x1 in ([(int(0.005 * w), gut[0])] if gut else []) + [(int(0.16 * w), int(0.75 * w))]:
        prof = [sum(ink(px(x, y)) for x in range(x0, x1)) for y in range(int(0.3 * h))]
        y = 0
        while y < len(prof):
            if prof[y]:
                e = y
                while e < len(prof) and prof[e]:
                    e += 1
                if e - y > 0.018 * h and max(prof[y:e]) >= 0.1 * (x1 - x0):
                    cols = [x for x in range(x0, x1) if any(ink(px(x, yy)) for yy in range(y, e))]
                    if not boxy(prof[y:e], cols[-1] + 1 - cols[0], w):
                        runs.append((y, e))
                        if x0 < int(0.16 * w):   # side window: the first title line must not run on across the gutter
                            k = e - y
                            band = range(max(0, y - k), min(h, e + k))
                            sx = range(gut[1], min(w, gut[1] + 3 * k))
                            strip = [sum(ink(px(x, yy)) for x in sx) for yy in band]
                            if same_line(strip, y - band[0], e - band[0], len(sx)):
                                runs = []
                        break
                y = e
            else:
                y += 1
        if runs:   # no title in the left column: not a side-title page after all, so search the top band
            break
    if not runs:
        return {"top": None, "height": 0.0, "color": None}
    y0, y1 = runs[0]
    pix = sorted((px(x, y) for y in range(y0, y1) for x in range(x0, x1) if ink(px(x, y))), key=sum)
    core = pix[:max(1, len(pix) * 3 // 10)]
    med = lambda c: sorted(p[c] for p in core)[len(core) // 2]
    return {"top": y0 / h, "height": (y1 - y0) / h, "color": (med(0), med(1), med(2))}


def heading_match(real, ours) -> dict:
    """Title height ratio (ours / real), top offset (ours - real, fraction of page height) and core-colour distance
    (RGB Euclidean / 441.67, 0 = same, 1 = black vs white). Says nothing about the typeface."""
    a, b = heading(real), heading(ours)
    if not (a["color"] and b["color"]):
        return {"height_ratio": None, "top_diff": None, "color_dist": None}
    return {"height_ratio": b["height"] / a["height"], "top_diff": b["top"] - a["top"],
            "color_dist": sum((p - q) ** 2 for p, q in zip(a["color"], b["color"])) ** 0.5 / 441.67}


# --- Design-fidelity feature vector and the style / layout distances (docs/research/2026-12-23-swarm-e-fidelity.md)

STYLE_KEYS = ("title_top", "title_h", "top_rule", "foot_rule", "rules_head", "rules_foot", "margin_l", "margin_r",
              "line_h", "chroma", "left_align")
# Typical spread of each feature across real bank pages; the script replaces these with the corpus's own robust spread.
SCALE = {"title_top": 0.03, "title_h": 0.01, "top_rule": 0.03, "foot_rule": 0.03, "rules_head": 1, "rules_foot": 1,
         "margin_l": 0.015, "margin_r": 0.015, "line_h": 0.004, "chroma": 0.03, "left_align": 0.1}


# Fidelity v2 (docs/research/2026-12-23-wave4-x-fidelity-v2.md): no line height (it moves with the typeface) and no
# rule terms (fragile at the 40%-width and 0.6%-thickness cut-offs, and shrinking a page changed them either way); adds
# the tallest empty band, the share of body rows with ink and the last inked row above the footer zone, so a shrunken
# or under-filled page scores lower. Spreads: the swarm E pool's IQR / 1.35 (body_bottom floored at 0.01).
STYLE_KEYS_V2 = ("title_top", "title_h", "margin_l", "margin_r", "chroma", "left_align", "gap", "row_fill",
                 "body_bottom")
SCALE_V2 = {"title_top": 0.0515, "title_h": 0.0167,
            "margin_l": 0.0333, "margin_r": 0.0333, "chroma": 0.0530, "left_align": 0.1123, "gap": 0.0244,
            "row_fill": 0.2149, "body_bottom": 0.01}


def _runs(flags):
    """(start, end) of each run of truthy values."""
    out, start = [], None
    for i, f in enumerate([*flags, False]):
        if f and start is None:
            start = i
        elif not f and start is not None:
            out.append((start, i))
            start = None
    return out


def _profile(counts, bins=16):
    total = sum(counts) or 1
    k = len(counts)
    return [sum(counts[i * k // bins:(i + 1) * k // bins]) / total for i in range(bins)]


def features(path) -> dict:
    """One page image as a feature vector (fractions of page width / height unless stated). Style features: title
    top, height and core colour; header and footer rules; side margins; median text-line height; chromatic share
    and a 24-bin hue x lightness histogram of chromatic ink; share of line starts on the 3 most used left edges.
    Layout features: 16-bin row and column ink profiles, dark, gap, bands, lower, body-rule count, and right-edge
    alignment (a proxy for right-aligned number columns; it cannot read digits)."""
    import colorsys
    img = _load(path)
    w, h, rows, n = img
    ink = [[False] * w for _ in range(h)]
    row_ink, col_ink, hist, chroma = [0] * h, [0] * w, [0] * 24, 0
    for y, row in enumerate(rows):
        r_ink = ink[y]
        for x in range(w):
            b, g, r = row[x * n], row[x * n + 1], row[x * n + 2]
            lo, hi = min(r, g, b), max(r, g, b)
            if lo < 215 or hi - lo > 60:
                r_ink[x] = True
                row_ink[y] += 1
                col_ink[x] += 1
                if hi - lo >= 40:
                    chroma += 1
                    hue, light, _ = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
                    hist[int(hue * 12) % 12 * 2 + (light > 0.5)] += 1
    m = measure_loaded(img)
    # Horizontal rules: rows whose longest continuous ink run spans 40%+ of the width, merged; thicker than 0.6% of
    # the height they are bars or fills, not rules.
    longest = []
    for r_ink in ink:
        best = cur = 0
        for v in r_ink:
            cur = cur + 1 if v else 0
            best = max(best, cur)
        longest.append(best)
    rules = [a / h for a, b in _runs([v >= 0.4 * w for v in longest]) if b - a <= max(1, 0.006 * h)]
    head = [y for y in rules if y < 0.3]
    foot = [y for y in rules if y > 0.75]
    cols = [x for x in range(w) if col_ink[x] >= 0.01 * h]
    # Text lines: runs of inked rows in each vertical third, between rule height and 5% of the page.
    heights = []
    for t in range(3):
        prof = [any(r_ink[t * w // 3:(t + 1) * w // 3]) for r_ink in ink]
        heights += [b - a for a, b in _runs(prof) if 0.012 * h < b - a <= 0.05 * h]
    heights.sort()
    # Line starts and ends: segments of a row, with gaps under 1% of the width (word spaces) bridged.
    starts, ends, gap_px = [], [], max(2, w // 100)
    for r_ink in ink:
        merged = []
        for a, b in _runs(r_ink):
            if merged and a - merged[-1][1] < gap_px:
                merged[-1] = (merged[-1][0], b)
            else:
                merged.append((a, b))
        starts += [a for a, b in merged if b - a < 0.4 * w]
        ends += [b for a, b in merged if b - a < 0.4 * w]
    top3 = lambda xs: sum(c for _, c in Counter(x * 200 // w for x in xs).most_common(3)) / len(xs) if xs else 0.0
    hd = _heading(*img)
    return {"title_top": hd["top"], "title_h": hd["height"] if hd["top"] is not None else None,
            "title_rgb": hd["color"], "top_rule": head[0] if head else None, "foot_rule": foot[-1] if foot else None,
            "rules_head": len(head), "rules_foot": len(foot), "rules_body": len(rules) - len(head) - len(foot),
            "margin_l": cols[0] / w if cols else None, "margin_r": 1 - (cols[-1] + 1) / w if cols else None,
            "line_h": heights[len(heights) // 2] / h if heights else None, "chroma": chroma / (w * h),
            "palette": [v / chroma for v in hist] if chroma else [0.0] * 24,
            "left_align": top3(starts), "right_align": top3(ends),
            "rows": _profile(row_ink), "cols": _profile(col_ink),
            # v2 fill features: ink share, rule positions, share of the body rows (15-85% of H) with any ink, and the
            # last inked row above the footer zone (88% of H)
            "ink": m["ink"], "rules_y": rules,
            "body_bottom": max((y for y in range(int(0.88 * h)) if row_ink[y]), default=0) / h,
            "row_fill": sum(1 for y in range(int(0.15 * h), int(0.85 * h)) if row_ink[y]) / max(1, int(0.7 * h)),
            **{k: m[k] for k in ("dark", "gap", "bands", "lower")}}


def _term(a, b, s):
    if a is None or b is None:
        return 0.0 if a is b else 1.0
    return min(abs(a - b) / s, 3) / 3


def style_distance(a: dict, b: dict, scale: dict = SCALE, version: int = 1) -> float:
    """0 = same house marks. Mean of bounded per-feature terms (|diff| / spread, capped at 3 spreads), the title
    colour (RGB distance / 441.67; 0.25 = 1) and the palette (half the L1 between hue histograms; a page with no
    chromatic ink against one with some = 1). Body layout (where the tables and charts sit) is left out.
    version=2 uses STYLE_KEYS_V2; a spread missing from `scale` comes from SCALE_V2."""
    keys, scale = (STYLE_KEYS, scale) if version == 1 else (STYLE_KEYS_V2, {**SCALE_V2, **scale})
    terms = [_term(a[k], b[k], scale[k]) for k in keys]
    ca, cb = a["title_rgb"], b["title_rgb"]
    if ca is None or cb is None:
        terms.append(0.0 if ca is cb else 1.0)
    else:
        terms.append(min(sum((p - q) ** 2 for p, q in zip(ca, cb)) ** 0.5 / 441.67 / 0.25, 1))
    pa, pb = sum(a["palette"]), sum(b["palette"])
    terms.append(0.0 if not (pa or pb) else 1.0 if not (pa and pb) else
                 sum(abs(p - q) for p, q in zip(a["palette"], b["palette"])) / 2)
    return sum(terms) / len(terms)


def layout_distance(a: dict, b: dict) -> float:
    """0 = same arrangement. Mean of the row and column ink-profile distances (half L1) and the dark and gap
    differences (0.05 and 0.10 = 1)."""
    l1 = lambda p, q: sum(abs(x - y) for x, y in zip(p, q)) / 2
    return (l1(a["rows"], b["rows"]) + l1(a["cols"], b["cols"]) + min(abs(a["dark"] - b["dark"]) / 0.05, 1)
            + min(abs(a["gap"] - b["gap"]) / 0.1, 1)) / 4


def auc(positives, negatives) -> float:
    """P(a positive scores lower than a negative), ties half: lower distance should mean same house."""
    if not positives or not negatives:
        return float("nan")
    wins = sum((p < q) + 0.5 * (p == q) for p in positives for q in negatives)
    return wins / (len(positives) * len(negatives))


def progress(d: float, ceiling: float, floor: float) -> float:
    """How far a distance sits from the floor (another bank's real page) to the ceiling (the bank's own), in %."""
    return 100 * (floor - d) / (floor - ceiling)


def set_distance(f: dict, refs: list, scale: dict = SCALE, version: int = 1) -> float:
    """Style distance from one page to a bank's reference set: the median over its pages."""
    ds = sorted(style_distance(f, r, scale, version) for r in refs)
    return ds[len(ds) // 2]
