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
import xml.etree.ElementTree as ET
from pathlib import Path

from .fidelity import _read_bmp, boxy, same_line, side_gutter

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


def _base_cap(mask, run, x0, x1):
    """A text-line run's cap: down to the last row with at least a quarter of the peak ink (as `_line`), so the
    sparse descender rows of p, g and y are not counted."""
    prof = [sum(mask[y][x0:x1]) for y in range(run[0], run[1])]
    peak = max(prof)
    return max(i for i, v in enumerate(prof) if v >= 0.25 * peak) + 1


def measure_page(path, baseline=False) -> dict:
    """Raw per-page measures, fractions of page height / width. Missing fields are None. `baseline` (opt-in,
    HOR-r3): body lines are measured to their baseline, so descenders never count as cap height."""
    p = path if isinstance(path, Page) else Page(path)
    W, H = p.w, p.h
    out = {"name": p.name, "size": (W, H)}
    slabs = _slabs(p)
    out["rules"] = [s for s in slabs if s["kind"] == "rule"]
    rule_rows = {y for s in out["rules"] if s["x1"] - s["x0"] >= 0.6  # page-wide rules; table rules are content
                 for y in range(round(s["y"] * H), round((s["y"] + s["h"]) * H) + 1)}

    def inked(y0, y1, a, b):  # which columns of [a, b) have ink on rows [y0, y1): one byte each, nonzero = ink
        acc = 0
        for y in range(y0, y1):
            acc |= int.from_bytes(p.ink[y][a:b], "big")
        return acc.to_bytes(b - a, "big")

    def boxed(r, a, b):
        cs = [i for i, v in enumerate(inked(r[0], r[1], a, b)) if v]
        return boxy([sum(p.ink[y][a:b]) for y in range(r[0], r[1])], cs[-1] + 1 - cs[0], W)

    # title: the first tall line in the top 30%, between 16% and 75% of the width (as fidelity.heading), skipping
    # filled badges; on a side-title page (a full-height gutter at 15-30% of the width) the
    # left column instead, falling back to the top band if that column holds no title
    colink = inked(int(0.02 * H), int(0.92 * H), 0, W)
    gut = side_gutter(lambda x: colink[x] != 0, W)
    cand, side = [], None
    for x0, x1, sd in ([(int(0.005 * W), gut[0], gut)] if gut else []) + [(int(0.16 * W), int(0.75 * W), None)]:
        cand = [r for r in p.runs(0, int(0.3 * H), x0, x1, floor=0.02) if r[1] - r[0] > 0.018 * H
                and r[2] >= 0.1 * (x1 - x0) and r[0] > 0.005 * H  # ink from the top edge is a corner shape or band
                and not boxed(r, x0, x1)]                         # (Kroll), not a title
        if cand and sd:   # the first title line must not run on across the gutter (a word space, not a gutter)
            k = cand[0][1] - cand[0][0]
            band = range(max(0, cand[0][0] - k), min(H, cand[0][1] + k))
            sw = min(W, sd[1] + 3 * k) - sd[1]
            if same_line([sum(p.ink[y][sd[1]:sd[1] + sw]) for y in band], cand[0][0] - band[0],
                         cand[0][1] - band[0], sw):
                cand = []
        if cand:
            side = sd
            break
    title = sub = None
    end = int(0.12 * H)
    if cand:
        t0, t1, _ = cand[0]
        seg = (x0, x1) if side else _segment(p, t0, t1, max(6, int(1.2 * (t1 - t0)))) or (x0, x1)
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
        # flush: no other text sits more than 0.05 of the width left of the title on its own rows (when some does,
        # the line found is probably a panel header beside the real title)
        lo = min(int(0.015 * W), ln["x0"])
        edge = next((lo + i for i, v in enumerate(inked(ln["top"], ln["top"] + ln["cap"], lo, ln["x0"] + 1)) if v),
                    ln["x0"])
        title = {"top": ln["top"] / H, "cap": ln["cap"] / H, "x": ln["x0"] / W, "color": ln["color"],
                 "stroke": ln["stroke"], "lines": len(lines), "pitch": (lines[1]["top"] - ln["top"]) / H
                 if len(lines) > 1 else None, "position": "side" if side else "top",
                 "flush": ln["x0"] - edge <= 0.05 * W}
        if side:
            title["column"] = side[0] / W
        if sub:
            sub = {"top": sub["top"] / H, "cap": sub["cap"] / H, "color": sub["color"], "stroke": sub["stroke"],
                   "after_title": (sub["top"] - lines[-1]["top"]) / H}
    out["title"], out["subtitle"] = title, sub

    # content: the first ink row below the heading block, skipping rules; beside a side title, the first ink row
    # right of the gutter from just above the title's top (the body panel starts level with the title)
    if side:
        ct = next((y for y in range(max(0, int(title["top"] * H - 0.02 * H)), int(0.5 * H))
                   if any(p.ink[y][side[1]:]) and y not in rule_rows), None)
    else:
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
    on = [x for x in range(side[1] if side else int(0.015 * W), int(0.985 * W))  # not page-edge frames or, on a
          if colc[x] >= 0.02 * H]                                                  # side-title page, the title column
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
        pool += [_base_cap(dark, r, sx0, sx1) if baseline else r[1] - r[0] for r in rs]
        if len(rs) > len(best):
            best = rs
    body = None
    if len(best) >= 4:
        cap = statistics.mode(pool)                 # the commonest line height: digit rows (cap only)
        d = [b[0] - a[0] for a, b in zip(best, best[1:]) if cap < b[0] - a[0] <= 2.6 * cap]
        pitch = statistics.median(d) if d else None
        b = {"cap": cap, "kind": "baseline"} if baseline else _body_from_runs(pool, d)  # tight pitch: paragraph gaps inflate the median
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


def _agg(vals, n, tol, rel=False, q=None):
    """Median (or the `q` quantile, lower value) of the found values and the share of all n pages within tol of it."""
    vals = [v for v in vals if v is not None]
    if not vals:
        return None, 0.0
    m = sorted(vals)[int(q * (len(vals) - 1))] if q is not None else statistics.median(vals)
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


def _title_observation(page):
    """Only the raster detector's measurements. Ignore metadata and untyped input."""
    t = page.get("title") if isinstance(page, dict) else None
    if not isinstance(t, dict):
        return {}
    row = {}
    for key in ("top", "x", "stroke", "cap", "column", "pitch"):
        v = t.get(key)
        if type(v) in (int, float) and 0 <= v <= 1 and (v or key not in ("cap", "column")):
            row[key] = v
    color = t.get("color")
    if type(color) is str and re.fullmatch(r"[0-9a-fA-F]{6}", color):
        row["color"] = color.upper()
    if type(t.get("position")) is str and t["position"] in ("top", "side"):
        row["position"] = t["position"]
    if row.get("position") != "side":
        row.pop("column", None)
    if type(t.get("lines")) is int and t["lines"] > 0:
        row["lines"] = t["lines"]
    if "top" in row:
        row["flush"] = t.get("flush", True) is True
    return row


def title_support(pages, *, evidence_ids=None):
    """Describe co-occurrence of the raster title profile, without changing extraction.

    Pass analyzed pages and optionally one reviewed evidence ID per independent page,
    reusing it for copies. The caller establishes independence. Missing fields count
    against joint support. Counts are diagnostics, not approval or confidence scores.
    """
    rows = [_title_observation(p) for p in pages]
    observations = len(rows)
    if evidence_ids is not None:
        if not isinstance(evidence_ids, (list, tuple)) or len(evidence_ids) != observations:
            raise ValueError("expected one evidence ID per page")
        unique = {}
        for key, row in zip(evidence_ids, rows):
            if type(key) is not str or not key or key.strip() != key or not key.isprintable():
                raise ValueError("invalid evidence ID")
            if unique.setdefault(key, row) != row:
                raise ValueError("conflicting title evidence for repeated ID")
        rows = list(unique.values())

    for row in rows:
        if "cap" in row:
            row["size"] = row["cap"] / CAP
        if "stroke" in row:
            row["bold"] = row["stroke"] >= 0.17

    tol = {"top": 0.006, "x": 0.01, "size": 0.08, "color": 0.08, "column": 0.01}
    profile, fields = {}, {}
    unmeasured = ["font", "italic", "case", "max_lines"]
    complete = joint = set(range(len(rows)))
    for key in ("position", "bold", "top", "x", "size", "color", "column"):
        if key == "column" and profile.get("position") != "side":
            continue
        observed = {i: r[key] for i, r in enumerate(rows) if key in r}
        complete = complete.intersection(observed)
        values = list(observed.values())
        if not values:
            unmeasured.append(key)
            fields[key] = {"observed": 0, "matched": 0}
            joint = set()
            continue
        if key == "position":
            target = "side" if values.count("side") * 2 > len(values) else "top"
        elif key == "bold":
            target = sum(values) * 2 >= len(values)
        elif key == "color":
            target = _aggc(values, len(values))[0]
        else:
            target = statistics.median(values)
        profile[key] = round(target, 4) if isinstance(target, float) else target
        if key == "color":
            matched = {i for i, v in observed.items() if cdist(v, target) <= tol[key]}
        elif key in tol:
            limit = tol[key] * target if key == "size" else tol[key]
            matched = {i for i, v in observed.items() if abs(v - target) <= limit
                       and (key != "top" or rows[i]["flush"])}
        else:
            matched = {i for i, v in observed.items() if v == target}
        joint = joint.intersection(matched)
        fields[key] = {"observed": len(values), "matched": len(matched)}
    return {"observations": observations, "units": len(rows), "duplicates": observations - len(rows),
            "independence": "unavailable" if evidence_ids is None else "reviewed_ids",
            "complete": len(complete), "incomplete": len(rows) - len(complete), "joint": len(joint),
            "nonflush": sum(r.get("flush") is False for r in rows), "size_unit": "em/page_height",
            "fields": fields, "profile": profile, "unmeasured": unmeasured}


