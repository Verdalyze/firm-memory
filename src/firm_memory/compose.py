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

from . import collide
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
    for p in notes[:1] if not sl.get("side") else []:  # a slide's own side column is kept, never replaced
        side_opts += [("left", p), ("right", p)]
    narrow = [p for p in data[1:] if p["kind"] in ("table", "labelled") and _cols(p) <= 3 and not sl.get("side")]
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
        return dict(read(out), opts=opts)


def read(pptx):
    """Geometry of the first slide of a rendered deck (as `measure` returns it, without "opts")."""
    with zipfile.ZipFile(pptx) as z:
        xml = z.read("ppt/slides/slide1.xml").decode()
        pres = z.read("ppt/presentation.xml").decode()
    W, H = map(int, re.search(r'sldSz cx="(\d+)" cy="(\d+)"', pres).groups())
    els = elements(xml)
    body = [e for e in els if not _FURNITURE.match(e[1]) and e[1]]
    floor = [e[3] for e in els if e[1].startswith(("Notes", "Footer rule", "Page number"))]
    return {"W": W, "H": H, "body": body, "xml": xml, "floor": min(floor) if floor else H}


def rule_values(m, slide=None, bank=None, tables=False):
    """Every hard-rule measure of a measured candidate, none of them stopping at the first failure (wave 4 Y):
    "error" (fit), "hits" (collide.collisions; `tables` adds text inside a table frame), "stretch" [(frame width,
    natural width, title)] per table panel in panel order, "min_pt", "overlaps" [(frame, block)], "hole", "band",
    "ragged" (fractions as `score` reads them), "bands" [(position, top, height)] (`_bands`), plus the soft terms'
    inputs under "soft". Geometry is None when the
    slide does not render or has no body."""
    v = {"error": m.get("error"), "hits": [], "stretch": [], "min_pt": None, "overlaps": [], "hole": None, "band": None,
         "ragged": None, "soft": None, "bands": []}
    if v["error"] is not None:
        return v
    v["hits"] = collide.collisions(m["xml"], tables=True) if tables else collide.collisions(m["xml"])
    W, H, body = m["W"], m["H"], m["body"]
    if slide is not None:
        panels = slide.get("panels", []) + [p for k in ("side", "below") for p in (slide.get(k) or {}).get("panels", [])]
        for p in panels:
            if p["kind"] != "table":
                continue
            f = next((e for e in body if e[0] == "graphicFrame" and e[1] == f"Table: {p.get('title', '')}"), None)
            if f and f[6]:
                v["stretch"].append((f[4], sum(rp._natural(p["columns"], p["rows"], min(f[6]))), p.get("title")))
    sizes = [s for e in body for s in e[6]]
    v["min_pt"] = min(sizes) if sizes else None
    frames = [e for e in body if e[0] == "graphicFrame"]
    boxes = [e for e in body if e[0] != "cxnSp"]
    for f in frames:
        for e in boxes:
            if e is f or e[1].startswith(("Panel title", "Grid", "Spanner")):
                continue
            ox = min(f[2] + f[4], e[2] + e[4]) - max(f[2], e[2])
            oy = min(f[3] + f[5], e[3] + e[5]) - max(f[3], e[3])
            if ox > 0.01 * W and oy > 0.01 * H:
                v["overlaps"].append((f[1], e[1]))
    if not body or not boxes:
        return v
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
    band = run = 0
    for row in occ:
        run = 0 if any(row) else run + 1
        band = max(band, run)
    v["bands"] = _bands(occ)
    # ragged: blocks whose tops line up (same row) should end together
    blocks = frames + _chart_block(body, x0, y0) + _bullet_blocks(body)
    rag = 0.0
    for i, a in enumerate(blocks):
        for b in blocks[i + 1:]:
            if "Bullets" in (a[1], b[1]):
                continue  # a commentary column may end early; text columns are ragged by nature
            if _beside(a, b) and abs((a[3] + a[5]) - (b[3] + b[5])) > 0.02 * H:
                rag = max(rag, abs((a[3] + a[5]) - (b[3] + b[5])) / (y1 - y0))
    v.update(hole=_hole(blocks, x0, x1), band=band / ny, ragged=rag,
             soft={"occ": occ, "blocks": blocks, "frames": frames, "x0": x0, "x1": x1})
    return v


