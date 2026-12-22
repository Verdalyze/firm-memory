"""Compose: several distinct, valid layouts for one slide's content in one house style (generate, filter, score,
pick diverse). Research notes: docs/research/2026-12-23-swarm-b-variability.md.

1. `candidates(slide)` rewrites the slide's content into spec v2 arrangements. Content is never added or dropped;
   only where blocks sit changes: panel rows, a side column spanning every row, a band under a chart, a strip shown
   under the axis or as a table, reference rows drawn as bars or tabulated, and column widths snapped to a 12-column
   grid taken from the house margins.
2. `measure` renders each candidate with the house style and reads the geometry back from the slide XML. Hard
   constraints filter first: it must render (fit), body type must stay at or above `min_pt`, and table frames may
   not overlap any other block.
3. `score` is a transparent sum of penalties (all in 0..1, weights in `WEIGHTS`): distance of the content-area
   fill from the bank's measured fill, the tallest empty band, ragged bottoms of side-by-side blocks, block edges
   off the column grid, left/right imbalance, and splits far from the bank's own split ratios.
4. `compose` picks up to k candidates by max-min diversity over a layout descriptor (family, rows, lead block
   box): the best first, then the one furthest from everything picked, among candidates within `slack` of the
   best score. A candidate closer than `min_dist` to a picked one is a near-duplicate and is never returned.
"""
import copy
import re
import tempfile
import zipfile
from pathlib import Path

from . import render_pptx as rp

# Within-deck measurements, coded by eye page by page (docs/research/2026-12-23-swarm-b-variability.md):
# median empty share of the content area, and the split ratios the bank's own pages use (left-block width share).
BANKS = {
    "morgan-stanley": {"empty": 0.05, "splits": [0.23, 0.26, 0.5]},
    "goldman-sachs": {"empty": 0.10, "splits": [0.3, 0.5, 0.6, 0.68]},
    "citi": {"empty": 0.15, "splits": [0.33, 0.37, 0.45, 0.5]},
    "jp-morgan": {"empty": 0.15, "splits": [0.5, 0.55]},
    None: {"empty": 0.10, "splits": [1 / 3, 0.5, 2 / 3]},
}
WEIGHTS = {"hole": 1.0, "fill": 1.0, "band": 1.5, "ragged": 1.0, "grid": 0.5, "balance": 0.5, "split": 0.5}
_FURNITURE = re.compile(r"^(Title|Subtitle|Notes|Footer|Page number|Logo|Header rule|Tag)")


def _rows(p):
    return len(p.get("rows", []))


def _cols(p):
    return len(p.get("columns", [])) or (len(p["rows"][0]["cells"]) if p.get("rows") else 1)


def _strip_table(strip, transpose):
    """The football-field strip as a table panel: one column per axis value, or transposed (one row per value)."""
    head, vals = strip.get("header", ""), strip["values"]
    if not transpose:
        return {"title": "Implied metrics", "kind": "table", "columns": [head] + vals,
                "rows": [{"cells": [r["label"]] + r["cells"], **({"style": r["style"]} if r.get("style") else {})}
                         for r in strip["rows"]]}
    return {"title": "Implied metrics", "kind": "table", "columns": [head] + [r["label"] for r in strip["rows"]],
            "rows": [{"cells": [v] + [r["cells"][i] for r in strip["rows"]]} for i, v in enumerate(vals)]}


def _ref_table(groups):
    rows = [{"cells": [r["label"], r["low"], r["high"]]} for g in groups for r in g["rows"]]
    return {"title": "For reference", "kind": "table", "columns": ["Reference", "Low", "High"], "rows": rows}


def _cuts(seq, most=3):
    """Every way to split `seq` into consecutive rows of at most `most` items (reading order kept); a row of
    sensitivity grids may hold 4."""
    if not seq:
        yield []
        return
    for i in range(1, min(4, len(seq)) + 1):
        if i > most and not all(p["kind"] == "grid" for p in seq[:i]):
            break
        for rest in _cuts(seq[i:], most):
            yield [seq[:i]] + rest