def extract(paths, slug="auto", body=None) -> dict:
    """A schema-1 profile from page images of one firm, with `confidence` per field (0-1). Opt-in (HOR-r3):
    `body="baseline"` measures body lines to the baseline (descenders never count as cap); `body="table"` also
    takes the lower quartile over the pages, not the median: the body size sets table type, and a filing's prose
    and summary pages run larger than its tables."""
    pages = [p if isinstance(p, dict) else measure_page(p, baseline=body in ("baseline", "table")) for p in paths]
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
    v, c = _agg([t and t["top"] for t in T], n, 0.006)
    put("title.top", v, round(c * sum(1 for t in T if t and t.get("flush", True)) / max(1, sum(1 for t in T if t)), 2))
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
        sides = [t.get("position") == "side" for t in T if t]
        maj = sum(sides) * 2 > len(sides)
        prof["title"]["position"] = "side" if maj else "top"
        conf["title.position"] = round(sum(s == maj for s in sides) / n, 2)
        if maj:
            put("title.column", *_agg([t.get("column") for t in T if t], n, 0.01))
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
    put("body.size", *_agg([b and b["cap"] / CAP for b in Bd], n, 0.12, rel=True, q=0.25 if body == "table" else None))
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


# ---------- native .pptx (wave 5 AC: docs/research/protocols/AC-native.md) ----------
# Reads only OOXML semantics: placeholder types, geometry, run / paragraph / line / table-cell properties, the theme
# and the text. Never shape names or custom properties (a test renames every shape and expects the same profile).

_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_PM = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
_EMU_IN, _PT = 914400, 12700
_ALIAS = {"tx1": "dk1", "tx2": "dk2", "bg1": "lt1", "bg2": "lt2"}
_NUM = re.compile(r"^\(?[-−–]?\s?[$€£]?\s?\(?\d[\d,]*(\.\d+)?\s?[%x]?\)?$")


def _mode(vals, key=lambda v: v):
    """Most common value (by `key`); ties go to the larger value. None when empty."""
    vals = [v for v in vals if v is not None]
    if not vals:
        return None
    cnt = {}
    for v in vals:
        cnt.setdefault(key(v), []).append(v)
    best = max(cnt.values(), key=lambda g: (len(g), g[0] if not isinstance(g[0], (list, dict, tuple)) else 0))
    return best[0]


def _mods(c, v):
    """A colour element's lumMod / lumOff (HSL lightness, as Office applies them) on hex `v`."""
    mod = c.find(f"{_A}lumMod")
    off = c.find(f"{_A}lumOff")
    if v is None or (mod is None and off is None):
        return v
    import colorsys
    h, l_, s_ = colorsys.rgb_to_hls(*(q / 255 for q in _rgb(v)))
    l_ = l_ * (int(mod.get("val")) / 100000 if mod is not None else 1) + (int(off.get("val")) / 100000 if off is not None else 0)
    return _hex(q * 255 for q in colorsys.hls_to_rgb(h, min(max(l_, 0), 1), s_))


def _fill_of(el, scheme):
    """Hex of a solidFill child of `el` (srgbClr or schemeClr, lumMod / lumOff applied), None for noFill or nothing."""
    if el is None:
        return None
    f = el.find(f"{_A}solidFill")
    if f is None:
        return None
    c = f.find(f"{_A}srgbClr")
    if c is not None:
        return _mods(c, c.get("val").upper())
    c = f.find(f"{_A}schemeClr")
    if c is not None:
        v = scheme.get(_ALIAS.get(c.get("val"), c.get("val")))
        return _mods(c, v.upper()) if v else None
    return None


def _line_of(ln, scheme):
    """(colour, pt, dash) of an a:ln / a:lnB element; colour None when there is no line."""
    if ln is None or ln.find(f"{_A}noFill") is not None:
        return None, 0, None
    c = _fill_of(ln, scheme)
    d = ln.find(f"{_A}prstDash")
    return c, round(int(ln.get("w", "12700")) / _PT, 3), d.get("val") if d is not None else None


def _paras(tx, scheme, dflt=()):
    """Paragraphs of a text body; run properties a run leaves out come from `dflt` (inherited a:defRPr elements, the
    nearest first: the shape's own list style, then its layout and master placeholder, then the master text style)."""
    out = []
    if tx is None:
        return out
    own = tx.find(f"{_A}lstStyle/{_A}lvl1pPr/{_A}defRPr")
    chain = ([own] if own is not None else []) + list(dflt)
    for p in tx.findall(f"{_A}p"):
        ppr = p.find(f"{_A}pPr")
        runs = []
        for r in [q for q in p if q.tag in (f"{_A}r", f"{_A}fld")]:
            rpr, t = r.find(f"{_A}rPr"), r.find(f"{_A}t")
            rpr = rpr if rpr is not None else ET.Element("x")
            get = lambda k: next((e.get(k) for e in [rpr] + chain if e.get(k) is not None), None)
            colour = _fill_of(rpr, scheme) or next((c for e in chain for c in [_fill_of(e, scheme)] if c), None)
            lat = rpr.find(f"{_A}latin")
            if lat is None:
                lat = next((e.find(f"{_A}latin") for e in chain if e.find(f"{_A}latin") is not None), None)
            runs.append({"t": t.text or "" if t is not None else "", "sz": int(get("sz")) / 100 if get("sz") else None,
                         "b": get("b") in ("1", "true"), "i": get("i") in ("1", "true"),
                         "u": get("u") not in (None, "none"), "color": colour,
                         "font": lat.get("typeface") if lat is not None else None,
                         "pitch": lat.get("pitchFamily") if lat is not None else None,
                         "spc": int(get("spc")) if get("spc") else None})
        out.append({"algn": ppr.get("algn", "l") if ppr is not None else "l",
                    "marL": int(ppr.get("marL", 0)) if ppr is not None else 0,
                    "marR": int(ppr.get("marR", 0)) if ppr is not None else 0,
                    "runs": runs, "text": "".join(r["t"] for r in runs)})
    return out


def _xf(el):
    off, ext = el.find(f"{_A}off"), el.find(f"{_A}ext")
    if off is None or ext is None:
        return None
    return int(off.get("x")), int(off.get("y")), int(ext.get("cx")), int(ext.get("cy"))


def _table_styles(z, scheme):
    """styleId -> {part: (fill hex, text hex, bold)} from ppt/tableStyles.xml, for wholeTbl, firstRow, band1H. A
    built-in style the file does not embed cannot be read and is skipped."""
    if "ppt/tableStyles.xml" not in z.namelist():
        return {}
    out = {}
    for st in ET.fromstring(z.read("ppt/tableStyles.xml")).findall(f"{_A}tblStyle"):
        parts = {}
        for part in ("wholeTbl", "firstRow", "band1H"):
            el = st.find(f"{_A}{part}")
            if el is None:
                continue
            tx = el.find(f"{_A}tcTxStyle")
            ink = None
            if tx is not None:
                holder = ET.Element("x")
                holder.append(ET.Element(f"{_A}solidFill"))
                for c in tx:
                    if c.tag in (f"{_A}schemeClr", f"{_A}srgbClr"):
                        holder[0].append(c)
                ink = _fill_of(holder, scheme)
            parts[part] = (_fill_of(el.find(f"{_A}tcStyle/{_A}fill"), scheme), ink,
                           tx is not None and tx.get("b") == "on")
        out[st.get("styleId")] = parts
    return out