def _bands(occ, least=0.10):
    """Empty horizontal bands of an occupancy grid taller than `least` of it: [(position, top, height)] as fractions,
    position "tail" if the band reaches the bottom (space above the notes), "lead" if it starts at the top, else
    "mid" (a gap with a block below it; wave 5 AA)."""
    ny, out, start = len(occ), [], None
    for j, row in enumerate(occ + [[True]]):
        if not any(row) and start is None:
            start = j
        elif any(row) and start is not None:
            if (j - start) / ny > least:
                pos = "tail" if j == ny else "lead" if start == 0 else "mid"
                out.append((pos, start / ny, (j - start) / ny))
            start = None
    return out


def _hole(blocks, x0, x1):
    """Orphan whitespace: in each row of blocks (blocks beside each other), the widest unused run of the width."""
    hole = 0.0
    for a in blocks:
        mates = sorted((b for b in blocks if b is a or _beside(a, b)), key=lambda e: e[2])
        edge = x0
        for b in mates:
            hole = max(hole, (b[2] - edge) / (x1 - x0) - 0.04)  # a gutter of up to 4% is normal
            edge = max(edge, b[2] + b[4])
        hole = max(hole, (x1 - edge) / (x1 - x0))
    return hole


def score(m, bank=None, min_pt=7.0, slide=None, max_hole=0.10, max_stretch=2.2, max_band=0.15, max_ragged=0.15,
          min_type=None, tables=False, max_mid=None, max_tail=None):
    """(total, terms) for a measured candidate, or (None, reason) if a hard constraint fails. Hard constraints:
    fit, type at or above min_pt, no table frame overlapping another block, no row of blocks leaving more than
    max_hole of the content width empty (orphan whitespace), and no table drawn wider than max_stretch times
    its natural width (a stretched table reads as empty columns), no empty horizontal band taller than max_band
    of the content area, and side-by-side blocks ending within max_ragged of each other. `min_type` (a calibration's
    type floor) overrides min_pt; `tables` also counts text printed inside a table frame as a collision (wave 4 Y).
    `max_mid` (with `max_tail`) replaces max_band by a position-aware limit: a gap with a block below it may not
    exceed max_mid, space above the notes may not exceed max_tail (wave 5 AA, calibration GAP)."""
    v = rule_values(m, slide, bank, tables)
    if v["error"] is not None:
        return None, "does not fit: " + v["error"][:80]
    hits = v["hits"]
    if hits:  # text struck by a line, text on text, dark text on a foreign fill (collide.py)
        return None, f"collision: {hits[0][0]} {hits[0][1]!r} / {hits[0][2]!r}"
    for fw, nat, title in v["stretch"]:
        if fw > max_stretch * nat:
            return None, f"stretched table {title!r}: {fw / nat:.1f}x its natural width"
    min_pt = min_pt if min_type is None else min_type
    if v["min_pt"] is not None and v["min_pt"] < min_pt:
        return None, f"type {v['min_pt']:g} pt below {min_pt:g}"
    if v["overlaps"]:
        return None, f"{v['overlaps'][0][0]!r} overlaps {v['overlaps'][0][1]!r}"
    hole, band, rag = v["hole"], v["band"], v["ragged"]
    if hole > max_hole:
        return None, f"orphan whitespace: {hole:.0%} of a row empty"
    if max_mid is not None:
        for pos, _, h in v["bands"]:
            if h > (max_mid if pos == "mid" else max_tail if pos == "tail" else max_band):
                return None, f"orphan band ({pos}): {h:.0%} of the content height empty"
    elif band > max_band:
        return None, f"orphan band: {band:.0%} of the content height empty"
    if rag > max_ragged:
        return None, f"ragged bottoms: {rag:.0%} of the content height"
    occ, blocks, frames, x0, x1 = (v["soft"][k] for k in ("occ", "blocks", "frames", "x0", "x1"))
    nx, ny = len(occ[0]), len(occ)
    filled = sum(map(sum, occ)) / (nx * ny)
    left = sum(sum(r[: nx // 2]) for r in occ)
    right = sum(sum(r[nx // 2:]) for r in occ)
    target = 1 - BANKS.get(bank, BANKS[None])["empty"]
    # edges off a 12-column grid of the house content width
    gx0, gw = x0, x1 - x0
    unit = gw / 12
    edges = [e[2] for e in blocks] + [e[2] + e[4] for e in frames]
    off = [min(abs((x - gx0) / unit - round((x - gx0) / unit)), 0.5) * 2 for x in edges] or [0]
    splits = BANKS.get(bank, BANKS[None])["splits"]
    lefts = sorted({round((e[2] - x0) / gw, 2) for e in blocks if e[2] - x0 > 0.1 * gw})
    split_d = min((min(abs(l - s) for s in splits) for l in lefts), default=0.0) if lefts else 0.0
    terms = {"hole": max(hole, 0.0), "fill": abs(filled - target), "band": band, "ragged": rag, "grid": sum(off) / len(off),
             "balance": abs(left - right) / max(left + right, 1), "split": min(split_d * 4, 1.0)}
    total = 1 - sum(WEIGHTS[k] * t for k, t in terms.items()) / sum(WEIGHTS.values())
    return total, {**terms, "filled": filled, "min_pt": v["min_pt"]}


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


# --- how different two layouts look (wave 3 K: docs/research/2026-12-23-wave3-k-distinct.md) ---------------------

_GRP = re.compile(r'<p:grpSp><p:nvGrpSpPr><p:cNvPr id="\d+" name="([^"]*)"/>.*?<a:off x="(-?\d+)" y="(-?\d+)"/>'
                  r'<a:ext cx="(\d+)" cy="(\d+)"/>', re.S)
_CLASS = {"Table": "table", "Grid": "table", "Labelled": "table"}


def _union(boxes):
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    return (x0, y0, max(b[0] + b[2] for b in boxes) - x0, max(b[1] + b[3] for b in boxes) - y0)


def signature(m):
    """What a reader sees of a rendered layout: its blocks [(class, id, box)] with class table, chart or text, id
    the panel title (or the class for untitled blocks), box as fractions of the content box; plus reading order,
    lead block, arrangement family and the share of block area that is chart, table and text."""
    body, blocks = m["body"], []
    titles = {e[1].split(": ", 1)[1]: e[2:6] for e in body if e[1].startswith("Panel title: ")}
    for e in body:
        head, _, t = e[1].partition(": ")
        if head in _CLASS and e[0] in ("graphicFrame", "sp"):
            blocks.append(["table", t or head.lower(), e[2:6]])
    for name, *xywh in _GRP.findall(m["xml"]):
        blocks.append(["chart", name.partition(": ")[2] or name, tuple(map(int, xywh))])
    bul = _bullet_blocks(body)
    if bul:
        blocks.append(["text", "commentary", bul[0][2:6]])
    if any(e[1] == "Axis" for e in body):  # football field: the chart, then its strip as a table if it has one
        x0, y0 = min(e[2] for e in body), min(e[3] for e in body)
        blocks.append(["chart", "field", _chart_block(body, x0, y0)[0][2:6]])
        strip = [e[2:6] for e in body if e[1].startswith("Strip ")]
        if strip:
            blocks.append(["table", "strip", _union(strip)])
    for b in blocks:  # a panel's title belongs to its block
        if b[1] in titles:
            b[2] = _union([b[2], titles[b[1]]])
    if not blocks:
        return {"blocks": [], "order": [], "lead": None, "family": "", "share": {}}
    X0, Y0, GW, GH = _union([b[2] for b in blocks])
    blocks = [(c, i, ((b[0] - X0) / GW, (b[1] - Y0) / GH, b[2] / GW, b[3] / GH)) for c, i, b in blocks]
    # arrangement: a block as tall as 80% of the content beside others is a side column; the rest form bands
    side = [b for b in blocks if b[2][3] > 0.8 and b[2][2] < 0.6 and len(blocks) > 1]
    rest = sorted((b for b in blocks if b not in side), key=lambda b: (b[2][1], b[2][0]))
    bands = []
    for b in rest:
        if bands and any(min(b[2][1] + b[2][3], a[2][1] + a[2][3]) - max(b[2][1], a[2][1]) > 0.02 for a in bands[-1]):
            bands[-1].append(b)
        else:
            bands.append([b])
    bands = [sorted(r, key=lambda b: b[2][0]) for r in bands]
    left = [b for b in side if b[2][0] < 0.5]
    right = [b for b in side if b[2][0] >= 0.5]
    order = left + [b for r in bands for b in r] + right
    fam = lambda rows: ("L" if left else "") + "|".join(str(len(r)) for r in rows) + ("R" if right else "")
    area = lambda b: b[2][2] * b[2][3]
    tot = sum(map(area, blocks)) or 1
    share = {c: sum(area(b) for b in blocks if b[0] == c) / tot for c in ("table", "chart", "text")}
    big = max(map(area, blocks))
    lead = next(b for b in order if area(b) >= 0.6 * big)  # the first large block read, stable under width changes
    return {"blocks": blocks, "order": order, "lead": (lead[0], lead[1]), "family": fam(bands), "share": share,
            "exhibits": fam([r for r in bands if any(b[0] != "text" for b in r)])}


# Calibrated in docs/research/2026-12-23-wave3-k-distinct.md on the labelled same/different pairs.
DIFF_W = {"family": 0.30, "order": 0.10, "lead": 0.20, "emphasis": 0.25, "iou": 0.15}
DISTINCT = 0.25


def _iou(a, b):
    ix = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    iy = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    inter = max(ix, 0) * max(iy, 0)
    return inter / (a[2] * a[3] + b[2] * b[3] - inter or 1)


def difference(a, b):
    """(total in 0..1, terms) between two signatures: does a reader see two different layouts? Terms: arrangement
    family differs (1; 0.5 when only a commentary band differs); reading order (share of block pairs in a different
    order); the lead block differs (0/1; 0 within one skeleton and reading order); emphasis (L1/2 of the chart/table/text area shares, full at a 25% shift);
    1 - area-weighted box IoU of matched blocks. Blocks match by title when the two pages carry the same panels
    (a table redrawn as a chart keeps its title), else by class in reading order (different content)."""
    same = {o[1] for o in a["order"]} == {o[1] for o in b["order"]}
    key = (lambda o: o[1]) if same else (lambda o: o[0])
    def ids(sig):
        seen, out = {}, []
        for o in sig["order"]:
            k = key(o)
            seen[k] = seen.get(k, 0) + 1
            out.append((k, seen[k]))
        return out
    oa, ob = ids(a), ids(b)
    common = [k for k in oa if k in ob]
    pos = {k: i for i, k in enumerate(ob)}
    pairs = [(x, y) for i, x in enumerate(common) for y in common[i + 1:]]
    order = sum(pos[x] > pos[y] for x, y in pairs) / len(pairs) if pairs else float(oa != ob)
    box_a = dict(zip(oa, (o[2] for o in a["order"])))
    box_b = dict(zip(ob, (o[2] for o in b["order"])))
    wsum = sum(box_a[k][2] * box_a[k][3] for k in common) or 1
    iou = sum(_iou(box_a[k], box_b[k]) * box_a[k][2] * box_a[k][3] for k in common) / wsum if common else 0.0
    lead = (a["lead"] != b["lead"]) if same else (a["lead"][0] != b["lead"][0])
    emph = sum(abs(a["share"].get(c, 0) - b["share"].get(c, 0)) for c in ("table", "chart", "text")) / 2
    fam = 0.0 if a["family"] == b["family"] else 0.5 if a["exhibits"] == b["exhibits"] else 1.0
    if not fam and not order:
        lead = False  # same skeleton and order: a lead that changes with sizes is a size effect (IoU, emphasis)
    terms = {"family": fam, "order": order, "lead": float(lead), "emphasis": min(emph / 0.25, 1.0), "iou": 1 - iou}
    return sum(DIFF_W[k] * v for k, v in terms.items()), terms


STRICT = {"max_hole": 0.10, "max_band": 0.15, "max_ragged": 0.15, "max_stretch": 2.2}
RELAXED = {"max_hole": 0.20, "max_band": 0.30, "max_ragged": 0.30, "max_stretch": 3.5}
# Wave 4 Y (docs/research/protocols/Y-validator.md): thresholds from real bank pages by the registered procedure.
# Opt-in. Not recommended as a whole (band false rejects 15% on held-out filings; 3/12 newly admitted pages fine by eye);
# its `tables` switch (notes printed over a table) cost no sweep candidate and catches the known miss.
STRICT_Y1 = {"max_hole": 0.12, "max_band": 0.30, "max_ragged": 0.15, "max_stretch": 2.2, "min_type": 7.0, "tables": True}
# Wave 5 AA (docs/research/protocols/AA-gap-position.md): STRICT with the band rule made position-aware. Opt-in.
GAP = dict(STRICT, max_mid=0.10, max_tail=0.39)  # shape limits: pixel fit on real calibration pages (0.13, 0.42) - 0.03
CALIBRATIONS = {"strict": STRICT, "y1": STRICT_Y1, "gap": GAP}


def _advise(res, style, size):
    """Adds each pick's advisory convention findings (conventions.check on its spec and drawn XML) under "advice"."""
    from . import conventions
    for p in res["picked"]:
        p["advice"] = conventions.check(slide=p["slide"], xml=measure(p["slide"], style, size).get("xml"), style=style)
    return res


def compose(slide, style=None, size=(1056, 816), k=4, bank=None, min_pt=7.0, slack=0.15, min_dist=0.12, limits=STRICT,
            min_diff=None, conventions=False):
    """Up to k diverse, valid layouts for `slide`, best first: [{"slide", "family", "score", "terms", "desc",
    "opts" (render options it needs)}]. With `min_diff` (e.g. DISTINCT), a pick must also be at least that far,
    by `difference`, from every other pick: no near-duplicates a reader would call one layout.
    plus, under key "rejected", the count of candidates each hard constraint removed. `conventions` (opt-in, wave 5
    AA) adds each pick's advisory convention findings under "advice"; they never reject a candidate."""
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
                     "desc": descriptor(fam, m), "opts": m["opts"], **({"sig": signature(m)} if min_diff else {})})
    pool.sort(key=lambda c: -c["score"])
    picked = pool[:1]
    while pool and len(picked) < k:
        best = pool[0]["score"]
        cands = [(min(distance(c["desc"], p["desc"]) for p in picked), c) for c in pool
                 if c not in picked and c["score"] >= best - slack]
        cands = [x for x in cands if x[0] >= min_dist and (not min_diff or min(
            difference(x[1]["sig"], p["sig"])[0] for p in picked) >= min_diff)]
        if not cands:
            break
        picked.append(max(cands, key=lambda x: (x[0], x[1]["score"]))[1])
    res = {"picked": picked, "pool": len(pool), "rejected": rejected}
    return _advise(res, style, size) if conventions else res


# --- clearly different variants (opt-in; wave 3 K) ------------------------------------------------------------

_LESS = re.compile(r"^\s*(\(-\)|less\b|minus\b)", re.I)
_PLUS = re.compile(r"^\s*(\(\+\)|plus\b|add\b)", re.I)
_PERIOD = re.compile(r"(19|20)\d\d|\bFY|terminal|\bLTM\b|\bNTM\b", re.I)
_RESULT = re.compile(r"per share|implied (share )?(price|value)", re.I)


def _pairs(p):
    """(label, value) rows of a two-column panel (labelled, or a table with two columns), else None."""
    if p["kind"] == "labelled" or (p["kind"] == "table" and len(p.get("columns", [])) == 2):
        rows = [tuple(r.get("cells", [])) for r in p["rows"]]
        return rows if all(len(r) == 2 for r in rows) else None
    return None


def _rest(p, keep):
    """`p` with only the rows at indices `keep` (and no title: the redrawn part carries it), or None."""
    if not keep:
        return None
    return dict(copy.deepcopy(p), title="", rows=[copy.deepcopy(p["rows"][i]) for i in keep])


def as_bridge(p):
    """An EV-to-equity style build (start, then (+)/(-) items, then a total equal to their sum) redrawn as a bridge
    chart; the panel's other rows stay as a table. [bridge] or [bridge, rest], or None. Numbers are the panel's own:
    an item labelled "Less" shown unsigned is drawn as a decrease, in brackets."""
    from . import render_charts as rc
    rows = _pairs(p)
    if not rows:
        return None
    vals = [rc.value(v) for _, v in rows]
    for i, (lab, v) in enumerate(rows):
        if vals[i] is None or vals[i] <= 0 or _LESS.match(lab) or _PLUS.match(lab):
            continue
        steps, run, j = [{"label": lab, "value": v, "total": True}], vals[i], i + 1
        while j < len(rows) and vals[j] is not None and (_LESS.match(rows[j][0]) or _PLUS.match(rows[j][0])):
            s, x = rows[j][1], vals[j]
            if _LESS.match(rows[j][0]) and x > 0:
                s, x = f"({s.strip()})", -x
            steps.append({"label": rows[j][0], "value": s})
            run, j = run + x, j + 1
        big = max(abs(vals[i]), abs(vals[j] or 0) if j < len(rows) else 0)
        if len(steps) >= 3 and j < len(rows) and vals[j] is not None and sum(
                abs(rc.value(st["value"])) for st in steps[1:]) >= 0.05 * big:  # the items must move the total
            steps.append({"label": rows[j][0], "value": rows[j][1], "total": True})
            dec = max(rc._decimals(st["value"]) for st in steps)  # labels keep the panel's precision
            b = {"kind": "bridge", "title": p.get("title", ""), "steps": steps,
                 "format": "0" + ("." + "0" * dec if dec else "")}
            if not rc.check(b):
                rest = _rest(p, [n for n in range(len(rows)) if not i <= n <= j])
                return [b] + ([rest] if rest else [])
    return None


def as_columns(p):
    """A projections table (period columns) with its headline amount rows (non-negative, before the first (+)/(-)
    item, at most two) redrawn as clustered columns; the other rows stay as a table. [columns] or [columns, rest],
    or None."""
    from . import render_charts as rc
    cols = p.get("columns", [])
    if p["kind"] != "table" or len(cols) < 4 or len(p["rows"]) > 10:
        return None
    if sum(bool(_PERIOD.search(str(c))) for c in cols[1:]) < 0.6 * (len(cols) - 1):
        return None
    pick = []
    for n, r in enumerate(p["rows"]):
        lab, cells = r["cells"][0], r["cells"][1:]
        if _LESS.match(lab) or _PLUS.match(lab) or len(pick) == 2:
            break
        nums = [rc.value(c) for c in cells]
        if "%" in lab or any("%" in c or "x" in c.lower() for c in cells if not rc._NA.match(c)):
            continue
        if all(x is not None and x >= 0 or rc._NA.match(c) for x, c in zip(nums, cells)) and sum(x is not None for x in nums) >= 2:
            pick.append(n)
    if not pick:
        return None
    dec = max(rc._decimals(c) for n in pick for c in p["rows"][n]["cells"][1:])
    ch = {"kind": "columns", "title": p.get("title", ""), "categories": [str(c) for c in cols[1:]],
          "series": [{"name": p["rows"][n]["cells"][0].strip(), "values": list(p["rows"][n]["cells"][1:])} for n in pick],
          "format": "0" + ("." + "0" * dec if dec else "")}
    if rc.check(ch):
        return None
    rest = _rest(p, [n for n in range(len(p["rows"])) if n not in pick])
    return [ch] + ([rest] if rest else [])


def redrawn(slide):
    """(tag, slide) for each other visual form of the same numbers: every bridge or columns redraw alone, then all
    of them together. Football fields have none here."""
    if slide.get("layout") != "tables":
        return []
    subs = []
    for i, p in enumerate(slide["panels"]):
        for tag, f in (("bridge", as_bridge), ("columns", as_columns)):
            got = f(p)
            if got:
                subs.append((tag, i, got))
    for k in ("side", "below"):  # a side column's bridge is drawn in the main flow
        for p in (slide.get(k) or {}).get("panels", []):
            got = as_bridge(p)
            if got:
                subs.append(("bridge", (k, p), got))
    def apply(chosen):
        sl = copy.deepcopy(slide)
        panels = []
        for i, p in enumerate(slide["panels"]):
            hit = next((g for _, j, g in chosen if j == i), None)
            panels += [{k: v for k, v in q.items() if k != "row"} for q in copy.deepcopy(hit)] if hit else [copy.deepcopy(p)]
        for _, j, g in chosen:
            if isinstance(j, tuple):
                k, p = j
                rest = [q for q in sl[k]["panels"] if q != p]
                if rest:
                    sl[k]["panels"] = rest
                else:
                    sl.pop(k)
                panels += [{kk: v for kk, v in q.items() if kk != "row"} for q in copy.deepcopy(g)]
        sl["panels"] = panels
        return sl
    out = [(tag, apply([s])) for s in subs for tag in [s[0]]]
    if len(subs) > 1:
        out.append(("+".join(s[0] for s in subs), apply(subs)))
    for tag, j, g in subs:  # a bridge as a full-height column beside the rest (Citi's DCF page)
        if tag != "bridge":
            continue
        sl = apply([(tag, j, [])])
        if not sl["panels"] or sl.get("side"):
            continue
        for w in (0.3, 0.4):
            out.append((tag + "-side", dict(copy.deepcopy(sl), side={"at": "right", "width": w, "panels": [
                dict(copy.deepcopy(q), row=n) for n, q in enumerate(g, 1)]})))
    return out


def _all_panels(slide):
    return slide.get("panels", []) + [q for k in ("side", "below") for q in (slide.get(k) or {}).get("panels", [])]


def key_row(slide):
    """`slide` with its result row (implied value or price per share) tinted as a key row, when a table or labelled
    panel has one and no row of that panel is tinted yet; else None."""
    sl = copy.deepcopy(slide)
    for p in _all_panels(sl):
        if p["kind"] not in ("table", "labelled") or any(r.get("style") == "highlight" for r in p["rows"]):
            continue
        hits = [r for r in p["rows"] if _RESULT.search(str(r["cells"][0]))]
        if hits:
            hits[-1]["style"] = "highlight"
            return sl
    return None


def archetypes(sig, slide):
    """Which of the page archetypes a layout shows: table-led, chart-led, commentary rail, split panels, key row."""
    tags = {"chart-led" if sig["lead"] and sig["lead"][0] == "chart" else "table-led"}
    side = [b for b in sig["blocks"] if b[2][3] > 0.8 and b[2][2] < 0.6 and len(sig["blocks"]) > 1]
    if any(b[0] == "text" for b in side):
        tags.add("commentary rail")
    rows = {}
    for b in sig["blocks"]:
        if b[0] != "text" and b not in side:
            rows.setdefault(round(b[2][1], 1), []).append(b)
    if any(len(r) >= 2 for r in rows.values()):
        tags.add("split panels")
    if any(r.get("style") == "highlight" and _RESULT.search(str((r.get("cells") or [r.get("label", "")])[0]))
           for p in _all_panels(slide) for r in p.get("rows", [])):
        tags.add("key row")
    return tags


def distinct(slide, style=None, size=(1056, 816), k=4, bank=None, min_pt=7.0, slack=0.25, min_diff=None,
             limits=STRICT, conventions=False):
    """Up to k strict-valid layouts of `slide` that a reader sees as different (`difference` >= min_diff, default
    DISTINCT, to every other pick), best first. Candidates are compose's arrangements of the slide as written and
    of each other visual form of its numbers (`redrawn`). After the best, each pick is the one that adds the most
    archetypes not yet shown, then the best score, among those within `slack` of the best score. If no pick shows a
    key row, the second pick gets one when the content has a result row and it stays valid.
    Returns compose's dict; each pick also carries "sig", "form" ("as written" or the redraw) and "archetypes"."""
    min_diff = DISTINCT if min_diff is None else min_diff
    bank = bank if bank is not None else (style if isinstance(style, str) else None)
    splits = BANKS.get(bank, BANKS[None])["splits"]
    pool, rejected, seen = [], {}, set()
    for form, base in [("as written", slide)] + redrawn(slide):
        for fam, cand in candidates(base, tuple(splits)):
            key = repr(cand)
            if key in seen:
                continue
            seen.add(key)
            c = _try(cand, style, size, bank, min_pt, limits, rejected)
            if c:
                pool.append(dict(c, family=fam, form=form))
    pool.sort(key=lambda c: -c["score"])
    picked = pool[:1]
    while pool and len(picked) < k:
        best, have = pool[0]["score"], set().union(*(p["archetypes"] for p in picked))
        ok = [c for c in pool if c not in picked and c["score"] >= best - slack
              and min(difference(c["sig"], p["sig"])[0] for p in picked) >= min_diff]
        if not ok:
            break
        picked.append(max(ok, key=lambda c: (len(c["archetypes"] - have), c["score"])))
    if len(picked) >= 2 and not any("key row" in p["archetypes"] for p in picked):
        kr = key_row(picked[1]["slide"])
        c = kr and _try(kr, style, size, bank, min_pt, limits, {})
        if c:
            picked[1] = dict(picked[1], **{x: c[x] for x in ("slide", "score", "terms", "desc", "opts", "sig")},
                             archetypes=picked[1]["archetypes"] | {"key row"})
    res = {"picked": picked, "pool": len(pool), "rejected": rejected}
    return _advise(res, style, size) if conventions else res


def _try(cand, style, size, bank, min_pt, limits, rejected):
    m = measure(cand, style, size)
    total, terms = score(m, bank, min_pt, cand, **limits)
    if total is None:
        reason = terms.split(" ")[0] if not terms.startswith("does") else "fit"
        rejected[reason] = rejected.get(reason, 0) + 1
        return None
    sig = signature(m)
    return {"slide": cand, "score": round(total, 4), "terms": terms, "desc": descriptor("", m), "opts": m["opts"],
            "sig": sig, "archetypes": archetypes(sig, cand)}