def candidates(slide, splits=(1 / 3, 0.5, 2 / 3)):
    """(family, slide) pairs: spec v2 arrangements of the same content."""
    out = []
    sl = copy.deepcopy(slide)
    if sl["layout"] == "football_field":
        strip = sl.pop("strip", None)
        refs = [g for g in sl["groups"] if g.get("reference")]
        keep = [g for g in sl["groups"] if not g.get("reference")]
        sides = [None]
        if strip:
            sides = ["strip", "strip-right", "strip-below"]
        for ref_mode in ([False, True] if refs and keep else [False]):
            for mode in sides:
                base = copy.deepcopy(sl)
                extra = []
                if ref_mode:
                    base["groups"] = copy.deepcopy(keep)
                    extra.append(_ref_table(refs))
                fam = "chart" + ("+reftable" if ref_mode else "")
                if mode == "strip":
                    base["strip"], fam = copy.deepcopy(strip), fam + "+strip"
                elif mode == "strip-below":
                    for h in (0.6, 0.7):
                        b = copy.deepcopy(base)
                        b["below"] = {"height": h, "panels": [_strip_table(strip, False)]}
                        if extra:
                            b["side"] = {"at": "right", "width": 0.3, "panels": copy.deepcopy(extra)}
                        out.append((fam + "+table-below", b))
                    continue
                elif mode == "strip-right":
                    extra.append(_strip_table(strip, True))
                    fam += "+table-right"
                if extra:
                    for w in sorted({s for s in splits if 0.2 <= 1 - s <= 0.45} | {0.3}):
                        b = copy.deepcopy(base)
                        side_w = w if w <= 0.45 else 1 - w
                        b["side"] = {"at": "right", "width": round(side_w, 3),
                                     "panels": [dict(p, row=i + 1) for i, p in enumerate(copy.deepcopy(extra))]}
                        out.append((fam + "+side", b))
                    if len(extra) == 1 and mode != "strip-right":
                        for h in (0.6, 0.7):
                            b = copy.deepcopy(base)
                            b["below"] = {"height": h, "panels": copy.deepcopy(extra)}
                            out.append((fam + "+below", b))
                else:
                    out.append((fam, base))
        return out

    panels = sl["panels"]
    notes = [p for p in panels if p["kind"] == "bullets"]
    data = [p for p in panels if p["kind"] != "bullets"]
    side_opts = [None]
    for p in notes[:1]:
        side_opts += [("left", p), ("right", p)]
    narrow = [p for p in data[1:] if p["kind"] in ("table", "labelled") and _cols(p) <= 3]
    side_opts += [("right", p) for p in narrow]  # a narrow secondary table as a full-height column (Citi's bridge)
    for side in side_opts:
        body = [p for p in panels if side is None or p is not side[1]]
        if side is None and notes:
            body = notes[:1] + data if notes else data  # commentary in the first row, beside the lead
        for cut in _cuts(body):
            if len(cut) > 4:
                continue
            for wmode in ("content", "grid"):
                if wmode == "grid" and not any(len(r) == 2 for r in cut):
                    continue
                for widths in _row_widths(cut, splits, wmode):
                    b = copy.deepcopy(sl)
                    b["panels"] = []
                    for ri, (r, ws) in enumerate(zip(cut, widths), 1):
                        for p, w in zip(r, ws):
                            q = dict(copy.deepcopy(p), row=ri)
                            q.pop("width", None)
                            if w:
                                q["width"] = round(w, 3)
                            b["panels"].append(q)
                    fam = "rows" + "".join(str(len(r)) for r in cut)
                    if side:
                        for sw in sorted({min(s, 1 - s) for s in splits if 0.2 <= min(s, 1 - s) <= 0.4}):
                            c = copy.deepcopy(b)
                            c["side"] = {"at": side[0], "width": round(sw, 3), "panels": [dict(copy.deepcopy(side[1]), row=1)]}
                            kind = "notes" if side[1]["kind"] == "bullets" else "table"
                            out.append((f"{fam}+{kind}-{side[0]}", c))
                    else:
                        out.append((fam, b))
    return out


