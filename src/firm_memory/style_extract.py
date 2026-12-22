"""Infer a house-style profile (docs/design/house-style.md, schema 1) from page images of one firm, or read one
from a .pptx (stdlib only). Pixel work: macOS `sips` decodes to BMP at native size.

`extract(paths)` measures each page (`measure_page`) and keeps the median of each field, with a confidence per field:
the share of pages whose value agrees with that median (pages where the field was not found count against it).
Only measured fields are written; render needs title, body, notes and footer, so a partial profile is merged onto
a base before rendering (`renderable`). Units as in the schema: vertical fractions of page height, horizontal of
width, type sizes as em (cap / 0.716, Arial class) over page height.

`extract_pptx(path)` reads theme colours and fonts and the title placeholder geometry from the package XML.
"""
import json
import re
import statistics
import subprocess
import tempfile
import zipfile
from pathlib import Path

from .fidelity import _read_bmp

CAP = 0.716          # Arial-class cap height / em
TEXT_H = 0.93        # ascender-to-descender ink height of a mixed-case text line / em
ASC, LINE = 0.19, 1.2  # as render_pptx: cap top below the line-box top (em), line height / size
STYLES = Path(__file__).parent / "styles"


def _hex(c):
    return "%02X%02X%02X" % tuple(int(round(v)) for v in c)


def _rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def cdist(a, b):
    """RGB Euclidean distance / 441.67 (0 = same, 1 = black vs white), hex or tuples."""
    a, b = (_rgb(a) if isinstance(a, str) else a), (_rgb(b) if isinstance(b, str) else b)
    return sum((p - q) ** 2 for p, q in zip(a, b)) ** 0.5 / 441.67


def _lum(c):
    return (299 * c[0] + 587 * c[1] + 114 * c[2]) / 1000