def _walk(tree, scheme, tf=lambda x, y, w, h: (x, y, w, h), inh=lambda ph: (None, [], []), furn=False, ts=None):
    """Shapes of a spTree, group transforms applied: dicts with kind sp | ln | tbl | pic and EMU geometry.
    furn: a master or layout tree, whose placeholders are prompts (not drawn on slides) and whose other shapes are
    drawn behind every slide that uses it; they are marked furn."""
    out = []
    for el in tree:
        tag = el.tag.replace(_PM, "")
        if furn and el.find(f".//{_PM}nvPr/{_PM}ph") is not None and tag != "grpSp":
            continue
        if tag == "grpSp":
            g = el.find(f"{_PM}grpSpPr/{_A}xfrm")
            o, ch = _xf(g) if g is not None else None, None
            if g is not None:
                co, ce = g.find(f"{_A}chOff"), g.find(f"{_A}chExt")
                ch = (int(co.get("x")), int(co.get("y")), int(ce.get("cx")) or 1, int(ce.get("cy")) or 1) \
                    if co is not None and ce is not None else None
            if o and ch:
                sx, sy = o[2] / ch[2] if ch[2] else 1, o[3] / ch[3] if ch[3] else 1
                inner = (lambda f, o=o, ch=ch, sx=sx, sy=sy: lambda x, y, w, h: f(
                    o[0] + (x - ch[0]) * sx, o[1] + (y - ch[1]) * sy, w * sx, h * sy))(tf)
            else:
                inner = tf
            out += _walk(el, scheme, inner, inh, furn, ts)
        elif tag == "sp":
            sppr = el.find(f"{_PM}spPr")
            g = sppr.find(f"{_A}xfrm") if sppr is not None else None
            ph = el.find(f".//{_PM}nvPr/{_PM}ph")
            ig, dflt, isp = inh(ph) if ph is not None else (None, [], [])
            if g is None or _xf(g) is None:
                g = ig   # a placeholder without its own frame sits where its layout or master puts it
            if g is None or _xf(g) is None:
                continue
            x, y, w, h = tf(*_xf(g))
            geom = sppr.find(f"{_A}prstGeom")
            bp = el.find(f".//{_A}bodyPr")
            paras = _paras(el.find(f"{_PM}txBody"), scheme, dflt)
            ln_ = _line_of(sppr.find(f"{_A}ln"), scheme)
            if (geom is not None and geom.get("prst") in ("line", "straightConnector1") or not w or not h) and ln_[0] \
                    and not any(p["text"].strip() for p in paras):   # a line drawn as a shape
                out.append({"kind": "ln", "x1": x, "y1": y, "x2": x + w, "y2": y + h, "color": ln_[0], "pt": ln_[1],
                            "dash": ln_[2], "furn": furn})
                continue
            own_fill = _fill_of(sppr, scheme) if sppr.find(f"{_A}noFill") is None else None
            fill = own_fill if own_fill or sppr.find(f"{_A}noFill") is not None else next(
                (f for q in isp for f in [_fill_of(q, scheme)] if f), None)   # a placeholder fills as its layout's
            out.append({"kind": "sp", "furn": furn, "x": x, "y": y, "w": w, "h": h,
                        "ph": ph.get("type", "body") if ph is not None else None,
                        "prst": geom.get("prst") if geom is not None else None, "fill": fill,
                        "line": _line_of(sppr.find(f"{_A}ln"), scheme),
                        "vert": bp.get("vert") if bp is not None else None,
                        "anchor": bp.get("anchor", "t") if bp is not None else "t",
                        "tIns": int(bp.get("tIns", 45720)) if bp is not None else 45720,
                        "bIns": int(bp.get("bIns", 45720)) if bp is not None else 45720,
                        "lIns": int(bp.get("lIns", 91440)) if bp is not None else 91440,
                        "rIns": int(bp.get("rIns", 91440)) if bp is not None else 91440,
                        "paras": paras})
        elif tag == "cxnSp":
            g = el.find(f"{_PM}spPr/{_A}xfrm")
            if g is None or _xf(g) is None:
                continue
            x, y, w, h = tf(*_xf(g))
            c, pt, dash = _line_of(el.find(f"{_PM}spPr/{_A}ln"), scheme)
            if c:
                out.append({"kind": "ln", "x1": x, "y1": y, "x2": x + w, "y2": y + h, "color": c, "pt": pt, "dash": dash,
                            "furn": furn})
        elif tag == "pic":   # geometry only: a picture is never read or copied
            g = el.find(f"{_PM}spPr/{_A}xfrm")
            if g is not None and _xf(g):
                x, y, w, h = tf(*_xf(g))
                out.append({"kind": "pic", "x": x, "y": y, "w": w, "h": h, "furn": furn})
        elif tag == "graphicFrame":
            tbl = el.find(f".//{_A}tbl")
            g = el.find(f"{_PM}xfrm")
            if tbl is None or g is None:
                continue
            x, y, _, _ = tf(*_xf(g))
            cols = [int(c.get("w")) for c in tbl.findall(f"{_A}tblGrid/{_A}gridCol")]
            rows = []
            tp = tbl.find(f"{_A}tblPr")
            sty = (ts or {}).get(tp.findtext(f"{_A}tableStyleId") if tp is not None else None) or {}
            on = lambda k: tp is not None and tp.get(k) in ("1", "true")

            def part(i):   # the table style part a row takes: header, banded body row, else the whole table
                if i == 0 and on("firstRow") and "firstRow" in sty:
                    return sty["firstRow"]
                if on("bandRow") and (i - on("firstRow")) % 2 == 0 and "band1H" in sty:
                    return (sty["band1H"][0] or (sty.get("wholeTbl") or (None,) * 3)[0],) + (sty.get("wholeTbl") or (None,) * 3)[1:]
                return sty.get("wholeTbl") or (None, None, False)

            def style_rpr(i):
                fill_, ink, bold_ = part(i)
                d = ET.Element(f"{_A}defRPr", {"b": "1"} if bold_ else {})
                if ink:
                    f_ = ET.SubElement(d, f"{_A}solidFill")
                    ET.SubElement(f_, f"{_A}srgbClr", {"val": ink})
                return [d] if sty else []
            for ri, tr in enumerate(tbl.findall(f"{_A}tr")):
                cells = []
                for tc in tr.findall(f"{_A}tc"):
                    pr = tc.find(f"{_A}tcPr")
                    pr = pr if pr is not None else ET.Element("x")
                    own = _fill_of(pr, scheme) if pr.find(f"{_A}noFill") is None else None
                    fill_ = own if own or pr.find(f"{_A}noFill") is not None or not sty else part(ri)[0]
                    cells.append({"paras": _paras(tc.find(f"{_A}txBody"), scheme, style_rpr(ri)), "fill": fill_,
                                  "T": _line_of(pr.find(f"{_A}lnT"), scheme), "B": _line_of(pr.find(f"{_A}lnB"), scheme),
                                  "marT": int(pr.get("marT", 45720))})
                rows.append({"h": int(tr.get("h")), "cells": cells})
            out.append({"kind": "tbl", "x": x, "y": y, "w": sum(cols), "h": sum(r["h"] for r in rows), "cols": cols,
                        "rows": rows, "furn": furn})
    return out


def _text(e):
    return "\n".join(p["text"] for p in e.get("paras", []))


def _run0(e):
    return next((r for p in e.get("paras", []) for r in p["runs"] if r["t"].strip()), None)


def _cell_text(c):
    return " ".join(p["text"] for p in c["paras"]).strip()


def _is_num(t):
    return bool(_NUM.match(t.replace(" ", ""))) if t else False


def _rel_target(z, part, kind):
    """The part `part` points to with a relationship of type ending in `kind` (slideLayout, slideMaster), or None."""
    rels = part.rsplit("/", 1)[0] + "/_rels/" + part.rsplit("/", 1)[1] + ".rels"
    if rels not in z.namelist():
        return None
    for r in ET.fromstring(z.read(rels)):
        if r.get("Type", "").endswith("/" + kind):
            t = r.get("Target")
            base = part.rsplit("/", 1)[0].split("/")
            for seg in t.split("/"):
                if seg == "..":
                    base = base[:-1]
                elif seg != ".":
                    base.append(seg)
            return "/".join(base)
    return None


def _inheritance(z, slide_part):
    """ph -> (frame, [defRPr...]) from the slide's layout and master: the matching placeholder by idx, else type;
    the master's title or body text style last."""
    lay = _rel_target(z, slide_part, "slideLayout")
    mas = _rel_target(z, lay, "slideMaster") if lay else None
    trees = [ET.fromstring(z.read(p)) for p in (lay, mas) if p and p in z.namelist()]
    norm = lambda t: {"ctrTitle": "title", None: "body", "subTitle": "body", "obj": "body"}.get(t, t)

    def find(root, typ, idx):
        sps = [(sp, sp.find(f".//{_PM}nvPr/{_PM}ph")) for sp in root.iter(f"{_PM}sp")]
        sps = [(sp, ph) for sp, ph in sps if ph is not None]
        hit = next((sp for sp, ph in sps if idx is not None and ph.get("idx") == idx), None)
        return hit if hit is not None else next((sp for sp, ph in sps if norm(ph.get("type")) == norm(typ)), None)

    def inh(ph):
        typ, idx = ph.get("type"), ph.get("idx")
        frame, chain, sppr = None, [], []
        for root in trees:
            sp = find(root, typ, idx)
            if sp is None:
                continue
            if sp.find(f"{_PM}spPr") is not None:
                sppr.append(sp.find(f"{_PM}spPr"))
            g = sp.find(f"{_PM}spPr/{_A}xfrm")
            if frame is None and g is not None and _xf(g):
                frame = g
            d = sp.find(f".//{_A}lstStyle/{_A}lvl1pPr/{_A}defRPr")
            if d is not None:
                chain.append(d)
        if trees and len(trees) > 1:
            style = "titleStyle" if norm(typ) == "title" else "bodyStyle" if norm(typ) == "body" else "otherStyle"
            d = trees[-1].find(f".//{_PM}txStyles/{_PM}{style}/{_A}lvl1pPr/{_A}defRPr")
            if d is not None:
                chain.append(d)
        return frame, chain, sppr
    return inh