def _row_widths(cut, splits, mode):
    if mode == "content":
        yield [[None] * len(r) for r in cut]
        return
    opts = []
    for r in cut:
        if len(r) == 2:
            opts.append([[s, 1 - s] for s in splits])
        else:
            opts.append([[None] * len(r)])
    def walk(i):
        if i == len(opts):
            yield []
            return
        for o in opts[i]:
            for rest in walk(i + 1):
                yield [o] + rest
    yield from walk(0)


# --- measuring a rendered candidate ---------------------------------------------------------------------------

_EL = re.compile(r'<p:(sp|graphicFrame|cxnSp)>.*?name="([^"]*)".*?<a:off x="(-?\d+)" y="(-?\d+)"/>'
                 r'<a:ext cx="(\d+)" cy="(\d+)"/>(.*?)</p:\1>', re.S)


def elements(xml):
    """[(tag, name, x, y, w, h, [font sizes pt])] for every shape, table frame and line of a slide."""
    return [(m.group(1), m.group(2), *map(int, m.group(3, 4, 5, 6)),
             [int(v) / 100 for v in re.findall(r' sz="(\d+)"', m.group(7))]) for m in _EL.finditer(xml)]


def measure(slide, style=None, size=(1056, 816), deck=None):
    """Geometry of `slide` rendered in `style`, or {"error": ...} if it does not render."""
    spec = {"spec": 2, "deck": deck or {"firm": "Kestrel Lane Advisory"}, "slides": [slide]}
    tries = [{}, {"horizontal_bands": True}] if slide.get("layout") == "football_field" else [{}]
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "c.pptx"
        for opts in tries:  # short groups whose rotated label cannot fit get horizontal bands (swarm C)
            try:
                rp.render(spec, out, size, style=style, **opts)
                break
            except ValueError as e:
                err = str(e)
        else:
            return {"error": err}
        with zipfile.ZipFile(out) as z:
            xml = z.read("ppt/slides/slide1.xml").decode()
            pres = z.read("ppt/presentation.xml").decode()
    W, H = rp.W, int(re.search(r'sldSz cx="\d+" cy="(\d+)"', pres).group(1))
    els = elements(xml)
    body = [e for e in els if not _FURNITURE.match(e[1]) and e[1]]
    floor = [e[3] for e in els if e[1].startswith(("Notes", "Footer rule", "Page number"))]
    return {"W": W, "H": H, "body": body, "xml": xml, "floor": min(floor) if floor else H, "opts": opts}