class Page:
    """A decoded page: per-row R, G, B, luminance and ink masks (bytes, for fast slicing and summing)."""

    def __init__(self, path):
        path = Path(path)
        self.name = path.stem
        if path.suffix.lower() == ".bmp":
            data = path.read_bytes()
        else:
            with tempfile.TemporaryDirectory() as td:
                out = Path(td) / "p.bmp"
                subprocess.run(["sips", "-s", "format", "bmp", str(path), "--out", str(out)], check=True,
                               capture_output=True)
                data = out.read_bytes()
        w, h, rows, n = _read_bmp(data)
        self.w, self.h = w, h
        self.R = [r[2::n] for r in rows]
        self.G = [r[1::n] for r in rows]
        self.B = [r[0::n] for r in rows]
        self.L = [bytes(map(lambda r, g, b: (299 * r + 587 * g + 114 * b) // 1000, R, G, B))
                  for R, G, B in zip(self.R, self.G, self.B)]
        self.S = [bytes(map(lambda r, g, b: max(r, g, b) - min(r, g, b), R, G, B))
                  for R, G, B in zip(self.R, self.G, self.B)]
        # ink: text, rules, bars and strong colour; pale tints (key-row fills, bands) and JPEG noise are not ink
        self.ink = [bytes(map(lambda l, s: l < 180 or (s > 80 and l < 210), L, S)) for L, S in zip(self.L, self.S)]

    def px(self, x, y):
        return self.R[y][x], self.G[y][x], self.B[y][x]

    def runs(self, y0, y1, x0, x1, mask=None, floor=0.0):
        """Runs of rows with ink in [x0, x1): (top, bottom_exclusive, max_row_count). With `floor`, a row counts
        only if more than that share of the window is ink (so thin verticals, such as dashed reference lines rising
        into the title, do not join lines), and each run then grows back over up to 3 sparser inked rows above."""
        mask = mask or self.ink
        prof = [sum(mask[y][x0:x1]) for y in range(y0, y1)]
        lim = floor * (x1 - x0)
        out, y = [], 0
        while y < len(prof):
            if prof[y] > lim:
                e = y
                while e < len(prof) and prof[e] > lim:
                    e += 1
                a = y
                while lim and a > 0 and y - a < 3 and prof[a - 1]:
                    a -= 1
                out.append((y0 + a, y0 + e, max(prof[a:e])))
                y = e
            else:
                y += 1
        return out


def _core(page, y0, y1, x0, x1):
    """Glyph colour: per-channel median of solid interior ink pixels (ink with ink on all 4 sides), not the
    anti-aliased edges; falls back to the darkest 30% of ink when strokes are too thin to have an interior."""
    ink = page.ink
    inner, allp = [], []
    for y in range(max(y0, 1), min(y1, page.h - 1)):
        row, up, dn = ink[y], ink[y - 1], ink[y + 1]
        for x in range(max(x0, 1), min(x1, page.w - 1)):
            if row[x]:
                p = page.px(x, y)
                allp.append(p)
                if row[x - 1] and row[x + 1] and up[x] and dn[x]:
                    inner.append(p)
    if len(inner) < 30:
        allp.sort(key=sum)
        inner = allp[:max(1, len(allp) * 3 // 10)]
    if not inner:
        return None
    return _hex([statistics.median(p[c] for p in inner) for c in range(3)])


def _line(page, y0, y1, x0, x1):
    """One text line's cap top, cap height (to the baseline: the last row with at least a quarter of the peak ink,
    so descenders are dropped), horizontal ink extent, colour and stroke ratio (median horizontal ink-run length in
    the cap's middle half / cap height; about 0.13 regular, 0.2+ bold, for Arial at title sizes)."""
    prof = [sum(page.ink[y][x0:x1]) for y in range(y0, y1)]
    peak = max(prof)
    base = max(i for i, v in enumerate(prof) if v >= 0.25 * peak)
    cap = base + 1
    cols = [x for x in range(x0, x1) if any(page.ink[y][x] for y in range(y0, y0 + cap))]
    lens = []
    for y in range(y0 + cap // 4, y0 + max(cap * 3 // 4, cap // 4 + 1)):
        row, run = page.ink[y], 0
        for x in range(x0, x1 + 1):
            if x < x1 and row[x]:
                run += 1
            elif run:
                lens.append(run)
                run = 0
    return {"top": y0, "cap": cap, "bottom": y1, "x0": cols[0] if cols else x0, "x1": cols[-1] + 1 if cols else x1,
            "color": _core(page, y0, y0 + cap, x0, x1), "stroke": statistics.median(lens) / cap if lens else 0}


def _segment(page, y0, y1, gap):
    """The column span of the ink block in rows [y0, y1) that overlaps 16-75% of the width, where blocks are
    separated by empty gaps wider than `gap` px (so a badge or logo left of the title is not part of it)."""
    cols = [any(page.ink[y][x] for y in range(y0, y1)) for x in range(page.w)]
    segs, x = [], 0
    while x < page.w:
        if cols[x]:
            e, last = x, x
            while e < page.w and e - last <= gap:
                if cols[e]:
                    last = e
                e += 1
            segs.append((x, last + 1))
            x = e
        else:
            x += 1
    lo, hi = 0.16 * page.w, 0.75 * page.w
    best = max((s for s in segs if s[1] > lo and s[0] < hi), key=lambda s: min(s[1], hi) - max(s[0], lo),
               default=None)
    return best


def _lead(page, ln, x1):
    """The title's left edge, skipping leading blocks (a numbered badge, a logo tile) whose colour is not the
    title's. Blocks are split at empty gaps of a quarter cap or more."""
    y0, y1 = ln["top"], ln["top"] + ln["cap"]
    cols = [any(page.ink[y][x] for y in range(y0, y1)) for x in range(ln["x0"], x1)]
    gap, blocks, x = max(2, ln["cap"] // 4), [], 0
    while x < len(cols):
        if cols[x]:
            e, last = x, x
            while e < len(cols) and e - last <= gap:
                if cols[e]:
                    last = e
                e += 1
            blocks.append((ln["x0"] + x, ln["x0"] + last + 1))
            x = e
        else:
            x += 1
    for a, b in blocks[:3]:
        c = _core(page, y0, y1, a, b)
        if c and cdist(c, ln["color"]) <= 0.15:
            return a
    return ln["x0"]


def _slabs(page):
    """Horizontal slabs: groups of rows whose longest run of near-constant, non-white colour spans at least 30% of
    the width. Thin dark-ish slabs are rules; thick light ones are fills (key rows, bands)."""
    W, H = page.w, page.h
    rows = []
    for y in range(H):
        if sum(map(lambda l, s: l < 250 or s >= 10, page.L[y], page.S[y])) < 0.1 * W:
            continue
        R, G, B, L = page.R[y], page.G[y], page.B[y], page.L[y]
        best, x = (0, 0, None), 0
        while x < W:
            if L[x] >= 250 and page.S[y][x] < 10:
                x += 1
                continue
            r0, g0, b0, s = R[x], G[x], B[x], x
            while x < W and abs(R[x] - r0) < 24 and abs(G[x] - g0) < 24 and abs(B[x] - b0) < 24 and not (
                    L[x] >= 250 and page.S[y][x] < 10):
                x += 1
            if x - s > best[0]:
                best = (x - s, s, (r0, g0, b0))
        if best[0] >= 0.1 * W:
            n, s, _ = best
            mid = [(R[i], G[i], B[i]) for i in range(s, s + n, max(1, n // 50))]
            col = tuple(statistics.median(p[c] for p in mid) for c in range(3))
            rows.append((y, s, s + n, col))
    slabs = []
    for y, a, b, c in rows:
        prev = slabs[-1] if slabs else None
        light = prev and _lum(c) >= 170 and _lum(prev["cols"][-1]) >= 170 and cdist(c, prev["cols"][-1]) < 0.03
        if prev and (y - prev["y1"] <= 1 and cdist(c, prev["cols"][-1]) < 0.12
                     or light and y - prev["y1"] <= 0.035 * H):  # a fill broken by its own text lines
            sl = slabs[-1]
            sl["y1"], sl["x0"], sl["x1"] = y + 1, min(sl["x0"], a), max(sl["x1"], b)
            sl["cols"].append(c)
        else:
            slabs.append({"y0": y, "y1": y + 1, "x0": a, "x1": b, "cols": [c]})
    out = []
    for sl in slabs:
        t = sl["y1"] - sl["y0"]
        dark = min(sl["cols"], key=_lum)
        mid = tuple(statistics.median(c[i] for c in sl["cols"]) for i in range(3))
        wide = sl["x1"] - sl["x0"] >= 0.3 * W
        kind = ("rule" if t <= max(3, 0.006 * H) and _lum(dark) < 235 else
                "fill" if _lum(mid) >= 170 and wide else "bar")
        out.append({"kind": kind, "y": sl["y0"] / H, "h": t / H, "x0": sl["x0"] / W, "x1": sl["x1"] / W,
                    "color": _hex(dark if kind == "rule" else mid), "pt": round(t * 13.333 * 72 / W, 2)})
    return out


PROSE_RATIO = 1.45  # prose rows sit at ~1.4x their run height; digit rows at >=1.8x their cap height
PROSE_EVEN = 0.6    # share of line gaps within 12% of the tight pitch: paragraphs are evenly spaced, chart labels are not
PROSE_CAP = 1.35    # a prose run spans ascender to descender, about 1.35 cap heights


def _body_from_runs(heights, gaps=()) -> dict:
    """Cap height from text-line run heights: digit rows measure the cap; prose rows measure the full line."""
    h = statistics.mode(heights)
    if len(gaps) >= 6:
        tight = sorted(gaps)[len(gaps) // 4]   # paragraph gaps inflate the median
        even = sum(abs(g - tight) <= 0.12 * tight for g in gaps) / len(gaps)
        if tight / h < PROSE_RATIO and even >= PROSE_EVEN:
            return {"cap": h / PROSE_CAP, "kind": "prose"}
    return {"cap": h, "kind": "table"}


def measure_page(path) -> dict:
    """Raw per-page measures, fractions of page height / width. Missing fields are None."""
    p = path if isinstance(path, Page) else Page(path)
    W, H = p.w, p.h
    out = {"name": p.name, "size": (W, H)}
    slabs = _slabs(p)
    out["rules"] = [s for s in slabs if s["kind"] == "rule"]
    rule_rows = {y for s in out["rules"] if s["x1"] - s["x0"] >= 0.6  # page-wide rules; table rules are content
                 for y in range(round(s["y"] * H), round((s["y"] + s["h"]) * H) + 1)}

    # title: the first tall line in the top 30%, between 16% and 75% of the width (as fidelity.heading)
    x0, x1 = int(0.16 * W), int(0.75 * W)
    cand = [r for r in p.runs(0, int(0.3 * H), x0, x1, floor=0.02) if r[1] - r[0] > 0.018 * H and r[2] >= 0.1 * (x1 - x0)
            and r[0] > 0.005 * H]  # ink from the page's top edge is a corner shape or band (Kroll), not a title
    title = sub = None
    end = int(0.12 * H)
    if cand:
        t0, t1, _ = cand[0]
        seg = _segment(p, t0, t1, max(6, int(1.2 * (t1 - t0)))) or (x0, x1)
        ln = _line(p, t0, t1, seg[0], seg[1])
        ln["x0"] = _lead(p, ln, seg[1])
        def tail(y, x0_, x1_, k):  # a line's sparse descender rows, below the dense rows the floor kept
            e = y
            while e < H and e - y < k and any(p.ink[e][x0_:x1_]):
                e += 1
            return e

        lines, y = [ln], tail(t1, seg[0], seg[1], 0.4 * (t1 - t0))
        for r in p.runs(t1, int(0.38 * H), seg[0], max(seg[1], x1), floor=0.01):
            if r[0] < y:
                continue
            if r[0] - y > 2.2 * ln["cap"] or r[1] - r[0] < 0.4 * ln["cap"] or r[0] in rule_rows:
                if r[0] - y > 2.2 * ln["cap"]:
                    break
                continue
            nx = _line(p, r[0], r[1], seg[0], max(seg[1], x1))
            if abs(nx["x0"] - ln["x0"]) > 0.02 * W or nx["cap"] > ln["cap"] + 2:
                break                          # not flush with the title, or bigger: content, not a heading line
            same = abs(nx["cap"] - ln["cap"]) <= max(2, 0.12 * ln["cap"]) and cdist(nx["color"], ln["color"]) < 0.1
            if same and sub is None and len(lines) < 3:
                lines.append(nx)
            elif sub is None:
                sub = nx
            elif abs(nx["cap"] - sub["cap"]) <= max(2, 0.15 * sub["cap"]) and cdist(nx["color"], sub["color"]) < 0.1:
                sub.setdefault("more", 0)
                sub["more"] += 1
            else:
                break
            y = tail(r[1], seg[0], max(seg[1], x1), 0.4 * (r[1] - r[0]))
        end = y
        title = {"top": ln["top"] / H, "cap": ln["cap"] / H, "x": ln["x0"] / W, "color": ln["color"],
                 "stroke": ln["stroke"], "lines": len(lines), "pitch": (lines[1]["top"] - ln["top"]) / H
                 if len(lines) > 1 else None}
        if sub:
            sub = {"top": sub["top"] / H, "cap": sub["cap"] / H, "color": sub["color"], "stroke": sub["stroke"],
                   "after_title": (sub["top"] - lines[-1]["top"]) / H}
    out["title"], out["subtitle"] = title, sub

    # content: the first ink row below the heading block, skipping rules
    prof = [sum(p.ink[y]) for y in range(H)]
    ct = next((y for y in range(end, int(0.5 * H)) if prof[y] and y not in rule_rows), None)
    out["content_top"] = ct / H if ct is not None else None

    # margins: columns inked on at least 2% of the rows between 12% and 92% of the height
    ys = range(ct or int(0.15 * H), int(0.92 * H))  # below the heading: no title badges or logo tiles
    colc = [0] * W
    for y in ys:
        for x, v in enumerate(p.ink[y]):
            if v:
                colc[x] += 1
    on = [x for x in range(int(0.015 * W), int(0.985 * W)) if colc[x] >= 0.02 * H]  # not page-edge frames
    out["margin"] = on[0] / W if on else None
    out["margin_right"] = 1 - (on[-1] + 1) / W if on else None

    # notes: the lowest block of dense, wide, short text lines in the bottom 30%
    lines_ = []
    for a, b, _ in p.runs(int(0.7 * H), H, 0, W):
        if b - a > 0.03 * H or all(y in rule_rows for y in range(a, b)):
            continue
        cols = [x for x in range(W) if any(p.ink[y][x] for y in range(a, b))]
        if not cols:
            continue
        span = cols[-1] + 1 - cols[0]
        if span >= 0.3 * W and len(cols) / span >= 0.35:
            lines_.append((a, b, cols[0], cols[-1] + 1))
    notes = None
    if lines_:
        grp = [lines_[-1]]
        for ln in reversed(lines_[:-1]):
            if grp[-1][0] - ln[1] <= 1.6 * (ln[1] - ln[0]):
                grp.append(ln)
            else:
                break
        a, b = min(g[0] for g in grp), max(g[1] for g in grp)
        gx0, gx1 = min(g[2] for g in grp), max(g[3] for g in grp)
        cols = [any(p.ink[y][x] for y in range(a, b)) for x in range(gx0, gx1)]
        lo, hi, run, gap = int(0.3 * len(cols)), int(0.7 * len(cols)), 0, 0
        for i in range(lo, hi):
            run = 0 if cols[i] else run + 1
            gap = max(gap, run)
        heights = sorted(g[1] - g[0] for g in grp)
        notes = {"top": a / H, "bottom": b / H, "x0": gx0 / W, "x1": gx1 / W, "lines": len(grp),
                 "size": statistics.median(heights) / TEXT_H / H, "columns": 2 if gap >= 0.02 * W else 1}
    out["notes"] = notes

    # body text: text-line runs of dark pixels in the busiest of six vertical strips between content and notes
    dark = [bytes(map(lambda l: l < 110, L)) for L in p.L]
    b0 = ct if ct is not None else int(0.2 * H)
    b1 = int(notes["top"] * H) if notes else int(0.88 * H)
    best, pool = [], []
    for k in range(6):
        sx0, sx1 = k * W // 6, (k + 1) * W // 6
        rs = [r for r in p.runs(b0, b1, sx0, sx1, dark) if r[2] < 0.7 * (sx1 - sx0)
              and 0.006 * H <= r[1] - r[0] <= 0.03 * H]       # drop hairlines, rule fragments and merged blocks
        pool += [r[1] - r[0] for r in rs]
        if len(rs) > len(best):
            best = rs
    body = None
    if len(best) >= 4:
        cap = statistics.mode(pool)                 # the commonest line height: digit rows (cap only)
        d = [b[0] - a[0] for a, b in zip(best, best[1:]) if cap < b[0] - a[0] <= 2.6 * cap]
        pitch = statistics.median(d) if d else None
        b = _body_from_runs(pool, d)  # tight pitch: paragraph gaps inflate the median
        body = {"cap": b["cap"] / H, "pitch": pitch / H if pitch else None, "lines": len(best), "kind": b["kind"]}
    out["body"] = body

    # fills: light key-row fills inside the body; full-width bands that reach the bottom are footer bands
    fills = [s for s in slabs if s["kind"] == "fill"]
    band = next((s for s in fills if s["x1"] - s["x0"] >= 0.9 and s["y"] >= 0.8 and s["y"] + s["h"] >= 0.97), None)
    keys = [s for s in fills if s is not band and 0.15 < s["y"] < 0.9 and s["h"] <= 0.05]
    chrom = [s for s in keys if max(_rgb(s["color"])) - min(_rgb(s["color"])) >= 12]
    pool = chrom or keys
    out["key_fill"] = max(pool, key=lambda s: s["h"] * (s["x1"] - s["x0"]))["color"] if pool else None
    out["band"] = {"y": band["y"], "color": band["color"]} if band else None

    # page number: the rightmost narrow ink block in the bottom 8%
    yb = int(0.92 * H)
    colb = [any(p.ink[y][x] for y in range(yb, H)) for x in range(W)]
    blocks, x = [], 0
    while x < W:
        if colb[x]:
            e = x
            while e < W and (colb[e] or (e + 4 < W and any(colb[e:e + 4]))):
                e += 1
            blocks.append((x, e))
            x = e
        else:
            x += 1
    pn = blocks[-1] if blocks and blocks[-1][1] - blocks[-1][0] < 0.04 * W and blocks[-1][0] > 0.6 * W else None
    out["page_x1"] = pn[1] / W if pn else None

    # palette: chromatic pixels (sampled every 2 px), binned; clustered across pages in `extract`
    bins = {}
    for y in range(0, H, 2):
        R, G, B, S = p.R[y], p.G[y], p.B[y], p.S[y]
        for x in range(0, W, 2):
            if S[x] >= 40:
                k = (R[x] >> 4, G[x] >> 4, B[x] >> 4)
                e = bins.setdefault(k, [0, 0, 0, 0])
                e[0] += 1
                e[1] += R[x]
                e[2] += G[x]
                e[3] += B[x]
    out["bins"] = bins
    out["pixels"] = (W // 2) * (H // 2)
    tx = [p.px(x, y) for y in range(0, H, 2) for x in range(0, W, 2) if p.L[y][x] < 60]
    out["text_color"] = _hex([statistics.median(c[i] for c in tx) for i in range(3)]) if len(tx) > 50 else None
    return out


def _clusters(bins, radius=0.11):
    """Greedy colour clusters over binned pixels: [(hex, count)], most frequent first."""
    cl = []
    for k, (n, r, g, b) in sorted(bins.items(), key=lambda kv: -kv[1][0]):
        c = (r / n, g / n, b / n)
        for e in cl:
            if cdist(c, (e[1] / e[0], e[2] / e[0], e[3] / e[0])) < radius:
                e[0] += n
                e[1] += r
                e[2] += g
                e[3] += b
                break
        else:
            cl.append([n, r, g, b])
    return [(_hex((e[1] / e[0], e[2] / e[0], e[3] / e[0])), e[0]) for e in cl]


def _agg(vals, n, tol, rel=False):
    """Median of the found values and the share of all n pages within tol of it."""
    vals = [v for v in vals if v is not None]
    if not vals:
        return None, 0.0
    m = statistics.median(vals)
    ok = sum(abs(v - m) <= (tol * m if rel else tol) for v in vals)
    return m, round(ok / n, 2)


def _aggc(vals, n, tol=0.08):
    vals = [v for v in vals if v]
    if not vals:
        return None, 0.0
    m = _hex([statistics.median(_rgb(v)[i] for v in vals) for i in range(3)])
    return m, round(sum(cdist(v, m) <= tol for v in vals) / n, 2)


def _darken(h, f=0.7):
    return _hex([v * f for v in _rgb(h)])


def extract(paths, slug="auto") -> dict:
    """A schema-1 profile from page images of one firm, with `confidence` per field (0-1)."""
    pages = [p if isinstance(p, dict) else measure_page(p) for p in paths]  # paths, Pages or measures
    n = len(pages)
    prof, conf = {"slug": slug, "schema": 1, "measured_from": [p["name"] for p in pages]}, {}

    def put(path, val, c):
        if val is None:
            conf[path] = 0.0
            return
        d = prof
        keys = path.split(".")
        for k in keys[:-1]:
            d = d.setdefault(k, {})
        d[keys[-1]] = round(val, 4) if isinstance(val, float) else val
        conf[path] = c

    T = [p["title"] for p in pages]
    put("title.top", *_agg([t and t["top"] for t in T], n, 0.006))
    v, c = _agg([t and t["cap"] / CAP for t in T], n, 0.08, rel=True)
    put("title.size", v, c)
    put("title.color", *_aggc([t and t["color"] for t in T], n))
    put("title.x", *_agg([t and t["x"] for t in T], n, 0.01))
    strokes = [t["stroke"] for t in T if t]
    if strokes:
        bold = [s >= 0.17 for s in strokes]
        maj = sum(bold) * 2 >= len(bold)
        put("title.bold", maj, round(sum(b == maj for b in bold) / n, 2))
    if prof.get("title"):
        prof["title"].update(italic=False, case="as-is", max_lines=max(2, max((t["lines"] for t in T if t),
                                                                             default=1)))
    S = [p["subtitle"] for p in pages]
    if sum(1 for s in S if s) * 2 >= n:
        put("subtitle.size", *_agg([s and s["cap"] / CAP for s in S], n, 0.1, rel=True))
        put("subtitle.color", *_aggc([s and s["color"] for s in S], n))
        sb = [s["stroke"] >= 0.17 for s in S if s]
        put("subtitle.bold", sum(sb) * 2 >= len(sb), round(max(sum(sb), len(sb) - sum(sb)) / n, 2))
        # renderer gap: subtitle cap top = title cap top - ASC*t + lines*t*LINE + gap + ASC*s (sizes in H)
        ts, ss = prof["title"]["size"], prof["subtitle"]["size"]
        gaps = [s["after_title"] + ASC * ts - ts * LINE - ASC * ss for s in S if s]
        put("subtitle.gap", *_agg([max(g, 0.0) for g in gaps], n, 0.006))
        prof["subtitle"]["italic"] = False
    else:
        conf["subtitle"] = round(1 - sum(1 for s in S if s) / n, 2)   # confidence that there is no subtitle

    put("margin", *_agg([p["margin"] for p in pages], n, 0.008))
    put("content_top", *_agg([p["content_top"] for p in pages], n, 0.02))
    Bd = [p["body"] for p in pages]
    put("body.size", *_agg([b and b["cap"] / CAP for b in Bd], n, 0.12, rel=True))
    bs = prof.get("body", {}).get("size")
    if bs:
        put("body.row_pitch", *_agg([b and b["pitch"] and b["pitch"] / bs for b in Bd], n, 0.12, rel=True))
        prof["body"]["air"] = 0

    Nt = [p["notes"] for p in pages]
    for k, tol in (("bottom", 0.01), ("x0", 0.01), ("x1", 0.02), ("size", 0.15)):
        put(f"notes.{k}", *_agg([t and t[k] for t in Nt], n, tol, rel=k == "size"))
    cols = [t["columns"] for t in Nt if t]
    if cols:
        m = statistics.median_low(cols)
        put("notes.columns", m, round(sum(c == m for c in cols) / n, 2))
    if prof.get("notes"):
        prof["notes"].update(italic=False, run_on=False)
    put("content_bottom", *_agg([t and t["top"] - 0.005 for t in Nt], n, 0.02))

    # rules: cluster rule positions across pages; keep those on at least half the pages
    groups = []
    for p in pages:
        for r in p["rules"]:
            g = next((g for g in groups if abs(g[0][0]["y"] - r["y"]) < 0.006 and p["name"] not in g[1]), None)
            if g:
                g[0].append(r)
                g[1].add(p["name"])
            else:
                groups.append(([r], {p["name"]}))
    kept = []
    for rs, names in groups:
        if len(names) * 2 < n or (rs[0]["x1"] - rs[0]["x0"]) < 0.1:
            continue
        med = lambda k: round(statistics.median(r[k] for r in rs), 4)
        col, _ = _aggc([r["color"] for r in rs], len(rs))
        kept.append(({"y": med("y"), "x0": med("x0"), "x1": med("x1"), "color": col, "pt": med("pt")},
                     round(len(names) / n, 2)))
    head = [(r, c) for r, c in kept if r["y"] < min(0.3, prof.get("content_top", 0.3))]
    foot = [(r, c) for r, c in kept if r["y"] > 0.88 and r["x1"] - r["x0"] >= 0.6]
    merged = []
    for r, c in sorted(head, key=lambda rc: rc[0]["y"]):   # a dark rule over its light shadow is one rule
        if merged and r["y"] - merged[-1][0]["y"] <= 0.003:
            q = merged[-1][0]
            q["pt"] = round(q["pt"] + r["pt"], 2)
            q["color"] = min(q["color"], r["color"], key=lambda h: _lum(_rgb(h)))
        else:
            merged.append((dict(r), c))
    head = merged
    prof["rules"] = [r for r, _ in head]
    conf["rules"] = min((c for _, c in head), default=round(1 - max((c for _, c in kept if _["y"] < 0.3),
                                                                      default=0), 2))
    fr = max(foot, key=lambda rc: (rc[1], rc[0]["y"])) if foot else None
    bands = [p["band"] for p in pages]
    bv, bc = _agg([b and b["y"] for b in bands], n, 0.01)
    footer = {"rule": {"y": fr[0]["y"], "color": fr[0]["color"], "pt": fr[0]["pt"]} if fr else None,
              "band": {"y": round(bv, 4), "color": _aggc([b and b["color"] for b in bands], n)[0]}
              if bv is not None and bc >= 0.5 else None}
    conf["footer.rule"] = fr[1] if fr else 0.0
    conf["footer.band"] = bc
    pv, pc = _agg([p["page_x1"] for p in pages], n, 0.01)
    if pv is not None and pc >= 0.5:
        footer["page_x1"] = round(pv, 4)
    conf["footer.page_x1"] = pc
    prof["footer"] = footer

    # palette from colour clusters over all pages
    bins = {}
    for p in pages:
        for k, v in p["bins"].items():
            e = bins.setdefault(k, [0, 0, 0, 0])
            for i in range(4):
                e[i] += v[i]
    cl = _clusters(bins)
    total = sum(c for _, c in cl) or 1
    strong = [(h, c) for h, c in cl if _lum(_rgb(h)) < 200 and c / total >= 0.01]
    light = [(h, c) for h, c in cl if _lum(_rgb(h)) >= 200 and c / total >= 0.01]

    def seen(h):  # share of pages where this colour covers at least 0.2% of the sampled pixels
        k = 0
        for p in pages:
            m = sum(v[0] for v in p["bins"].values() if cdist((v[1] / v[0], v[2] / v[0], v[3] / v[0]), h) < 0.11)
            k += m >= 0.002 * p["pixels"]
        return round(k / n, 2)

    pal = {}
    if strong:
        dark = [h for h, _ in strong if _lum(_rgb(h)) < 120]
        prim = dark[0] if dark else strong[0][0]      # the commonest dark colour: navy fills, headers, bars
        pal["primary"] = prim
        others = [h for h, _ in strong if cdist(h, prim) > 0.15 and _lum(_rgb(h)) >= 80]
        if others:
            pal["accent"] = others[0]
        lights = [h for h, _ in strong if 140 <= _lum(_rgb(h[0:6])) < 200 and h != prim]
        if lights:
            pal["accent_light"] = lights[0]
        prof["families"] = [[h, _darken(h)] for h, _ in strong[:4]]
        conf["families"] = round(statistics.mean(seen(h) for h, _ in strong[:4]), 2)
    kf, kc = _aggc([p["key_fill"] for p in pages], n, 0.05)
    if kf:
        pal["tint"] = kf
    elif light:
        pal["tint"] = light[0][0]
        kc = seen(light[0][0])
    tc, tcc = _aggc([p["text_color"] for p in pages], n, 0.06)
    if tc:
        pal["text"] = tc
    for k, h in pal.items():
        conf[f"palette.{k}"] = kc if k == "tint" else tcc if k == "text" else seen(h)
    prof["palette"] = pal
    prof["confidence"] = conf
    return prof


# A plain base for fields the pages did not give: black bold title, no rules, small grey notes, no footer marks.
NEUTRAL = {"schema": 1, "font": "Arial", "margin": 0.05, "palette": {}, "rules": [],
           "title": {"size": 0.04, "bold": True, "italic": False, "color": "000000", "case": "as-is", "top": 0.08,
                     "max_lines": 2},
           "body": {"size": 0.014, "row_pitch": 1.3, "air": 0},
           "table": {"header_rule": ["000000", 0.75], "row_rule": None, "last_rule": ["000000", 0.75]},
           "notes": {"size": 0.011, "color": "6E6E78", "italic": False, "run_on": False, "columns": 1,
                     "bottom": 0.96},
           "footer": {"rule": None, "band": None, "text": "none", "y": 0.95, "size": 0.013, "color": "404040",
                      "page_bar": False}}


def renderable(profile, base="neutral") -> dict:
    """The profile merged onto a base (NEUTRAL, a bundled slug or a dict), so render() has every required
    section. Sub-dicts merge key by key; what the profile measured wins. Fields taken from the base are listed
    under `from_base`."""
    b = (NEUTRAL if base == "neutral" else json.loads((STYLES / f"{base}.json").read_text())
         if isinstance(base, str) else base)
    out, taken = dict(b), []
    for k, v in profile.items():
        if k == "confidence":
            continue
        if isinstance(v, dict) and isinstance(b.get(k), dict):
            out[k] = {**b[k], **{kk: vv for kk, vv in v.items() if vv is not None}}
            taken += [f"{k}.{kk}" for kk in b[k] if kk not in v]
        else:
            out[k] = v
    taken += [k for k in b if k not in profile]
    out["from_base"] = sorted(taken)
    return out


# ---------- panel layout of one page (wave 4 P: exemplar grid) ----------

def _empty_runs(flags, lo):
    """[(start, end)] runs of False at least `lo` long, inside the flagged span (leading and trailing gaps dropped)."""
    idx = [i for i, v in enumerate(flags) if v]
    if not idx:
        return []
    out, i = [], idx[0]
    while i <= idx[-1]:
        if not flags[i]:
            e = i
            while not flags[e]:
                e += 1
            if e - i >= lo:
                out.append((i, e))
            i = e
        else:
            i += 1
    return out


def _lines_in(p, x0, y0, x1, y1):
    """Text-line tops and heights in a region: ink row runs between 0.5% and 3.5% of the page height."""
    return [(a, b - a) for a, b, n in p.runs(y0, y1, x0, x1)
            if 0.005 * p.h <= b - a <= 0.035 * p.h and n < 0.7 * (x1 - x0)]   # a header band is not a text line


def _same_rows(p, a, b):
    """Two regions side by side whose text lines sit on the same rows are columns of one table, not two panels."""
    la, lb = (_lines_in(p, *r) for r in (a, b))
    if min(len(la), len(lb)) < 4:
        return False
    few, many = sorted((la, lb), key=len)
    hit = sum(any(abs(t - u) <= 3 for u, _ in many) for t, _ in few)
    return hit >= 0.6 * len(few)


def _cut(p, x0, y0, x1, y1, depth=0):
    """XY-cut of the ink in a region into panel boxes [(x0, y0, x1, y1)] in pixels. Horizontal cuts at empty bands
    clearly taller than the region's own row gaps; vertical cuts at gutters of 2.5% of the width or more, unless
    the two sides share their text rows (table columns)."""
    W, H = p.w, p.h
    rows = [any(p.ink[y][x0:x1]) for y in range(y0, y1)]
    if not any(rows):
        return []
    ys = [i for i, v in enumerate(rows) if v]
    y0, y1 = y0 + ys[0], y0 + ys[-1] + 1
    cols = [False] * (x1 - x0)
    for y in range(y0, y1):
        r = p.ink[y]
        for x in range(x0, x1):
            if r[x]:
                cols[x - x0] = True
    xs = [i for i, v in enumerate(cols) if v]
    x0, x1 = x0 + xs[0], x0 + xs[-1] + 1
    rows = [any(p.ink[y][x0:x1]) for y in range(y0, y1)]
    gaps = _empty_runs(rows, 2)
    if depth < 3 and gaps:
        hs = sorted(e - s for s, e in gaps)
        typical = hs[len(hs) // 2] if len(hs) >= 4 else 0
        lim = max(0.04 * H, 2.2 * typical)   # group spacing inside one table is not a panel break
        cuts = [(s, e) for s, e in gaps if e - s >= lim]
        if cuts:
            out, a = [], y0
            for s, e in cuts:
                out += _cut(p, x0, a, x1, y0 + s, depth + 1)
                a = y0 + e
            return out + _cut(p, x0, a, x1, y1, depth + 1)
    if depth < 3:
        cols = [False] * (x1 - x0)
        for y in range(y0, y1):
            r = p.ink[y]
            for x in range(x0, x1):
                if r[x]:
                    cols[x - x0] = True
        gut = _empty_runs(cols, max(3, int(0.03 * W)))
        parts, a = [], x0
        for s, e in gut:
            parts.append((a, x0 + s))
            a = x0 + e
        parts.append((a, x1))
        merged = [parts[0]]
        for q in parts[1:]:   # table columns stay together
            if _same_rows(p, (merged[-1][0], y0, merged[-1][1], y1), (q[0], y0, q[1], y1)):
                merged[-1] = (merged[-1][0], q[1])
            else:
                merged.append(q)
        if len(merged) > 1:
            return [b for a_, b_ in merged for b in _cut(p, a_, y0, b_, y1, depth + 1)]
    return [(x0, y0, x1, y1)]


def _box_table(p, slabs, x0, y0, x1, y1):
    """Table measures of one box: text rows, row pitch, cap height, column spans, the header band and row rules."""
    W, H = p.w, p.h
    lines = _lines_in(p, x0, y0, x1, y1)
    out = {"lines": len(lines), "pitch": None, "cap": None, "columns": [], "header": None, "row_rule": None}
    if len(lines) >= 3:
        d = sorted(b[0] - a[0] for a, b in zip(lines, lines[1:]))
        out["pitch"] = d[len(d) // 2] / H
        out["cap"] = statistics.mode(h for _, h in lines) / H
        cols = [False] * (x1 - x0)
        for t, h in lines:
            for y in range(t, t + h):
                r = p.ink[y]
                for x in range(x0, x1):
                    if r[x]:
                        cols[x - x0] = True
        a = 0
        for s, e in _empty_runs(cols, max(3, int(0.012 * W))) + [(len(cols), len(cols))]:
            if s > a:
                out["columns"].append((round((x0 + a) / W, 4), round((x0 + s) / W, 4)))
            a = e
    inside = [s for s in slabs if y0 / H - 0.004 <= s["y"] <= y1 / H and s["x0"] < x1 / W and s["x1"] > x0 / W
              and min(s["x1"], x1 / W) - max(s["x0"], x0 / W) >= 0.5 * (x1 - x0) / W]
    band = next((s for s in inside if s["kind"] == "bar" and _lum(_rgb(s["color"])) < 150
                 and 0.012 <= s["h"] <= 0.09 and s["y"] <= y0 / H + 0.35 * (y1 - y0) / H), None)
    if band:   # a dark band near the top of the box with light text on it: the table header
        out["header"] = {"fill": band["color"], "y": band["y"], "h": band["h"]}
    rules = [s for s in inside if s["kind"] == "rule" and (not band or s["y"] > band["y"] + band["h"])]
    if len(rules) >= 3:
        col, _ = _aggc([r["color"] for r in rules], len(rules), 0.2)
        out["row_rule"] = [col, min(max(statistics.median(r["pt"] for r in rules), 0.25), 1.5)]
        out["rules"] = len(rules)
    return out


def measure_layout(path, page=None) -> dict:
    """The panel grid of one page, for drawing new content in the same boxes: `boxes` [{"x", "y", "w", "h"
    (fractions of the page), "lines", "pitch", "cap", "columns", "header", "row_rule", "kind"}] in reading order,
    the content area they were cut from, and the page's own `measure_page` under "page"."""
    p = path if isinstance(path, Page) else Page(path)
    m = page or measure_page(p)
    W, H = p.w, p.h
    top = int((m["content_top"] or 0.15) * H)
    wide = sorted(r["y"] for r in m["rules"] if r["x1"] - r["x0"] >= 0.6 and r["y"] > 0.8)
    bottom = int(min([m["notes"]["top"] if m["notes"] else 0.93] + wide[:1] + [(m["band"] or {}).get("y", 1)]) * H)
    x0, x1 = int(0.015 * W), int(0.985 * W)
    slabs = _slabs(p)
    boxes = []
    for bx0, by0, bx1, by1 in _cut(p, x0, top, x1, bottom):
        if (bx1 - bx0) < 0.08 * W or (by1 - by0) < 0.02 * H:   # a stray label or mark, not a panel
            continue
        t = _box_table(p, slabs, bx0, by0, bx1, by1)
        kind = "table" if t["lines"] >= 3 and len(t["columns"]) >= 2 else "text" if t["lines"] >= 2 else "figure"
        boxes.append({"x": round(bx0 / W, 4), "y": round(by0 / H, 4), "w": round((bx1 - bx0) / W, 4),
                      "h": round((by1 - by0) / H, 4), "kind": kind, **t})
    boxes.sort(key=lambda b: (round(b["y"] / 0.04), b["x"]))
    return {"size": (W, H), "content": [top / H, bottom / H], "boxes": boxes, "page": m}


# ---------- native .pptx ----------

_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def extract_pptx(path) -> dict:
    """Theme colours and fonts, and the title placeholder geometry and type, from a .pptx package."""
    import xml.etree.ElementTree as ET
    z = zipfile.ZipFile(path)
    names = z.namelist()
    pres = ET.fromstring(z.read("ppt/presentation.xml"))
    sz = pres.find(".//{http://schemas.openxmlformats.org/presentationml/2006/main}sldSz")
    cx, cy = int(sz.get("cx")), int(sz.get("cy"))
    theme_name = next((n for n in sorted(names) if re.match(r"ppt/theme/theme\d+\.xml$", n)), None)
    scheme, fonts = {}, {}
    if theme_name:
        th = ET.fromstring(z.read(theme_name))
        cs = th.find(f".//{_A}clrScheme")
        for el in cs if cs is not None else []:
            tag = el.tag.replace(_A, "")
            c = el.find(f"{_A}srgbClr")
            s = el.find(f"{_A}sysClr")
            scheme[tag] = (c.get("val") if c is not None else s.get("lastClr") if s is not None else None)
        for kind in ("major", "minor"):
            f = th.find(f".//{_A}{kind}Font/{_A}latin")
            if f is not None:
                fonts[kind] = f.get("typeface")
    alias = {"tx1": "dk1", "tx2": "dk2", "bg1": "lt1", "bg2": "lt2"}

    def colour(el):
        if el is None:
            return None
        c = el.find(f".//{_A}solidFill/{_A}srgbClr")
        if c is not None:
            return c.get("val").upper()
        c = el.find(f".//{_A}solidFill/{_A}schemeClr")
        if c is not None:
            return (scheme.get(alias.get(c.get("val"), c.get("val"))) or "").upper() or None
        return None

    title = None
    parts = sorted((n for n in names if re.match(r"ppt/slides/slide\d+\.xml$", n)),
                   key=lambda s: int(re.findall(r"\d+", s)[-1]))
    parts += sorted(n for n in names if re.match(r"ppt/slideLayouts/slideLayout\d+\.xml$", n))
    parts += sorted(n for n in names if re.match(r"ppt/slideMasters/slideMaster\d+\.xml$", n))
    master_style = next((el for n in parts if "slideMaster" in n for el in [ET.fromstring(z.read(n)).find(
        ".//{http://schemas.openxmlformats.org/presentationml/2006/main}titleStyle/" + _A + "lvl1pPr/" + _A + "defRPr")]
        if el is not None), None)
    for n in parts:
        root = ET.fromstring(z.read(n))
        for sp in root.iter("{http://schemas.openxmlformats.org/presentationml/2006/main}sp"):
            ph = sp.find(".//{http://schemas.openxmlformats.org/presentationml/2006/main}ph")
            if ph is None or ph.get("type") not in ("title", "ctrTitle"):
                continue
            off, ext = sp.find(f".//{_A}xfrm/{_A}off"), sp.find(f".//{_A}xfrm/{_A}ext")
            if off is None:
                continue
            rpr = sp.find(f".//{_A}r/{_A}rPr")
            bp = sp.find(f".//{_A}bodyPr")
            title = {"off": (int(off.get("x")), int(off.get("y"))), "ext": (int(ext.get("cx")), int(ext.get("cy"))),
                     "rpr": rpr, "lIns": int(bp.get("lIns", 91440)) if bp is not None else 91440,
                     "tIns": int(bp.get("tIns", 45720)) if bp is not None else 45720,
                     "anchor": bp.get("anchor", "t") if bp is not None else "t", "part": n}
            break
        if title:
            break
    face = fonts.get("major") or fonts.get("minor")
    known = {"Arial", "Helvetica", "Times New Roman"}
    prof = {"slug": Path(path).stem, "schema": 1, "measured_from": [Path(path).name],
            "font": face if face in known else "Arial",
            "font_observed": f"theme major {fonts.get('major')}, minor {fonts.get('minor')}"
            + ("" if face in known else "; not metric-known, drawn in Arial")}
    conf = {"font": 1.0 if face in known else 0.5}
    pal = {}
    if scheme:
        acc = [scheme.get(f"accent{i}") for i in range(1, 7) if scheme.get(f"accent{i}")]
        pal = {"primary": scheme.get("dk2"), "text": scheme.get("dk1"), "grey_faint": scheme.get("lt2")}
        others = [a for a in acc if a != pal["primary"]]
        if others:
            pal["accent"] = others[0]
        pal = {k: v.upper() for k, v in pal.items() if v}
        prof["families"] = [[a.upper(), _darken(a.upper())] for a in dict.fromkeys(acc[:4])]
        conf.update({f"palette.{k}": 0.6 for k in pal}, families=0.5)  # declared, not necessarily used on pages
    prof["palette"] = pal
    if title:
        rpr, lvl = title["rpr"], master_style      # the run's own props, else the master's title style
        get = lambda k: (rpr.get(k) if rpr is not None and rpr.get(k) is not None
                         else lvl.get(k) if lvl is not None else None)
        pt = int(get("sz")) / 100 if get("sz") else None
        x, y = title["off"]
        t = {"x": round((x + title["lIns"]) / cx, 4), "bold": get("b") in ("1", "true"),
             "italic": get("i") in ("1", "true"), "case": "as-is", "max_lines": 2}
        if pt:
            t["size"] = round(pt * 12700 / cy, 4)
            if title["anchor"] == "t":   # cap top = box top + inset + ASC em
                t["top"] = round((y + title["tIns"] + ASC * pt * 12700) / cy, 4)
        c = colour(rpr) or colour(lvl)
        if c:
            t["color"] = c
        prof["title"] = t
        conf.update({f"title.{k}": 0.9 for k in t if k not in ("case", "max_lines")})
    prof["confidence"] = conf
    return prof


# ---------- table micro-style (wave 4 Z) ----------

TAB_COV = 0.45      # a row of a table box is a rule or fill row when this share of its width is non-white
TAB_THICK = 1.8     # effective rule thickness (px, darkness-weighted) from which a header rule is "thick"
TAB_BOLD = 1.3      # a line whose mean stroke run is this many times the table median is bold
TAB_ITALIC = 1.08   # shear gain (forward over backward slant) from which a label is italic


def _row_runs(p, x0, y0, x1, y1):
    """Rule and fill runs of a box: rows whose non-white share passes TAB_COV, grouped. Each run: top, bottom
    (exclusive), kind (rule = thin; fill = light and thick; band = dark and thick), colour, effective thickness.
    A dark rule touching a fill (a rule under a header fill) is split off the fill."""
    wd = x1 - x0
    cov, mean_l = [], []
    for y in range(y0, y1):
        L, S = p.L[y][x0:x1], p.S[y][x0:x1]
        cov.append(sum(map(lambda l, s: l < 246 or s >= 14, L, S)) / wd)
        mean_l.append(sum(L) / wd)
    thin_max = max(3, round(0.005 * p.h))

    def colour(i, e):
        px = [p.px(x, y) for y in range(y0 + i, y0 + e) for x in range(x0, x1, 3)
              if p.L[y][x] < 246 or p.S[y][x] >= 14]
        bins = {}
        for c in px:   # the dominant colour: a fill's own, not its text's or anti-aliased edges'
            bins.setdefault((c[0] >> 4, c[1] >> 4, c[2] >> 4), []).append(c)
        mid = max(bins.values(), key=len) if bins else [(255, 255, 255)]
        col = tuple(statistics.median(c[k] for c in mid) for k in range(3))
        same = sum(1 for c in px if max(abs(c[k] - col[k]) for k in range(3)) <= 16) / max(len(px), 1)
        return col, same

    def dom(y):
        bins = {}
        for x in range(x0, x1, 2):
            if p.L[y][x] < 246 or p.S[y][x] >= 14:
                k = (p.R[y][x] >> 5, p.G[y][x] >> 5, p.B[y][x] >> 5)
                bins[k] = bins.get(k, 0) + 1
        return max(bins, key=bins.get) if bins else None

    def emit(i, e, out):
        n = e - i
        if n > thin_max:   # split where the row's dominant colour changes (a rule under a fill, a band over a fill)
            ds = [dom(y0 + k) for k in range(i, e)]
            cuts = [k for k in range(1, n) if ds[k] != ds[k - 1]]
            if cuts:
                segs, a = [], 0
                for c in cuts + [n]:
                    segs.append([a, c])
                    a = c
                ml = lambda sg: sum(mean_l[i + k] for k in range(*sg)) / (sg[1] - sg[0])
                keep = []   # a short segment stays only if clearly darker than its neighbours (a rule)
                for j, sg in enumerate(segs):
                    nb = [ml(segs[q]) for q in (j - 1, j + 1) if 0 <= q < len(segs) and segs[q][1] - segs[q][0] > thin_max]
                    if sg[1] - sg[0] <= thin_max and not (nb and ml(sg) < min(nb) - 30) and keep:
                        keep[-1][1] = sg[1]
                    elif keep and keep[-1][1] - keep[-1][0] <= thin_max and not (ml(keep[-1]) < ml(sg) - 30):
                        keep[-1][1] = sg[1]
                    else:
                        keep.append(list(sg))
                if len(keep) > 1:
                    for a, c in keep:
                        emit(i + a, i + c, out)
                    return
        col, same = colour(i, e)
        lo = max(0, i - 1)
        dark = [255 - mean_l[k] for k in range(lo, min(len(cov), e + 1))]
        eff = sum(dark) / max(max(dark), 1)
        thin = n <= thin_max
        big = n >= max(4, 0.012 * p.h)
        kind = ("rule" if thin and _lum(col) < 235 else None if thin else
                "band" if _lum(col) < 150 and big else "fill" if big and same >= 0.35 else None)
        if kind:
            out.append({"y0": y0 + i, "y1": y0 + e, "kind": kind, "color": _hex(col), "eff": round(eff, 2)})

    out, i = [], 0
    while i < len(cov):
        if cov[i] < TAB_COV:
            i += 1
            continue
        e = i
        while e < len(cov) and cov[e] >= TAB_COV:
            e += 1
        emit(i, e, out)
        i = e
    return out


def _stroke(p, y0, y1, x0, x1):
    """Mean horizontal ink-run length in the middle half of a text line (px): stroke weight."""
    lens = []
    h = y1 - y0
    for y in range(y0 + h // 4, y0 + max(3 * h // 4, h // 4 + 1)):
        row, run = p.ink[y], 0
        for x in range(x0, x1 + 1):
            if x < x1 and row[x]:
                run += 1
            elif run:
                lens.append(run)
                run = 0
    return statistics.mean(lens) if len(lens) >= 4 else None


def _slant(p, y0, y1, x0, x1):
    """Sharpness of the column profile sheared forward over the same shear backward (best of slants 0.1-0.3):
    about 1 for roman type, above TAB_ITALIC for italics (stems line up only once the rows are sheared back)."""
    h = y1 - y0
    pts = [(x, y - y0) for y in range(y0, y1) for x in range(x0, x1) if p.ink[y][x]]
    if len(pts) < 20 or h < 5:
        return 1.0

    def sharp(k):
        prof = {}
        for x, dy in pts:
            c = round(x + k * (dy - h / 2))
            prof[c] = prof.get(c, 0) + 1
        return sum(v * v for v in prof.values())
    return max(sharp(k) / max(sharp(-k), 1) for k in (0.1, 0.15, 0.2, 0.25, 0.3))  # mirror: blur cancels out


def _measure_box(p, x0, y0, x1, y1):
    W, H = p.w, p.h
    lines = _lines_in(p, x0, y0, x1, y1)
    runs = _row_runs(p, x0, y0, x1, y1)
    out = {"x": x0 / W, "y": y0 / H, "w": (x1 - x0) / W, "h": (y1 - y0) / H, "lines": len(lines)}
    if len(lines) < 3:
        return None
    # header: the first boundary (rule, band, or a fill with an empty label column) with text or a band above it
    # and half the lines below, in the top 45%; stacked boundaries (banner, spanner band, header fill, rule) chain
    lh = statistics.median(h for _, h in lines)
    lab_x = x0 + int(0.2 * (x1 - x0))
    no_label = lambda r: not any(any(p.ink[y][x0:lab_x]) for y in range(r["y0"], r["y1"]))
    ok = lambda r: r["kind"] in ("rule", "band") or (r["kind"] == "fill" and no_label(r))
    chain = []
    for r in runs:
        if not chain:
            if ok(r) and r["y0"] <= y0 + 0.45 * (y1 - y0) and sum(t >= r["y1"] for t, _ in lines) >= 0.5 * len(lines) \
                    and (r["kind"] != "rule" or any(t < r["y0"] for t, _ in lines)):
                chain.append(r)
        elif ok(r) and r["y0"] - chain[-1]["y1"] <= 0.6 * lh + 2 \
                and not any(chain[-1]["y1"] <= t and t + h <= r["y0"] for t, h in lines):
            chain.append(r)
        else:
            break
    head_end = chain[-1]["y1"] if chain else lines[0][0] + lines[0][1]
    head_run = chain[-1] if chain else None
    fills = [r for r in chain if r["kind"] in ("band", "fill") and r["y1"] >= head_end - 1.2 * lh]
    hf = fills[-1] if fills else None   # the fill the column-header row sits on
    band = hf if hf and hf["kind"] == "band" else None
    lfill = hf if hf and hf["kind"] == "fill" else None
    out["header_fill"] = "dark" if band else "light" if lfill else "none"
    out["header_fill_color"] = (band or lfill or {}).get("color")
    hr = head_run if head_run and head_run["kind"] == "rule" else None
    if band and not hr:  # a rule right under a dark band
        hr = next((r for r in runs if r["kind"] == "rule" and band["y1"] <= r["y0"] <= band["y1"] + 3), None)
    out["header_rule"] = "none" if not hr else "thick" if hr["eff"] >= TAB_THICK else "thin"
    out["header_rule_color"], out["header_rule_eff"] = (hr or {}).get("color"), (hr or {}).get("eff")
    body = [ln for ln in lines if ln[0] >= head_end]
    out["body_lines"] = len(body)
    brules = [r for r in runs if r["kind"] == "rule" and r["y0"] >= head_end and r["y1"] < y1 - 2]
    bfills = [r for r in runs if r["kind"] == "fill" and r["y1"] > head_end]
    fill_lines = [ln for ln in body if any(f["y0"] <= ln[0] + 1 and f["y1"] >= ln[0] + ln[1] - 1 for f in bfills)]
    alt = len(bfills) >= 3 and 0.3 <= len(fill_lines) / max(len(body), 1) <= 0.7 and \
        len({f["color"] for f in bfills}) <= 2 and all(
            sum(1 for ln in body if a["y1"] <= ln[0] < b["y0"]) == 1 for a, b in zip(bfills, bfills[1:]))
    out["rows"] = "banded" if alt else "rules" if len(brules) >= 0.5 * max(len(body) - 1, 1) and len(brules) >= 3 else "none"
    out["row_rule_color"] = _aggc([r["color"] for r in brules], len(brules), 0.2)[0] if brules else None
    out["body_fill"] = bool(fill_lines) or any(f["y0"] >= head_end for f in bfills)  # post hoc: merged text lines hide fills
    out["body_fill_color"] = _aggc([f["color"] for f in bfills], len(bfills), 0.05)[0] if bfills else None
    # label column: the first ink block of each line, up to the first gutter of 1.5% of the width
    gut = max(3, int(0.015 * W))
    strokes, labels = [], []
    for t, hgt in body:
        cols = [any(p.ink[y][x] for y in range(t, t + hgt)) for x in range(x0, x1)]
        xs = [i for i, v in enumerate(cols) if v]
        if not xs:
            continue
        a, e = xs[0], xs[0]
        for i in xs[1:]:
            if i - e > gut:
                break
            e = i
        labels.append((t, hgt, x0 + a, x0 + e + 1))
        strokes.append(_stroke(p, t, t + hgt, x0, x1))
    ok = [s for s in strokes if s]
    med = statistics.median(ok) if ok else None
    bold = [s and med and s >= TAB_BOLD * med for s in strokes]
    out["bold_rows"] = sum(bool(b) for b in bold) >= 1 and sum(not b for b in bold) >= 2
    slants = [_slant(p, t, t + hgt, a, min(b, a + int(0.25 * W))) for t, hgt, a, b in labels]
    out["italic_rows"] = sum(s >= TAB_ITALIC for s in slants) >= 1 and sum(s < TAB_ITALIC for s in slants) >= 1
    out["slants"] = [round(s, 3) for s in slants]
    out["strokes"] = [round(s / med, 2) if s and med else None for s in strokes]
    lx = sorted(a for _, _, a, _ in labels)
    base = statistics.median_low(lx[:max(1, len(lx) // 3)]) if lx else 0
    near = [a for a in lx if abs(a - base) <= 0.002 * W + 1]
    ind = [a for a in lx if 0.004 * W < a - base <= 0.06 * W]
    out["indent"] = len(ind) >= 1 and len(near) >= 2
    out["indent_w"] = round(statistics.median(a - base for a in ind) / W, 4) if ind else None
    return out


def measure_table(path, page=None) -> dict:
    """Table micro-style of one page from pixels: per table box the header fill (none / light / dark) and colour,
    the header rule (none / thin / thick), body-row separation (none / rules / banded), tinted body rows, bold and
    italic rows, indented labels; and the main table (most body lines) with its width against the content width."""
    p = path if isinstance(path, Page) else Page(path)
    lay = measure_layout(p, page)
    m = lay["page"]
    tabs = []
    for b in lay["boxes"]:
        if b["kind"] != "table":
            continue
        x0, y0 = int(b["x"] * p.w), int(b["y"] * p.h)
        t = _measure_box(p, x0, y0, x0 + int(b["w"] * p.w), y0 + int(b["h"] * p.h))
        if t:
            t["columns"] = len(b["columns"])
            t["ink_cols"] = sum(c1 - c0 for c0, c1 in b["columns"])
            tabs.append(t)
    if not tabs:
        return {"tables": 0}
    main = max(tabs, key=lambda t: t["body_lines"])
    margin = m.get("margin") or 0.05
    content = max(1 - 2 * margin, 0.5)
    return {"tables": len(tabs), "main": main, "all": tabs,
            "header_fill": main["header_fill"], "header_rule": main["header_rule"], "rows": main["rows"],
            "body_fill": any(t["body_fill"] for t in tabs), "bold_rows": any(t["bold_rows"] for t in tabs),
            "italic_rows": any(t["italic_rows"] for t in tabs), "indent": any(t["indent"] for t in tabs),
            "full_width": main["w"] / content >= 0.9, "width": round(main["w"] / content, 3)}


_NEG_PAREN = re.compile(r"\(\$?\d[\d,]*\.?\d*%?x?\)")
_NEG_MINUS = re.compile(r"(?:^|(?<=\s))[-−–]\$?\d[\d,]*\.?\d*%?x?(?=\s|$)")
_AMOUNT = re.compile(r"(?:^|(?<=[\s(]))(\$?)\d{1,3}(?:,\d{3})+(?:\.\d+)?(?=[\s)]|$)|(?:^|(?<=[\s(]))(\$?)\d+\.\d{1,2}(?=[\s)]|$)")


def number_format(texts) -> dict:
    """Number conventions from stored page text: negatives in parentheses or with a minus; the dollar sign on every
    amount, on first and total rows only, or never (share of plain amounts that carry `$`)."""
    t = "\n".join(texts)
    paren, minus = len(_NEG_PAREN.findall(t)), len(_NEG_MINUS.findall(t))
    amts = _AMOUNT.findall(t)
    dol = sum(1 for a, b in amts if a or b)
    share = dol / len(amts) if amts else 0
    return {"negative": "parens" if paren > minus else "minus" if minus else "none",
            "dollar": "none" if share < 0.03 else "all" if share >= 0.7 else "first_total",
            "counts": {"paren": paren, "minus": minus, "amounts": len(amts), "dollar": dol}}


def _vote(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return None, 0.0
    best = max(set(vals), key=lambda v: (vals.count(v), str(v)))
    return best, round(vals.count(best) / len(vals), 2)


def extract_table(pages, texts=()) -> dict:
    """Per-filing table profile from table pages (paths or `measure_table` results) and their stored text: a
    `table` and `numbers` section for `render_pptx` (opt-in fields), `labels` (the voted attribute per id of
    protocol Z) and `confidence` (share of pages agreeing)."""
    ms = [m if isinstance(m, dict) else measure_table(m) for m in pages]
    ms = [m for m in ms if m.get("tables")]
    lab, conf = {}, {}
    for k in ("header_fill", "header_rule", "rows", "body_fill", "bold_rows", "italic_rows", "indent", "full_width"):
        lab[k], conf[k] = _vote([m[k] for m in ms])
    nf = number_format(texts) if texts else None
    if nf:
        lab["negative"], lab["dollar"] = nf["negative"], nf["dollar"]
    table, numbers = {}, {}
    mains = [m["main"] for m in ms]
    if lab.get("header_fill") in ("dark", "light"):
        cs = [t["header_fill_color"] for t in mains if t["header_fill"] == lab["header_fill"] and t["header_fill_color"]]
        if cs:
            table["header_fill"] = _aggc(cs, len(cs))[0]
            if lab["header_fill"] == "dark":
                table["header_color"] = "FFFFFF"
    if lab.get("header_rule") == "none":
        table["header_rule"] = None
    elif lab.get("header_rule"):
        cs = [t["header_rule_color"] for t in mains if t["header_rule"] == lab["header_rule"]]
        table["header_rule"] = [_aggc(cs, len(cs))[0] if cs else "000000", 1.5 if lab["header_rule"] == "thick" else 0.75]
    if lab.get("rows") == "rules":
        cs = [t["row_rule_color"] for t in mains if t["row_rule_color"]]
        table["row_rule"] = [_aggc(cs, len(cs))[0] if cs else "BFBFBF", 0.5]
    elif lab.get("rows") in ("none", "banded"):
        table["row_rule"] = None
    if lab.get("rows") == "banded":
        cs = [t["body_fill_color"] for t in mains if t["rows"] == "banded" and t["body_fill_color"]]
        if cs:
            table["band_fill"] = _aggc(cs, len(cs))[0]
    if lab.get("body_fill"):
        cs = [t["body_fill_color"] for m in ms for t in m["all"] if t["body_fill"] and t["rows"] != "banded" and t["body_fill_color"]]
        if cs:
            table["subtotal_fill"] = _aggc(cs, len(cs))[0]
    if lab.get("bold_rows") is False:
        table["subtotal_bold"] = False
    if lab.get("italic_rows") is not None:
        table["ratio_italic"] = lab["italic_rows"]
    if lab.get("indent") is False:
        table["indent"] = 0
    else:
        ws = [t["indent_w"] for m in ms for t in m["all"] if t.get("indent_w")]
        if ws:
            table["indent"] = round(statistics.median(ws), 4)
    if lab.get("full_width") is False:
        ws = [m["width"] for m in ms]
        table["max_width"] = round(statistics.median(ws), 3)
    if nf:
        numbers["negative"] = nf["negative"] if nf["negative"] != "none" else None
        numbers["dollar"] = nf["dollar"] if nf["dollar"] != "none" else None
        numbers = {k: v for k, v in numbers.items() if v}
    return {"table": table, "numbers": numbers, "labels": lab, "confidence": conf, "pages": len(ms)}