def _read_pptx(path):
    ET_ = ET
    z = zipfile.ZipFile(path)
    names = z.namelist()
    pres = ET_.fromstring(z.read("ppt/presentation.xml"))
    sz = pres.find(f".//{_PM}sldSz")
    cx, cy = int(sz.get("cx")), int(sz.get("cy"))
    scheme, fonts = {}, {}
    theme_name = next((n for n in sorted(names) if re.match(r"ppt/theme/theme\d+\.xml$", n)), None)
    if theme_name:
        th = ET_.fromstring(z.read(theme_name))
        cs = th.find(f".//{_A}clrScheme")
        for el in cs if cs is not None else []:
            c, s = el.find(f"{_A}srgbClr"), el.find(f"{_A}sysClr")
            scheme[el.tag.replace(_A, "")] = c.get("val") if c is not None else s.get("lastClr") if s is not None else None
        for kind in ("major", "minor"):
            f = th.find(f".//{_A}{kind}Font/{_A}latin")
            if f is not None:
                fonts[kind] = f.get("typeface")
    order = [n for n in names if re.match(r"ppt/slides/slide\d+\.xml$", n)]
    order.sort(key=lambda s: int(re.findall(r"\d+", s)[-1]))
    slides, furn, bgs = [], {}, []
    tstyles = _table_styles(z, scheme)
    _bg = lambda root: _fill_of(root.find(f"{_PM}cSld/{_PM}bg/{_PM}bgPr"), scheme)   # a solid background, else None

    def behind(part):   # a master's or layout's own shapes, cached; (shapes, showMasterSp)
        if part not in furn:
            root = ET_.fromstring(z.read(part)) if part and part in names else None
            tree = root.find(f"{_PM}cSld/{_PM}spTree") if root is not None else None
            furn[part] = (_walk(tree, scheme, furn=True) if tree is not None else [],
                          root is None or root.get("showMasterSp") != "0")
        return furn[part]
    for n in order:
        root = ET_.fromstring(z.read(n))
        tree = root.find(f"{_PM}cSld/{_PM}spTree")
        own = _walk(tree, scheme, inh=_inheritance(z, n), ts=tstyles) if tree is not None else []
        lay = _rel_target(z, n, "slideLayout")
        mas = _rel_target(z, lay, "slideMaster") if lay else None
        back = []
        if root.get("showMasterSp") != "0":   # the slide shows its layout's and (unless hidden) master's shapes
            lay_sh, show_mas = behind(lay)
            back = (behind(mas)[0] if show_mas else []) + lay_sh
        slides.append([dict(e) for e in back] + own)
        bgs.append(next((c for part in (n, lay, mas) if part and part in names for c in [_bg(ET_.fromstring(z.read(part)))]
                         if c), None))
    masters = [ET_.fromstring(z.read(n)) for n in sorted(names) if re.match(r"ppt/(slideLayouts|slideMasters)/.*\.xml$", n)]
    return {"cx": cx, "cy": cy, "scheme": scheme, "fonts": fonts, "slides": slides, "masters": masters, "names": names,
            "bgs": bgs}


def _face_asc(face):
    from .render_pptx import _FACES
    return _FACES.get(face, _FACES["Arial"])["asc"]


def _slide_roles(els, cx, cy, page):
    """Furniture of one slide: title, subtitle, header rules, logo, tag, notes, footer; the rest is content."""
    sps = [e for e in els if e["kind"] == "sp"]
    lns = [e for e in els if e["kind"] == "ln"]
    r = {"title": next((e for e in sps if e["ph"] in ("title", "ctrTitle")), None)}
    if r["title"] is None:  # no placeholder: the biggest text in the top 25%
        top = [e for e in sps if e["y"] < 0.25 * cy and _run0(e) and _run0(e)["sz"]]
        r["title"] = max(top, key=lambda e: _run0(e)["sz"], default=None)
    t = r["title"]
    if t and _run0(t) and _run0(t)["sz"]:   # a small title over a much larger headline is a kicker: the headline leads
        tsz = _run0(t)["sz"]
        head = [e for e in sps if e is not t and _run0(e) and 1.4 * tsz <= (_run0(e)["sz"] or 0) <= 3 * tsz
                and e["w"] >= 0.3 * cx and abs(e["x"] + e["lIns"] - t["x"] - t["lIns"]) <= 0.01 * cx and t["y"] <= e["y"] <= t["y"] + t["h"] + 1.5 * tsz * _PT
                and sum(1 for p in e["paras"] if p["text"].strip()) <= 3]
        if head:
            t = r["title"] = min(head, key=lambda e: e["y"])
    used = {id(t)} if t else set()
    # page number: the slide-number placeholder, or the slide's own number alone, in the bottom 15%
    pn = next((e for e in sps if e["y"] > 0.85 * cy and (_text(e).strip() == str(page) or e["ph"] == "sldNum"
                                                          and _text(e).strip())), None)
    r["page"] = pn
    if pn:
        used.add(id(pn))
        same = [e for e in sps if id(e) not in used and abs(e["y"] - pn["y"]) <= 0.004 * cy and _text(e).strip()]
        r["footer_text"] = same
        used |= {id(e) for e in same}
        r["page_bar"] = next((e for e in lns if abs(e["x1"] - e["x2"]) < 1 and e["y1"] <= pn["y"] + pn["h"]
                              and e["y2"] >= pn["y"] and abs((e["x1"] - (pn["x"] + pn["w"] / 2))) < 0.04 * cx), None)
    else:
        r["footer_text"], r["page_bar"] = [], None
    # subtitle: flush with the title, starting within two title lines below it, smaller type
    sub = None
    if t and _run0(t):
        tb = t["y"] + t["h"]
        tsz = _run0(t)["sz"] or 0
        # at most two short paragraphs in a box no taller than three of its lines: not a body text frame
        short = lambda e: sum(1 for p in e["paras"] if p["text"].strip()) <= 2 and e["h"] <= 3 * 1.2 * (
            _run0(e)["sz"] or 99) * _PT + 0.12 * _EMU_IN
        cand = [e for e in sps if id(e) not in used and _run0(e) and abs(e["x"] + e["lIns"] - t["x"] - t["lIns"]) <= 0.003 * cx
                and tb - 0.002 * cy <= e["y"] <= tb + 2.2 * tsz * _PT and (_run0(e)["sz"] or 99) < tsz and short(e)]
        sub = min(cand, key=lambda e: e["y"], default=None)
    r["subtitle"] = sub
    if sub:
        used.add(id(sub))
    head_end = (sub or t)["y"] + (sub or t)["h"] if (sub or t) else 0.15 * cy
    # header shapes: other shapes wholly inside the heading band
    r["header"] = [e for e in sps if id(e) not in used and e["y"] + e["h"] <= head_end + 0.01 * cy
                   and e["y"] < 0.3 * cy]
    used |= {id(e) for e in r["header"]}
    # notes: the lowest wide block of small text above the footer
    low = [e for e in sps if id(e) not in used and e["y"] > 0.5 * cy and _run0(e) and (_run0(e)["sz"] or 99) <= 9.5
           and e["w"] >= 0.2 * cx and not e["fill"] and not e["furn"]]   # master text is chrome, not the page's notes
    notes = []
    if low:
        bot = max(e["y"] + e["h"] for e in low)
        notes = sorted((e for e in low if abs(e["y"] + e["h"] - bot) <= 0.01 * cy or abs(e["y"] - max(
            low, key=lambda q: q["y"] + q["h"])["y"]) <= 0.002 * cy), key=lambda e: e["x"])
    r["notes"] = notes
    used |= {id(e) for e in notes}
    r["content"] = [e for e in els if id(e) not in used]
    return r


def _tables(slides):
    """Standard tables (a header row, then body rows), with the role of each body row."""
    out = []
    for els in slides:
        for e in els:
            if e["kind"] != "tbl" or len(e["rows"]) < 2 or len(e["cols"]) < 2:
                continue
            first = e["rows"][0]["cells"]
            # labelled panel: a filled label column of bold white text, no header row
            if all(r["cells"][0]["fill"] and r["cells"][0]["fill"] != (r["cells"][1]["fill"] or "") for r in e["rows"]):
                out.append(dict(e, role="labelled"))
                continue
            out.append(dict(e, role="table"))
    return out


def _numbers(tables):
    """Number conventions from table cells as drawn."""
    paren = minus = space = nospace = 0
    first_dol = rest_dol = rest_amt = 0
    hang = nohang = 0
    for tb in tables:
        body = tb["rows"][1:]
        for i, r in enumerate(body):
            key = any(c["T"][0] for c in r["cells"]) or any(ru["b"] for c in r["cells"] for p in c["paras"] for ru in p["runs"])
            for c in r["cells"][1:]:
                t = _cell_text(c)
                if not _is_num(t):
                    continue
                paren += bool(re.match(r"^\(.*\d.*\)$", t))
                minus += bool(re.match(r"^[-−–]", t))
                if re.match(r"^\(?[$€£] \d", t) or re.search(r"\d [%x]\)?$", t):
                    space += 1
                elif re.match(r"^\(?[$€£]\d", t) or re.search(r"\d[%x]\)?$", t):
                    nospace += 1
                if re.search(r"\d", t) and "%" not in t and not t.rstrip(")").endswith("x"):
                    lead = bool(re.match(r"^\(?[$€£]", t))   # a leading $: "-$4.2" is a negative written as is
                    if i == 0:
                        first_dol += lead
                    elif not key:
                        rest_amt += 1
                        rest_dol += lead
                m = max((p["marR"] for p in c["paras"]), default=0)
                if not t.endswith(")"):
                    hang += m > 0
                    nohang += m == 0
    out = {}
    if paren and not minus:
        out["negative"] = "parens"
    elif minus and not paren:
        out["negative"] = "minus"
    if first_dol and rest_amt and rest_dol == 0:
        out["dollar"] = "first_total"
    if space or nospace:
        out["space"] = space > nospace
    if hang:
        out["hang_parens"] = True
    return out