def score(m, bank=None, min_pt=7.0, slide=None, max_hole=0.10, max_stretch=2.2, max_band=0.15, max_ragged=0.15):
    """(total, terms) for a measured candidate, or (None, reason) if a hard constraint fails. Hard constraints:
    fit, type at or above min_pt, no table frame overlapping another block, no row of blocks leaving more than
    max_hole of the content width empty (orphan whitespace), and no table drawn wider than max_stretch times
    its natural width (a stretched table reads as empty columns), no empty horizontal band taller than max_band
    of the content area, and side-by-side blocks ending within max_ragged of each other."""
    if "error" in m:
        return None, "does not fit: " + m["error"][:80]
    W, H, body = m["W"], m["H"], m["body"]
    if slide is not None:
        panels = slide.get("panels", []) + [p for k in ("side", "below") for p in (slide.get(k) or {}).get("panels", [])]
        for p in panels:
            if p["kind"] != "table":
                continue
            f = next((e for e in body if e[0] == "graphicFrame" and e[1] == f"Table: {p.get('title', '')}"), None)
            if f and f[6]:
                nat = sum(rp._natural(p["columns"], p["rows"], min(f[6])))
                if f[4] > max_stretch * nat:
                    return None, f"stretched table {p.get('title')!r}: {f[4] / nat:.1f}x its natural width"
    sizes = [s for e in body for s in e[6]]
    if sizes and min(sizes) < min_pt:
        return None, f"type {min(sizes):g} pt below {min_pt:g}"
    frames = [e for e in body if e[0] == "graphicFrame"]
    boxes = [e for e in body if e[0] != "cxnSp"]
    for f in frames:
        for e in boxes:
            if e is f or e[1].startswith(("Panel title", "Grid", "Spanner")):
                continue
            ox = min(f[2] + f[4], e[2] + e[4]) - max(f[2], e[2])
            oy = min(f[3] + f[5], e[3] + e[5]) - max(f[3], e[3])
            if ox > 0.01 * W and oy > 0.01 * H:
                return None, f"{f[1]!r} overlaps {e[1]!r}"
    x0 = min(e[2] for e in body)
    x1 = max(e[2] + e[4] for e in body)
    y0 = min(e[3] for e in body)
    y1 = max(max(e[3] + e[5] for e in boxes), m["floor"] - 0.02 * H)  # empty space above the notes counts
    # occupancy on a 48 x 32 grid of the content box; lines count as their own thin strip
    nx, ny = 48, 32
    cw, ch = (x1 - x0) / nx, (y1 - y0) / ny
    occ = [[False] * nx for _ in range(ny)]
    for e in body:
        if e[1].startswith(("Gridline", "Band", "Group rule")):
            continue
        a, b = int((e[2] - x0) / cw), int((e[2] + e[4] - x0) / cw - 1e-9)
        c, d = int((e[3] - y0) / ch), int((e[3] + e[5] - y0) / ch - 1e-9)
        for j in range(max(c, 0), min(d, ny - 1) + 1):
            for i in range(max(a, 0), min(b, nx - 1) + 1):
                occ[j][i] = True
    filled = sum(map(sum, occ)) / (nx * ny)
    band = run = 0
    for row in occ:
        run = 0 if any(row) else run + 1
        band = max(band, run)
    left = sum(sum(r[: nx // 2]) for r in occ)
    right = sum(sum(r[nx // 2:]) for r in occ)
    target = 1 - BANKS.get(bank, BANKS[None])["empty"]
    # ragged: blocks whose tops line up (same row) should end together
    blocks = frames + _chart_block(body, x0, y0) + _bullet_blocks(body)
    rag = 0.0
    for i, a in enumerate(blocks):
        for b in blocks[i + 1:]:
            if "Bullets" in (a[1], b[1]):
                continue  # a commentary column may end early; text columns are ragged by nature
            if _beside(a, b) and abs((a[3] + a[5]) - (b[3] + b[5])) > 0.02 * H:
                rag = max(rag, abs((a[3] + a[5]) - (b[3] + b[5])) / (y1 - y0))
    # orphan whitespace: in each row of blocks (blocks beside each other), the widest unused run of the width
    hole = 0.0
    for a in blocks:
        mates = sorted((b for b in blocks if b is a or _beside(a, b)), key=lambda e: e[2])
        edge = x0
        for b in mates:
            hole = max(hole, (b[2] - edge) / (x1 - x0) - 0.04)  # a gutter of up to 4% is normal
            edge = max(edge, b[2] + b[4])
        hole = max(hole, (x1 - edge) / (x1 - x0))
    if hole > max_hole:
        return None, f"orphan whitespace: {hole:.0%} of a row empty"
    if band / ny > max_band:
        return None, f"orphan band: {band / ny:.0%} of the content height empty"
    if rag > max_ragged:
        return None, f"ragged bottoms: {rag:.0%} of the content height"
    # edges off a 12-column grid of the house content width
    gx0, gw = x0, x1 - x0
    unit = gw / 12
    edges = [e[2] for e in blocks] + [e[2] + e[4] for e in frames]
    off = [min(abs((x - gx0) / unit - round((x - gx0) / unit)), 0.5) * 2 for x in edges] or [0]
    splits = BANKS.get(bank, BANKS[None])["splits"]
    lefts = sorted({round((e[2] - x0) / gw, 2) for e in blocks if e[2] - x0 > 0.1 * gw})
    split_d = min((min(abs(l - s) for s in splits) for l in lefts), default=0.0) if lefts else 0.0
    terms = {"hole": max(hole, 0.0), "fill": abs(filled - target), "band": band / ny, "ragged": rag, "grid": sum(off) / len(off),
             "balance": abs(left - right) / max(left + right, 1), "split": min(split_d * 4, 1.0)}
    total = 1 - sum(WEIGHTS[k] * v for k, v in terms.items()) / sum(WEIGHTS.values())
    return total, {**terms, "filled": filled, "min_pt": min(sizes) if sizes else None}


def _beside(a, b):
    """Blocks share a row if they overlap vertically."""
    return min(a[3] + a[5], b[3] + b[5]) - max(a[3], b[3]) > 0


def _chart_block(body, x0, y0):
    """A football field as one block: from the label column to the axis end, from the top to the axis."""
    ax = next((e for e in body if e[1] == "Axis"), None)
    return [("sp", "Chart", x0, y0, ax[2] + ax[4] - x0, ax[3] - y0, [])] if ax else []


def _bullet_blocks(body):
    bs = [e for e in body if e[1].startswith("Bullet ") and not e[1].startswith("Bullet mark")]
    if not bs:
        return []
    x, y = min(e[2] for e in bs), min(e[3] for e in bs)
    return [("sp", "Bullets", x, y, max(e[2] + e[4] for e in bs) - x, max(e[3] + e[5] for e in bs) - y, [])]


def descriptor(fam, m):
    """Layout descriptor for diversity: family, and the lead block's box as fractions of the content box."""
    body = m["body"]
    x0, y0 = min(e[2] for e in body), min(e[3] for e in body)
    gw = max(e[2] + e[4] for e in body) - x0
    gh = max(e[3] + e[5] for e in body) - y0
    chart = _chart_block(body, x0, y0)
    blocks = [e for e in body if e[0] == "graphicFrame"] + chart + _bullet_blocks(body)
    lead = chart[0] if chart else max(blocks, key=lambda e: e[4] * e[5]) if blocks else ("", "", x0, y0, gw, gh, [])
    return {"family": fam, "lead": ((lead[2] - x0) / gw, (lead[3] - y0) / gh, lead[4] / gw, lead[5] / gh),
            "blocks": len(blocks)}


def distance(a, b):
    d = sum(abs(p - q) for p, q in zip(a["lead"], b["lead"])) / 2
    return d + (0.5 if a["family"] != b["family"] else 0) + 0.1 * min(abs(a["blocks"] - b["blocks"]), 2)


STRICT = {"max_hole": 0.10, "max_band": 0.15, "max_ragged": 0.15, "max_stretch": 2.2}
RELAXED = {"max_hole": 0.20, "max_band": 0.30, "max_ragged": 0.30, "max_stretch": 3.5}


def compose(slide, style=None, size=(1056, 816), k=4, bank=None, min_pt=7.0, slack=0.15, min_dist=0.12, limits=STRICT):
    """Up to k diverse, valid layouts for `slide`, best first: [{"slide", "family", "score", "terms", "desc",
    "opts" (render options it needs)}]
    plus, under key "rejected", the count of candidates each hard constraint removed."""
    bank = bank if bank is not None else (style if isinstance(style, str) else None)
    splits = BANKS.get(bank, BANKS[None])["splits"]
    pool, rejected = [], {}
    seen = set()
    for fam, cand in candidates(slide, tuple(splits)):
        key = repr(cand)
        if key in seen:
            continue
        seen.add(key)
        m = measure(cand, style, size)
        total, terms = score(m, bank, min_pt, cand, **limits)
        if total is None:
            reason = terms.split(" ")[0] if not terms.startswith("does") else "fit"
            rejected[reason] = rejected.get(reason, 0) + 1
            continue
        pool.append({"slide": cand, "family": fam, "score": round(total, 4), "terms": terms,
                     "desc": descriptor(fam, m), "opts": m["opts"]})
    pool.sort(key=lambda c: -c["score"])
    picked = pool[:1]
    while pool and len(picked) < k:
        best = pool[0]["score"]
        cands = [(min(distance(c["desc"], p["desc"]) for p in picked), c) for c in pool
                 if c not in picked and c["score"] >= best - slack]
        cands = [x for x in cands if x[0] >= min_dist]
        if not cands:
            break
        picked.append(max(cands, key=lambda x: (x[0], x[1]["score"]))[1])
    return {"picked": picked, "pool": len(pool), "rejected": rejected}