def _football(r, cx, cy):
    """Marks of one football-field slide, or None: gridlines, reference lines, tick colour, bands with their bar
    fills and row-label colours, bars, the bar height over the row pitch and the axis."""
    c = r["content"]
    vl = [e for e in c if e["kind"] == "ln" and abs(e["x1"] - e["x2"]) < 1 and e["y2"] - e["y1"] > 0.1 * cy]
    groups = {}
    for e in vl:
        groups.setdefault((e["color"], e["pt"], e["dash"]), []).append(e)
    grid = max((g for k, g in groups.items() if not k[2] and len(g) >= 3), key=len, default=[])
    bands = [e for e in c if e["kind"] == "sp" and e["vert"] in ("vert270", "vert") and e["fill"]]
    if not grid or not bands:
        return None
    gx0 = min(e["x1"] for e in grid)
    axis = max((e for e in c if e["kind"] == "ln" and abs(e["y1"] - e["y2"]) < 1 and e["x1"] >= gx0 - 1
                and e["x2"] - e["x1"] > 0.2 * cx), key=lambda e: e["y1"], default=None)
    refs = [e for e in vl if e not in grid]
    ticks = [e for e in c if e["kind"] == "sp" and axis and axis["y1"] <= e["y"] <= axis["y1"] + 0.06 * cy
             and _is_num(_text(e).strip()) and _run0(e)]
    bars = sorted((e for e in c if e["kind"] == "sp" and e["fill"] and not _text(e).strip() and e["prst"] == "rect"
                   and e["x"] >= gx0 - 0.1 * cx and e["h"] < 0.12 * cy and e not in bands), key=lambda e: e["y"])
    labels = [e for e in c if e["kind"] == "sp" and _run0(e) and e["x"] < gx0 and e not in bands
              and any(b["x"] + b["w"] <= e["x"] for b in bands) and _run0(e)["b"]]
    alts = [e for e in c if e["kind"] == "sp" and not e["fill"] and e["line"][0] and e["line"][2] and e["x"] >= gx0 - 1
            and not _text(e).strip()]
    out = {"alts": alts, "grid": grid, "refs": refs, "axis": axis, "bands": sorted(bands, key=lambda e: e["y"]), "bars": bars,
           "tick": _mode([_run0(e)["color"] for e in ticks]), "labels": labels}
    cys = [b["y"] + b["h"] / 2 for b in bars]
    d = sorted(b - a for a, b in zip(cys, cys[1:]) if b - a > 0.002 * cy)
    out["pitch"] = d[0] if d else None
    out["bar_h"] = _mode([b["h"] for b in bars])
    return out


def _legend_fills(roles):
    """Series colours of chart legends in order: small filled squares, each with a text box right beside it."""
    best = []
    for r in roles:
        sps = [e for e in r["content"] if e["kind"] == "sp"]
        keys = sorted((e for e in sps if e["fill"] and not _text(e).strip() and e["w"] < 0.03 * 12192000
                       and abs(e["w"] - e["h"]) <= 0.1 * max(e["w"], 1)
                       and any(q is not e and _text(q).strip() and abs(q["x"] - (e["x"] + e["w"])) < 0.1 * _EMU_IN
                               and abs((q["y"] + q["h"] / 2) - (e["y"] + e["h"] / 2)) < 0.1 * _EMU_IN for q in sps)),
                      key=lambda e: (round(e["y"] / 50000), e["x"]))
        if len(keys) > len(best):
            best = keys
    return [e["fill"] for e in best]


def _band_label_colour(f, band):
    ls = [e for e in f["labels"] if band["y"] <= e["y"] + e["h"] / 2 <= band["y"] + band["h"]]
    return _mode([_run0(e)["color"] for e in ls])


def _panel_titles(r, cx, cy):
    """(title box, units box or None, rule line or None, table) for each table with a bold text box right above."""
    out = []
    sps = [e for e in r["content"] if e["kind"] == "sp" and _run0(e)]
    for tb in (e for e in r["content"] if e["kind"] == "tbl"):
        above = [e for e in sps if e["y"] + e["h"] <= tb["y"] + 1 and tb["y"] - (e["y"] + e["h"]) <= 0.3 * _EMU_IN
                 and min(e["x"] + e["w"], tb["x"] + tb["w"]) - max(e["x"], tb["x"]) >= 0.5 * tb["w"]]
        if not above:
            continue
        low = max(above, key=lambda e: e["y"])
        stack = [e for e in above if abs(e["y"] + e["h"] - low["y"]) <= 1 and abs(e["x"] - low["x"]) <= 1]
        title, units = (stack[0], low) if stack else (low, None)
        # a regular-weight title is taken only when it spans the whole table (a spanner covers a group of columns)
        if not _run0(title)["b"] and units is None and not (title["x"] <= tb["x"] + 1
                                                             and title["x"] + title["w"] >= tb["x"] + tb["w"] - 1):
            continue
        rule = next((e for e in r["content"] if e["kind"] == "ln" and abs(e["y1"] - e["y2"]) < 1
                     and low["y"] + low["h"] <= e["y1"] <= tb["y"] and abs(e["x1"] - low["x"]) <= 1), None)
        out.append((title, units, rule, tb))
    return out


def extract_pptx(path) -> dict:
    """A schema-1 profile from a native .pptx: the theme (palette, fonts) and, voted over the slides, the title,
    subtitle, header rules, logo block and tag, notes, footer, body type and row pitch, tables (rules, fills, key
    rows, indents, number conventions) and football-field marks. `confidence` is the share of slides agreeing."""
    d = _read_pptx(path)
    cx, cy, scheme, fonts = d["cx"], d["cy"], d["scheme"], d["fonts"]
    n = max(len(d["slides"]), 1)
    fx = lambda v: round(v / cx, 4)
    fy = lambda v: round(v / cy, 4)
    em = lambda pt: round(pt * _PT / cy, 4)
    roles = [_slide_roles(els, cx, cy, i) for i, els in enumerate(d["slides"], 1)]
    prof = {"slug": Path(path).stem, "schema": 1, "measured_from": [Path(path).name]}
    conf = {}

    def vote(path_, vals, key=None):
        vals_ = [v for v in vals if v is not None]
        v = _mode(vals_, key or (lambda q: q if not isinstance(q, float) else round(q, 3)))
        if v is None:
            return None
        k = key or (lambda q: q if not isinstance(q, float) else round(q, 3))
        conf[path_] = round(sum(k(q) == k(v) for q in vals_) / n, 2)
        return v

    # fonts: the theme's major (title) and minor (body) faces; runs that carry a pitch family declare the pair form
    runs = [ru for r in roles for e in [r["title"]] if e for p in e["paras"] for ru in p["runs"]]
    major, minor = fonts.get("major") or fonts.get("minor") or "Arial", fonts.get("minor") or fonts.get("major") or "Arial"
    token = {"+mj-lt": major, "+mn-lt": minor}
    title_face = _mode([token.get(ru["font"], ru["font"]) for ru in runs]) or major
    if any(ru["pitch"] for ru in runs):
        prof["font"] = {"title": title_face, "body": minor}
        if any(ru["pitch"] == "18" for ru in runs):
            prof["font"]["generic"] = "serif"
    else:
        prof["font"] = minor
    prof["font_observed"] = f"theme major {fonts.get('major')}, minor {fonts.get('minor')}"
    conf["font"] = 0.9

    # palette: the theme slots render_pptx writes (dk2/accent1 primary, accent2 accent, accent3 primary_mid,
    # accent4 accent_light, accent5 grey, accent6 grey_light, lt2 grey_faint); text and tint come from the slides
    pal = {}
    for k, slot in (("primary", "accent1"), ("accent", "accent2"), ("primary_mid", "accent3"),
                    ("accent_light", "accent4"), ("grey", "accent5"), ("grey_light", "accent6"),
                    ("grey_faint", "lt2")):
        if scheme.get(slot) and scheme[slot].upper() not in ("FFFFFF", "000000"):   # paper or ink is no role
            pal[k] = scheme[slot].upper()
    if scheme.get("dk2") and "primary" not in pal:
        pal["primary"] = scheme["dk2"].upper()

    # title
    T = [r["title"] for r in roles if r["title"] and _run0(r["title"])]
    if T:
        t = {}
        r0 = lambda e: _run0(e)
        szs = [r0(e)["sz"] for e in T if r0(e)["sz"]]
        rep2 = [v for v in set(szs) if szs.count(v) >= 2]
        size = max(rep2) if rep2 else vote("title.size", szs)
        asc = _face_asc(title_face)
        t["size"] = em(size) if size else None

        def block_top(e):   # where the first line box starts, for top, centre and bottom anchored frames
            if e["anchor"] == "t":
                return e["y"] + e["tIns"]
            blk = max(1, sum(1 for p in e["paras"] if p["text"].strip())) * r0(e)["sz"] * 1.2 * _PT
            if e["anchor"] == "b":
                return e["y"] + e["h"] - e["bIns"] - blk
            return e["y"] + (e["h"] + e["tIns"] - e["bIns"] - blk) / 2
        t["top"] = fy(vote("title.top", [block_top(e) + asc * r0(e)["sz"] * _PT for e in T if r0(e)["sz"]],
                           key=lambda v: round(v / cy, 3)))
        t["x"] = fx(vote("title.x", [e["x"] + e["lIns"] for e in T], key=lambda v: round(v / cx, 3)))   # text edges
        # right edge: of titles at the house size, the widest frame used twice, else the widest (frames fitted to text)
        x1s = [round((e["x"] + e["w"] - e["rIns"]) / cx, 3) for e in T if r0(e)["sz"] == size] or \
            [round((e["x"] + e["w"] - e["rIns"]) / cx, 3) for e in T]
        rep_x1 = [v for v in set(x1s) if x1s.count(v) >= 2]
        t["x1"] = max(rep_x1 or x1s)
        t["bold"] = vote("title.bold", [r0(e)["b"] for e in T])
        t["italic"] = vote("title.italic", [r0(e)["i"] for e in T])
        t["color"] = vote("title.color", [r0(e)["color"] for e in T]) or (scheme.get("dk1") or "000000").upper()
        # a light title on a dark band: the profile has no band, so the title takes the band's colour on white
        band = lambda e, r: e["fill"] or next((q["fill"] for q in r["content"] + r["header"] if q["kind"] == "sp"
                                               and q["fill"] and not _text(q).strip() and q["w"] >= 0.5 * cx
                                               and q["x"] <= e["x"] + e["w"] / 2 <= q["x"] + q["w"]
                                               and q["y"] <= e["y"] + e["h"] / 2 <= q["y"] + q["h"]), None)
        bf = _mode([band(r["title"], r) for r in roles if r["title"] in T])
        if bf and _lum(_rgb(t["color"])) > 180 and _lum(_rgb(bf)) < 150:
            t["color"] = bf
            t.pop("x"), t.pop("x1")   # the text sat inside the band's frame: without the band it takes the margin
        texts = [_text(e) for e in T]
        letters = [ch for s in texts for ch in s if ch.isalpha()]
        lower_words = lambda s: [w for w in s.split()[1:] if w[:1].isalpha() and sum(ch.isupper() for ch in w) <= 1]
        if letters and all(ch.isupper() for ch in letters):
            t["case"] = "upper"
        elif any(lower_words(s) for s in texts) and all(not w[:1].isupper() for s in texts for w in lower_words(s)):
            t["case"] = "sentence"
        else:
            t["case"] = "as-is"
        t["max_lines"] = max(2, max(len(e["paras"]) for e in T))
        prof["title"] = {k: v for k, v in t.items() if v is not None}

    # subtitle
    S = [(r["title"], r["subtitle"]) for r in roles if r["subtitle"] and r["title"]]
    szs_ = [_run0(e)["sz"] for _, e in S]
    if S and (n <= 2 or max(szs_.count(v) for v in szs_) >= 2):   # a subtitle style seen once (a cover) is no style
        s = {}
        sz = vote("subtitle.size", [_run0(e)["sz"] for _, e in S])
        s["size"] = em(sz) if sz else None
        s["bold"] = vote("subtitle.bold", [_run0(e)["b"] for _, e in S])
        s["italic"] = vote("subtitle.italic", [_run0(e)["i"] for _, e in S])
        s["color"] = vote("subtitle.color", [_run0(e)["color"] for _, e in S]) or (scheme.get("dk1") or "000000").upper()
        s["gap"] = fy(vote("subtitle.gap", [e["y"] - (t_["y"] + t_["h"]) for t_, e in S], key=lambda v: round(v / cy, 3)))
        s["gap"] = max(s["gap"], 0.0)
        s["max_lines"] = max(1, max(len(e["paras"]) for _, e in S))
        prof["subtitle"] = {k: v for k, v in s.items() if v is not None}

    # header rules: horizontal lines above the content at the same place on at least half the slides
    def hlines(r, lo, hi, minw):
        return [e for e in r["content"] if e["kind"] == "ln" and abs(e["y1"] - e["y2"]) < 1
                and lo * cy <= e["y1"] <= hi * cy and e["x2"] - e["x1"] >= minw * cx]
    groups = []
    for i, r in enumerate(roles):
        first = min((e["y"] for e in r["content"] if e["kind"] in ("tbl", "sp") and not e["furn"]), default=cy)
        for e in hlines(r, 0, 0.35, 0.05):
            if e["y1"] > first + 0.002 * cy:
                continue
            g = next((g for g in groups if abs(g[0]["y1"] - e["y1"]) <= 0.003 * cy and i not in g[1]), None)
            if g:
                g[1].add(i)
            else:
                groups.append([e, {i}])
    rules = []
    for e, pages in sorted(groups, key=lambda g: g[0]["y1"]):
        if len(pages) * 2 >= n:
            rules.append({"y": fy(e["y1"]), "x0": fx(e["x1"]), "x1": fx(e["x2"]), "color": e["color"], "pt": e["pt"]})
    prof["rules"] = rules
    conf["rules"] = round(min((len(p) for _, p in groups if len(p) * 2 >= n), default=n) / n, 2)

    # logo block and tag: other shapes in the heading band
    H = [e for r in roles for e in r["header"]]
    tags = [e for e in H if _run0(e) and _run0(e)["spc"] is not None]
    logos = [e for e in H if e not in tags and e["prst"] == "rect" and e["anchor"] == "ctr"]
    if logos:
        lg = _mode(logos, key=lambda e: (round(e["x"] / cx, 3), round(e["y"] / cy, 3)))
        prof["logo"] = {"x": fx(lg["x"]), "y": fy(lg["y"]), "w": fx(lg["w"]), "h": fy(lg["h"]),
                        "text": "firm" if _text(lg).strip() else None}
        if _run0(lg) and _run0(lg)["color"]:
            prof["logo"]["color"] = _run0(lg)["color"]
        if _run0(lg):
            prof["logo"]["align"] = {"l": "l", "ctr": "ctr", "r": "r"}.get(lg["paras"][0]["algn"], "l")
    # a tag is short furniture text repeated on half the slides ("CONFIDENTIAL"); one-off text is the deck's content
    # and must never be copied onto new pages. Letter-spaced text in the heading band, or a confidentiality mark
    # anywhere (many houses put it in the footer or on the master)
    mark = re.compile(r"(?i)^(strictly |highly |private (and|&) )?(confidential|privileged|draft|restricted|internal)")
    tags += [e for r in roles for e in r["content"] + r["header"] + r["footer_text"] if e["kind"] == "sp"
             and e not in tags and _run0(e) and mark.match(_text(e).strip())]
    tags = [e for e in tags if len(_text(e)) <= 40 and sum(_text(q) == _text(e) for q in tags) * 2 >= n]
    if tags:
        tg = _mode(tags, key=lambda e: _text(e))
        ru = _run0(tg)
        prof["tag"] = {"text": _text(tg), "x1": fx(tg["x"] + tg["w"]), "y": fy(tg["y"]), "size": em(ru["sz"]),
                       "color": ru["color"], "spacing": ru["spc"]}

    # footer: page number, text beside it, page bar, rule, band
    P = [r for r in roles if r["page"]]
    ft = {}
    if P:
        ft["y"] = fy(vote("footer.y", [r["page"]["y"] for r in P], key=lambda v: round(v / cy, 3)))
        ft["page_x1"] = fx(vote("footer.page_x1", [r["page"]["x"] + r["page"]["w"] for r in P],
                                key=lambda v: round(v / cx, 3)))
        ft["size"] = em(vote("footer.size", [_run0(r["page"])["sz"] for r in P]))
        ft["color"] = vote("footer.color", [_run0(r["page"])["color"] for r in P])
        ft["text"] = vote("footer.text", ["firm" if r["footer_text"] else "none" for r in P])
        bars = [("right" if r["page_bar"]["x1"] > r["page"]["x"] + r["page"]["w"] / 2 else "left") if r["page_bar"]
                else False for r in P]
        ft["page_bar"] = vote("footer.page_bar", bars)
    fr = []
    for r in roles:
        ls = hlines(r, 0.85, 1.0, 0.5)
        fr.append(max(ls, key=lambda e: e["x2"] - e["x1"]) if ls else None)
    fv = vote("footer.rule", [(round(e["y1"] / cy, 3), e["color"], e["pt"]) if e else None for e in fr])
    if fv and sum(1 for e in fr if e) * 2 >= n:
        e = next(e for e in fr if e and (round(e["y1"] / cy, 3), e["color"], e["pt"]) == fv)
        ft["rule"] = {"y": fy(e["y1"]), "color": e["color"], "pt": e["pt"], "x0": fx(e["x1"]), "x1": fx(e["x2"])}
    else:
        ft["rule"] = None
    bands = [next((e for e in r["content"] if e["kind"] == "sp" and e["fill"] and e["w"] >= 0.95 * cx
                   and e["y"] >= 0.8 * cy and e["y"] + e["h"] >= 0.99 * cy and not _text(e).strip()), None) for r in roles]
    if sum(1 for b in bands if b) * 2 >= n:
        b = _mode([b for b in bands if b], key=lambda e: (round(e["y"] / cy, 3), e["fill"]))
        ft["band"] = {"y": fy(b["y"]), "color": b["fill"]}
    else:
        ft["band"] = None
    prof["footer"] = ft

    # notes
    N = [r["notes"] for r in roles if r["notes"]]
    if N:
        nt = {}
        rr = [_run0(ns[0]) for ns in N]
        nt["size"] = em(vote("notes.size", [ru["sz"] for ru in rr]))
        nt["color"] = vote("notes.color", [ru["color"] for ru in rr])
        nt["italic"] = vote("notes.italic", [ru["i"] for ru in rr])
        nt["columns"] = vote("notes.columns", [len(ns) for ns in N])
        nt["x0"] = fx(vote("notes.x0", [ns[0]["x"] for ns in N], key=lambda v: round(v / cx, 3)))
        nt["x1"] = fx(vote("notes.x1", [ns[-1]["x"] + ns[-1]["w"] for ns in N], key=lambda v: round(v / cx, 3)))
        bots = [max(e["y"] + e["h"] for e in ns) for ns in N]
        if ft.get("rule"):   # a block too tall for under the footer rule sits 0.04 in above it: not its bottom
            moved = ft["rule"]["y"] * cy - 0.04 * _EMU_IN
            bots = [b for b in bots if abs(b - moved) > 0.002 * cy] or bots
        nt["bottom"] = fy(vote("notes.bottom", bots, key=lambda v: round(v / cy, 3)))
        lines = [p["text"] for ns in N for e in ns for p in e["paras"]]
        starts = sum(1 for ln in lines[1:] if re.match(r"\s*\(\d{1,2}\)\s", ln))
        mid = sum(1 for ln in lines if re.search(r"[.;]\s+\(\d{1,2}\)\s", ln))
        nt["run_on"] = not starts and mid > 0
        prof["notes"] = nt

    # tables
    tabs = [tb for tb in _tables([r["content"] for r in roles])]
    std = [tb for tb in tabs if tb["role"] == "table"]
    tb_out, body_pts, pitch, extra = {}, [], [], []
    if std:
        hd = [tb["rows"][0]["cells"] for tb in std]
        hrun = lambda c: next((ru for p in c["paras"] for ru in p["runs"] if ru["t"].strip()), None)
        tb_out["header_color"] = _mode([hrun(c)["color"] for cs in hd for c in cs[1:] if hrun(c)])
        tb_out["header_bold"] = _mode([hrun(c)["b"] for cs in hd for c in cs[1:] if hrun(c)])
        hf = _mode([cs[-1]["fill"] or "none" for cs in hd])
        tb_out["header_fill"] = None if hf == "none" else hf
        hb = _mode([cs[-1]["B"][:2] if cs[-1]["B"][0] else ("none", 0) for cs in hd])
        tb_out["header_rule"] = None if hb[0] == "none" else [hb[0], hb[1]]
        corner = [(hrun(cs[0]), hrun(cs[-1])) for cs in hd if hrun(cs[0]) and hrun(cs[-1])]
        if corner and _mode([(a["i"], a["u"], a["color"]) != (b["i"], b["u"], b["color"]) for a, b in corner]):
            a = _mode([a for a, _ in corner], key=lambda a: (a["i"], a["u"], a["color"]))
            tb_out["corner"] = {"italic": a["i"], "underline": a["u"], "color": a["color"]}
        last, rowr, sub_b, sub_f, hil, band, ratio = [], [], [], [], [], [], []
        body_col = _mode([ru["color"] for tb in std for r in tb["rows"][1:] for c in r["cells"] for p in c["paras"]
                          for ru in p["runs"] if ru["t"].strip() and not ru["b"]])
        # a subtotal opens with the heavy rule the header closes on (else the primary at 1 pt); a highlight row's own
        # rule closes it too, so a top rule that the row's bottom repeats is a highlight's
        dark = tb_out["header_rule"] or [pal.get("primary"), 1.0]
        same_rule = lambda a, b: a[0] is not None and b[0] is not None and a[0] == b[0] and abs(a[1] - b[1]) < 0.02
        for tb in std:
            body = tb["rows"][1:]
            prev_sub = None
            for i, r in enumerate(body):
                c = r["cells"][-1]
                lab = r["cells"][0]
                runs_ = [ru for cc in r["cells"] for p in cc["paras"] for ru in p["runs"] if ru["t"].strip()]
                bold = bool(runs_) and all(ru["b"] for ru in runs_)
                if i == len(body) - 1:
                    last.append(c["B"][:2] if c["B"][0] else ("none", 0))
                fills = {cc["fill"] for cc in r["cells"]}
                colr = runs_[0]["color"] if runs_ else None
                look = (bold, colr, c["fill"])
                is_hil = bold and ((c["fill"] and len(fills) == 1) or (colr and colr != body_col))
                # the last row closes on the last rule instead: there a filled bold row is the highlight
                sub_top = same_rule(c["T"], dark) and (not same_rule(c["T"], c["B"]) if i < len(body) - 1
                                                       else not (is_hil and c["fill"] and len(fills) == 1))
                cont = prev_sub and not c["T"][0] and look == prev_sub and not _cell_text(lab).startswith("%")
                if sub_top or cont:
                    sub_b.append(bold)
                    sub_f.append(c["fill"] or "none")
                    prev_sub = look
                    continue
                prev_sub = None
                if is_hil:
                    hil.append((c["fill"], (runs_[0]["color"] if runs_ else None), c["T"][:2] if c["T"][0] else ("none", 0),
                                c["B"][:2] if c["B"][0] else ("none", 0), i == len(body) - 1))
                    continue
                if i < len(body) - 1:
                    rowr.append(c["B"][:2] if c["B"][0] else ("none", 0))
                band.append((i % 2, c["fill"]))
                # ratio rows (% Growth, % Margin) are named by their label; their indent may be 0
                if lab["paras"] and (lab["paras"][0]["marL"] > 0 or _cell_text(lab).startswith("%")):
                    ratio.append((lab["paras"][0]["marL"], bool(runs_) and runs_[0]["i"]))
                ps = [ru["sz"] for ru in runs_ if ru["sz"]]
                if ps:
                    body_pts.append(max(ps))
                    if all(len(cc["paras"]) <= 1 for cc in r["cells"]):
                        pitch.append((r["h"] / (max(ps) * _PT), max(ps), tb))
        lr = _mode(last)
        tb_out["last_rule"] = None if not lr or lr[0] == "none" else [lr[0], lr[1]]
        rr_ = _mode(rowr)
        if rr_:
            tb_out["row_rule"] = None if rr_[0] == "none" else [rr_[0], rr_[1]]
        if sub_b:
            tb_out["subtotal_bold"] = _mode(sub_b)
            sf = _mode(sub_f)
            if sf != "none":
                tb_out["subtotal_fill"] = sf
        if hil:
            f, col, top_, bot_, _ = _mode(hil, key=lambda h: h[:3])
            tb_out["key_fill"], tb_out["key_color"] = f, col
            if f and col and _lum(_rgb(f)) < 150 and _lum(_rgb(col)) > 180:
                del tb_out["key_color"]   # light ink on a dark key fill: as key_color it would vanish on unfilled subtotals
            if f:
                pal["tint"] = f
            tb_out["highlight_rule"] = None if top_[0] == "none" else [top_[0], top_[1]]
        odd = [f for k, f in band if k == 1]
        even = [f for k, f in band if k == 0]
        if odd and _mode([f or "none" for f in odd]) != "none" and _mode([f or "none" for f in even]) == "none":
            tb_out["band_fill"] = _mode([f for f in odd if f])
        if ratio:
            tb_out["indent"] = round(_mode([m for m, _ in ratio]) / cx, 4)
            tb_out["ratio_italic"] = _mode([it for _, it in ratio])
        nums = _numbers(std)
        if nums:
            prof["numbers"] = nums
    if tb_out:
        prof["table"] = tb_out
    # body type and row pitch: the largest table body size (tables shrink only), the tightest one-line row
    lab_pts = [ru["sz"] for tb in tabs if tb["role"] == "labelled" for r in tb["rows"] for c in r["cells"]
               for p in c["paras"] for ru in p["runs"] if ru["sz"]]
    bpt = max(body_pts or lab_pts or [0]) or None
    body = {"air": 0}
    if bpt:
        body["size"] = em(bpt)
        conf["body.size"] = round(sum(1 for v in body_pts if v == bpt) / max(len(body_pts), 1), 2)
        # Body rows may be stretched into spare height (justify), so their pitch alone confounds the two. The header
        # row never is: its lines, twice the cell margin and 0.04 in, where the margin is half of (row_pitch - 1.2) of
        # the house size, floored at 0.003 in. A floored margin means a pitch at or under the 0.01 in pad floor,
        # which draws exactly as 1.2.
        heads = []
        for tb in std:
            hc = tb["rows"][0]["cells"]
            hs = [ru["sz"] for c in hc for p in c["paras"] for ru in p["runs"] if ru["sz"] and ru["t"].strip()]
            if hs:
                lines_ = max(len(c["paras"]) for c in hc)
                heads.append((tb["rows"][0]["h"] - lines_ * max(hs) * 1.2 * _PT - 0.04 * _EMU_IN) / (bpt * _PT))
        hm = _mode(heads, key=lambda v: round(v, 2))
        if hm is not None and 1.2 + hm > 2.5:   # a tall header (a styled real-deck table), not a pitch: use the rows
            hm = None
        if hm is not None:
            body["row_pitch"] = round(1.2 + hm, 3) if hm * bpt * _PT > 0.0065 * _EMU_IN else 1.2
        elif pitch:
            body["row_pitch"] = round(min(p for p, s_, _ in pitch if s_ == bpt), 3) if any(
                s_ == bpt for _, s_, _ in pitch) else None
        if body.get("row_pitch") and body["row_pitch"] > 2.5:   # no banking table is that loose: unknown
            body.pop("row_pitch")
        if body.get("row_pitch"):
            rpv = body["row_pitch"]
            ex = [p - (1.2 + max(rpv - 1.2, 0.01 * _EMU_IN / (s_ * _PT))) for p, s_, _ in pitch]
            if ex and max(ex) > 0.02:
                body["justify"] = round(max(ex), 3)
        else:
            body.pop("row_pitch", None)
    prof["body"] = body
    pal_text = _mode([ru["color"] for tb in std for r in tb["rows"][1:] for c in r["cells"] for p in c["paras"]
                      for ru in p["runs"] if ru["t"].strip() and not ru["b"]])
    if pal_text:
        pal["text"] = pal_text

    # football fields: bar families in band order, the reference family, reference lines, bar height, tick colour
    FF = [(r, f) for r in roles for f in [_football(r, cx, cy)] if f]
    if FF:
        tick = _mode([f["tick"] for _, f in FF])
        if tick:
            pal["grey_dark"] = tick
        text_c = pal.get("text") or _mode([_band_label_colour(f, b) for _, f in FF for b in f["bands"]])
        seq, ref, mark, rmark = {}, [], {}, []
        for _, f in FF:
            k = 0
            for b in f["bands"]:
                lc = _band_label_colour(f, b)
                alt = [a["line"][0] for a in f["alts"] if b["y"] <= a["y"] + a["h"] / 2 <= b["y"] + b["h"]]
                if lc and tick and lc == tick and lc != text_c:
                    ref.append(b["fill"])
                    rmark += alt
                else:
                    seq.setdefault(k, []).append(b["fill"])
                    mark.setdefault(k, []).extend(alt)
                    k += 1
        for k, c in enumerate(_legend_fills(roles)):   # column-chart series take the families in order
            seq.setdefault(k, []).append(c)
        if seq:
            prof["families"] = [[_mode(seq[k]), _mode(mark.get(k, [])) or _darken(_mode(seq[k]))] for k in sorted(seq)]
        if ref:
            prof["reference_family"] = [_mode(ref), _mode(rmark) or _darken(_mode(ref))]
        rl = [e for _, f in FF for e in f["refs"]]
        if rl:
            base = min(e["pt"] for e in rl)
            norm = [e for e in rl if abs(e["pt"] - base) < 0.01]
            emph = [e for e in rl if abs(e["pt"] - 1.5 * base) < 0.01]
            prof["reference_line"] = {"color": _mode([e["color"] for e in norm]),
                                      "emphasis_color": _mode([e["color"] for e in emph]) or _mode([e["color"] for e in norm]),
                                      "pt": base if norm else round(base / 1.5, 3), "dash": _mode([e["dash"] or "solid" for e in rl])}
            if not norm:
                prof["reference_line"]["color"] = prof["reference_line"]["emphasis_color"]
        ratios = [round(f["bar_h"] / f["pitch"], 2) for _, f in FF if f["pitch"] and f["bar_h"]]
        fixed = all(abs(f["bar_h"] - 0.3 * _EMU_IN) < 2 for _, f in FF if f["bar_h"])  # a fixed bar, not a share of the row
        if ratios and not fixed:
            prof["bar_height"] = max(ratios)
        # content bottom: the football field runs down to it when the notes leave room (axis + tick row + gaps)
        cb = []
        for r, f in FF:
            if not f["axis"]:
                continue
            floor_ = f["axis"]["y1"] + 8 * 1.2 * _PT + 0.08 * _EMU_IN + (0 if body.get("justify") else 0.12 * _EMU_IN) \
                + 0.1 * _EMU_IN
            if floor_ < min([e["y"] for e in r["notes"]] or [cy]) - 0.002 * cy:
                cb.append(floor_)
        if cb:
            prof["content_bottom"] = fy(_mode(cb, key=lambda v: round(v / cy, 3)))

    # panel titles over tables: size, weight, colour, alignment, a rule under them, a units line
    PT_ = [pt_ for r in roles for pt_ in _panel_titles(r, cx, cy)]
    if PT_:
        ru = lambda e: _run0(e)
        pt = {"size": em(_mode([ru(t)["sz"] for t, *_ in PT_])), "bold": _mode([ru(t)["b"] for t, *_ in PT_]),
              "color": _mode([ru(t)["color"] for t, *_ in PT_]),
              "align": "center" if _mode([t["paras"][0]["algn"] for t, *_ in PT_]) == "ctr" else "left"}
        rules_ = [rl for *_, rl, _ in PT_ if rl]
        if len(rules_) * 2 >= len(PT_):
            v = _mode([(e["color"], e["pt"]) for e in rules_])
            pt["rule"] = [v[0], v[1]]
        un = [u for _, u, *_ in PT_ if u]
        if un:
            pt["sub"] = {"size": em(_mode([ru(u)["sz"] for u in un])), "bold": _mode([ru(u)["b"] for u in un]),
                         "color": _mode([ru(u)["color"] for u in un])}
        prof["panel_title"] = pt

    # margin: the left edge most furniture and content share (bands, footer text, table panels)
    xs = [e["x"] for _, f in FF for e in f["bands"]] + [e["x"] for r in roles for e in r["footer_text"][:1]]
    xs += [min(e["x"] for e in r["content"] if e["kind"] == "tbl") for r in roles if any(e["kind"] == "tbl" for e in r["content"])]
    xs += [t_["x"] for t_, *_ in PT_]
    if not xs and 0.01 <= (prof.get("title") or {}).get("x", 0) <= 0.12:   # no exhibits: the title's left edge
        xs = [prof["title"]["x"] * cx]
    if xs:
        prof["margin"] = fx(_mode(xs, key=lambda v: round(v / cx, 3)))
        # a side margin over 12% of the width is an indented exhibit, not the page margin: the title's left edge
        if prof["margin"] > 0.12:
            tx = (prof.get("title") or {}).get("x")
            if tx is not None and 0.01 <= tx <= 0.12:
                prof["margin"] = tx
            else:
                del prof["margin"]
    # table width cap: no table spans the content width, and the widest width recurs (natural widths vary); capped
    # tables centred on the page mean centred tables
    if std and "margin" in prof:
        cw_ = (1 - 2 * prof["margin"]) * cx
        ws = [tb["w"] / cw_ for tb in std]
        top_w = max(ws)
        capped = [tb for tb, w_ in zip(std, ws) if abs(w_ - top_w) <= 0.002]
        if top_w < 0.98 and len(capped) >= 2:
            prof.setdefault("table", {})["max_width"] = round(top_w, 3)
            if _mode([abs(tb["x"] + tb["w"] / 2 - cx / 2) <= 0.003 * cx for tb in capped]):
                prof["table"]["align"] = "center"
    # content top: where the body starts when that is below the heading's own end (+0.1 in)
    ct = []
    for tables_only in (True, False):   # pages with tables first; a deck without tables uses its other pages
        for r in roles if not ct else []:
            if tables_only and not any(e["kind"] == "tbl" for e in r["content"]) or not (r["subtitle"] or r["title"]):
                continue
            hd = r["subtitle"] or r["title"]
            top_ = min((e["y"] if e["kind"] != "ln" else e["y1"] for e in r["content"] if e["kind"] in ("tbl", "sp", "ln")
                       and not e["furn"] and e["y" if e["kind"] != "ln" else "y1"] > hd["y"]
                       and e["y" if e["kind"] != "ln" else "y1"] < 0.6 * cy
                       and not (e["kind"] == "ln" and any(abs(e["y1"] - q["y"] * cy) < 2 for q in rules))), default=None)
            if top_ is not None and top_ > hd["y"] + hd["h"] + 0.1 * _EMU_IN + 0.002 * cy:
                ct.append(top_)
    if ct:
        prof["content_top"] = fy(_mode(ct, key=lambda v: round(v / cy, 3)))
    # logo block and tag drawn outside the heading band: rect text boxes at the same place on half the slides
    if "logo" not in prof:
        spots = {}
        for r in roles:
            for e in r["content"] + r["header"]:
                if e["kind"] == "sp" and e["prst"] == "rect" and e["anchor"] == "ctr" and not e["fill"] and e["w"] < 0.3 * cx:
                    spots.setdefault((round(e["x"] / cx, 3), round(e["y"] / cy, 3), round(e["w"] / cx, 3)), []).append(e)
        best = max(spots.values(), key=len, default=[])
        if len(best) * 2 >= n:
            lg = best[0]
            prof["logo"] = {"x": fx(lg["x"]), "y": fy(lg["y"]), "w": fx(lg["w"]), "h": fy(lg["h"]),
                            "text": "firm" if _text(lg).strip() else None}
            if _run0(lg) and _run0(lg)["color"]:
                prof["logo"]["color"] = _run0(lg)["color"]
    # a picture at one spot on half the slides, in the heading band or the footer zone: the firm's mark. Only its
    # place is kept (never the picture); the block carries the deck's fictional firm name
    if "logo" not in prof:
        spots = {}
        for i, r in enumerate(roles):
            for e in r["content"]:
                if e["kind"] == "pic" and e["w"] < 0.3 * cx and e["h"] < 0.2 * cy and (
                        e["y"] + e["h"] <= 0.2 * cy or e["y"] >= 0.8 * cy):
                    spots.setdefault((round(e["x"] / cx, 3), round(e["y"] / cy, 3)), {})[i] = e
        best = max(spots.values(), key=len, default={})
        if len(best) * 2 >= n:
            lg = next(iter(best.values()))
            prof["logo"] = {"x": fx(lg["x"]), "y": fy(lg["y"]), "w": fx(lg["w"]), "h": fy(lg["h"]), "text": "firm"}
    # tint: a key-row fill; else a full-width light strip fill; else the fill of text-less boxes that carry body
    # text (cards), when no box with white text shares it
    if "tint" not in pal:
        strips = [e["fill"] for r in roles for e in r["content"] if e["kind"] == "sp" and e["fill"] and e["w"] >= 0.6 * cx
                  and not _text(e).strip() and e["h"] < 0.08 * cy and _lum(_rgb(e["fill"])) >= 180]
        if strips:
            pal["tint"] = _mode(strips)
    if "tint" not in pal:
        inside = lambda q, e: e["x"] <= q["x"] and q["x"] + q["w"] <= e["x"] + e["w"] and e["y"] <= q["y"] \
            and q["y"] + q["h"] <= e["y"] + e["h"]
        cards = {}
        for r in roles:
            sps = [e for e in r["content"] if e["kind"] == "sp"]
            for e in sps:
                if e["fill"] and not _text(e).strip() and e["prst"] == "rect" and e["w"] < 0.6 * cx:
                    ink = [_run0(q)["color"] for q in sps if q is not e and _run0(q) and inside(q, e)]
                    if ink:
                        cards.setdefault(e["fill"], set()).update(ink)
        light = [f for f, ink in cards.items() if "FFFFFF" not in ink and f != "FFFFFF"]
        if len(light) == 1:
            pal["tint"] = light[0]
    prof["palette"] = pal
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
