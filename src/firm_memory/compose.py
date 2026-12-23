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
    return _range_panel(groups, reference=True)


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


def candidates(slide, splits=(1 / 3, 0.5, 2 / 3), dense=False):
    """(family, slide) pairs: spec v2 arrangements of the same content. With `dense` (opt-in, HOR-r3), a football
    field's own side column (commentary, assumptions) is kept, and a reference or strip table that goes to the side
    stacks under it instead of replacing it."""
    out = []
    sl = copy.deepcopy(slide)
    if sl["layout"] == "football_field":
        own = (sl.get("side") or {}).get("panels", []) if dense else []
        stack = lambda ps: [dict(p, row=i + 1) for i, p in enumerate(copy.deepcopy(own) + copy.deepcopy(ps))]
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
                            b["side"] = {"at": "right", "width": 0.3, "panels": stack(extra) if own else copy.deepcopy(extra)}
                        out.append((fam + "+table-below", b))
                    continue
                elif mode == "strip-right":
                    extra.append(_strip_table(strip, True))
                    fam += "+table-right"
                if extra:
                    for w in sorted({s for s in splits if 0.2 <= 1 - s <= 0.45} | {0.3}):
                        b = copy.deepcopy(base)
                        side_w = w if w <= 0.45 else 1 - w
                        b["side"] = {"at": "right", "width": round(side_w, 3), "panels": stack(extra)}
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


def rule_values(m, slide=None, bank=None, tables=False, top=None):
    """Every hard-rule measure of a measured candidate, none of them stopping at the first failure (wave 4 Y):
    "error" (fit), "hits" (collide.collisions; `tables` adds text inside a table frame), "stretch" [(frame width,
    natural width, title)] per table panel in panel order, "min_pt", "overlaps" [(frame, block)], "hole", "band",
    "ragged" (fractions as `score` reads them), "bands" [(position, top, height)] (`_bands`), plus the soft terms'
    inputs under "soft". Geometry is None when the
    slide does not render or has no body. `top` (wave 5 AD): the content area starts there, not at the first block,
    so space pushed under the heading shows as a "lead" band."""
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
    y0 = min(e[3] for e in body) if top is None else min(top, min(e[3] for e in body))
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
          min_type=None, tables=False, max_mid=None, max_tail=None, top=None):
    """(total, terms) for a measured candidate, or (None, reason) if a hard constraint fails. Hard constraints:
    fit, type at or above min_pt, no table frame overlapping another block, no row of blocks leaving more than
    max_hole of the content width empty (orphan whitespace), and no table drawn wider than max_stretch times
    its natural width (a stretched table reads as empty columns), no empty horizontal band taller than max_band
    of the content area, and side-by-side blocks ending within max_ragged of each other. `min_type` (a calibration's
    type floor) overrides min_pt; `tables` also counts text printed inside a table frame as a collision (wave 4 Y).
    `max_mid` (with `max_tail`) replaces max_band by a position-aware limit: a gap with a block below it may not
    exceed max_mid, space above the notes may not exceed max_tail (wave 5 AA, calibration GAP). `top`: as rule_values
    (a page `distribute` moved down is measured from where its content area starts)."""
    v = rule_values(m, slide, bank, tables, top)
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
        blocks.append(["text" if name.startswith("Cards") else "chart", name.partition(": ")[2] or name,
                       tuple(map(int, xywh))])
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
    lead = (a["lead"] != b["lead"]) if same or None in (a["lead"], b["lead"]) else (a["lead"][0] != b["lead"][0])
    emph = sum(abs(a["share"].get(c, 0) - b["share"].get(c, 0)) for c in ("table", "chart", "text")) / 2
    fam = 0.0 if a["family"] == b["family"] else 0.5 if a.get("exhibits") == b.get("exhibits") else 1.0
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


# Wave 5 AD (docs/research/protocols/AD-balance.md): instead of rejecting a page with empty space, give the space out
# the way a banker would. Opt-in: `distribute`, and `compose / distinct (..., balance=True)`.
BALANCE = {"max_lead": 0.20, "max_mid": 0.17, "max_tail": 0.20}  # wave 5 AA's suggested limits (shape)
JUSTIFY = (0.5, 0.75, 1.0, 1.5, 2.0, 3.0)  # em a table row may stretch; 3 = Morgan Stanley's own (swarm D), the most measured
TIGHTEN = (0.9, 0.8, 0.7, 0.6)  # share of the body area a short page's block group is drawn in, centred


def _excess(bands, lim):
    """How far a page's empty bands run over the limits (0 = within all of them)."""
    return sum(max(0.0, h - lim.get("max_" + pos, 1.0)) for pos, _, h in bands)


def _house_pt(st, size):
    """The house body size in pt for a profile dict (None: the default house)."""
    if st is None:
        return rp.BODY_PT
    h = round(rp.W * size[1] / size[0])
    return round(st["body"]["size"] * h / rp.PT * 2) / 2


def _no_worse(v, ref, house_pt):
    """A redrawn page may not break a rule its first drawing kept: no new collision (text inside a table counts),
    no smaller or over-house type, no new orphan whitespace, ragged bottoms, stretched table or overlap."""
    if v["error"] is not None or v["soft"] is None:
        return False
    sizes = [x for e in v["soft"]["frames"] for x in e[6]]
    if sizes and max(sizes) > house_pt:
        return False
    if ref is None or ref["error"] is not None:
        return not v["hits"]
    worst = lambda xs: max((fw / nat for fw, nat, _ in xs if nat), default=0.0)
    return (len(v["hits"]) <= len(ref["hits"]) and (v["min_pt"] or 0) >= (ref["min_pt"] or 0)
            and len(v["overlaps"]) <= len(ref["overlaps"])
            and v["hole"] <= max(ref["hole"], STRICT["max_hole"]) and v["ragged"] <= max(ref["ragged"], STRICT["max_ragged"])
            and worst(v["stretch"]) <= max(worst(ref["stretch"]), STRICT["max_stretch"]))


def distribute(slide, style=None, size=(1056, 816), limits=BALANCE, tighten=TIGHTEN):
    """`slide` and the style to draw it in, with the page's free vertical space given out instead of left as an
    empty band (wave 5 AD). In order, stopping at the first drawing whose bands are all within `limits`:
    1. as drawn;
    2. the body runs down to the page's own notes (profile `fit.frame`), so type the frame shrank can grow back,
       never above the house size;
    3. table and grid rows stretch into spare height (`body.justify`), up the JUSTIFY ladder;
    4. the block group is drawn in a tighter body area (TIGHTEN shares), centred between heading and notes: a gap
       between exhibits closes as the lower one moves up, and what is left is split above and below.
    A drawing is used only if it breaks no rule the first drawing kept (`_no_worse`). If none is within the limits,
    the one with the least excess. `tighten=()` skips step 4 (wave 5 AG: centring only moves the empty band under
    the heading). Returns {"slide", "style" (the input or a profile dict), "m" (measure),
    "top" (where the content area starts: score and rule_values read bands from there), "step", "excess"}."""
    st = rp.load_style(style) if style is not None else None
    house = _house_pt(st, size)
    first = measure(slide, style, size)
    top = None if first.get("error") or not first["body"] else min(e[3] for e in first["body"])
    ref = rule_values(first, slide, None, True, top)
    tries = [("as drawn", slide, style)]
    if st is not None:
        for j in (None,) + tuple(j for j in JUSTIFY if j > (st["body"].get("justify") or 0)):
            s2 = copy.deepcopy(st)
            s2["fit"] = {**(s2.get("fit") or {}), "frame": "notes"}
            if j:
                s2["body"]["justify"] = j
            tries.append(("notes" if j is None else f"justify {j:g}", slide, s2))
    best = None

    def judge(step, sl, sty, m, top_):
        nonlocal best
        v = rule_values(m, sl, None, True, top_)
        if step != "as drawn" and not _no_worse(v, ref, house):
            return False
        x = _excess(v["bands"], limits) if v["error"] is None else None
        if x is not None and (best is None or best["excess"] is None or x < best["excess"] - 1e-9):
            best = {"slide": sl, "style": sty, "m": m, "top": top_, "step": step, "excess": round(x, 4)}
        elif best is None:
            best = {"slide": sl, "style": sty, "m": m, "top": top_, "step": step, "excess": None}
        return x == 0

    for step, sl, sty in tries:
        m = first if step == "as drawn" else measure(sl, sty, size)
        if m.get("error"):
            if step == "as drawn":
                judge(step, sl, sty, m, None)
                continue
            if first.get("error"):
                break  # the roomiest frame does not fit either: nothing further down the ladder will
            continue
        t = top if top is not None else min(e[3] for e in m["body"])
        if judge(step, sl, sty, m, t):
            return best
    if best is None or best["excess"] in (None, 0) or best["slide"].get("frame"):
        return best
    sl0, sty0, m0, t0 = best["slide"], best["style"], best["m"], best["top"]
    st0 = rp.load_style(sty0) if sty0 is not None else None
    mx = round(st0.get("margin", 0.057) * rp.W) if st0 else rp.MX
    bottom = m0["floor"] - 0.12 * rp.EMU_IN
    framed = lambda y, hh: dict(copy.deepcopy(sl0), frame={"body": [mx / rp.W, y / m0["H"], (rp.W - 2 * mx) / rp.W,
                                                                     hh / m0["H"]]})
    for f in tighten:
        hh = f * (bottom - t0)
        y = t0 + (bottom - t0 - hh) / 2
        m = measure(framed(y, hh), sty0, size)
        if m.get("error"):
            break
        # centre what was drawn: blocks rarely fill their box, so split the space left above and below evenly
        boxes = [e for e in m["body"] if e[0] != "cxnSp"]
        lead, tail = min(e[3] for e in boxes) - t0, m["floor"] - 0.02 * m["H"] - max(e[3] + e[5] for e in boxes)
        y = max(t0, y + (tail - lead) / 2)
        sl, m2 = framed(y, hh), None
        if abs(tail - lead) > 0.005 * m["H"]:
            m2 = measure(sl, sty0, size)
        if m2 is None or m2.get("error"):
            sl, m2 = framed(t0 + (bottom - t0 - hh) / 2, hh), m
        if judge(f"tighten {f:g}", sl, sty0, m2, t0):
            break
    return best


def _balanced(cand, style, size, balance):
    """`distribute`, with balance="stretch" (wave 5 AG) leaving out the centring step."""
    return distribute(cand, style, size, tighten=() if balance == "stretch" else TIGHTEN)


def _advise(res, style, size):
    """Adds each pick's advisory convention findings (conventions.check on its spec and drawn XML) under "advice"."""
    from . import conventions
    for p in res["picked"]:
        p["advice"] = conventions.check(slide=p["slide"], xml=measure(p["slide"], p.get("style", style), size).get("xml"),
                                       style=p.get("style", style))
    return res


def compose(slide, style=None, size=(1056, 816), k=4, bank=None, min_pt=7.0, slack=0.15, min_dist=0.12, limits=STRICT,
            min_diff=None, conventions=False, balance=False):
    """Up to k diverse, valid layouts for `slide`, best first: [{"slide", "family", "score", "terms", "desc",
    "opts" (render options it needs)}]. With `min_diff` (e.g. DISTINCT), a pick must also be at least that far,
    by `difference`, from every other pick: no near-duplicates a reader would call one layout.
    plus, under key "rejected", the count of candidates each hard constraint removed. `conventions` (opt-in, wave 5
    AA) adds each pick's advisory convention findings under "advice"; they never reject a candidate. `balance`
    (opt-in, wave 5 AD) runs `distribute` on each candidate before it is scored; a pick then carries the "style" it
    must be drawn in. balance="stretch" (wave 5 AG): the same without centring (step 4 of `distribute`)."""
    bank = bank if bank is not None else (style if isinstance(style, str) else None)
    splits = BANKS.get(bank, BANKS[None])["splits"]
    pool, rejected = [], {}
    seen = set()
    for fam, cand in candidates(slide, tuple(splits)):
        key = repr(cand)
        if key in seen:
            continue
        seen.add(key)
        b = _balanced(cand, style, size, balance) if balance else {"slide": cand, "m": measure(cand, style, size), "top": None}
        cand, m = b["slide"], b["m"]
        total, terms = score(m, bank, min_pt, cand, **limits, top=b["top"])
        if total is None:
            reason = terms.split(" ")[0] if not terms.startswith("does") else "fit"
            rejected[reason] = rejected.get(reason, 0) + 1
            continue
        pool.append({"slide": cand, "family": fam, "score": round(total, 4), "terms": terms,
                     "desc": descriptor(fam, m), "opts": m["opts"], **({"sig": signature(m)} if min_diff else {}),
                     **({"style": b["style"]} if balance else {})})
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
    return dict(copy.deepcopy(p), title="", rows=[copy.deepcopy(p["rows"][i]) for i in keep], rest=True)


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


def redrawn(slide, wide=False, dense=False, repertoire=False):
    """(tag, slide) for each other visual form of the same numbers: every bridge or columns redraw alone, then all
    of them together. Football fields have none here. With `wide` (opt-in, wave 4 V), also: peer-multiple columns
    beside a comps table (or with its statistics as a strip), precedents by date, premia columns, key terms as cards,
    and a football field as a table of its ranges."""
    if wide and slide.get("layout") == "football_field":
        return [("ranges table", as_ranges_table(slide, keep_side=dense))]
    if slide.get("layout") != "tables":
        return []
    subs = []
    fns = (("bridge", as_bridge), ("columns", as_columns))
    if wide:
        fns += (("peer columns", as_peer_columns), ("peer strip", lambda p: as_peer_columns(p, strip=True)),
                ("date columns", lambda p: as_date_columns(p, slide["panels"])), ("premia columns", as_premia),
                ("cards", as_cards))
    if repertoire:  # opt-in (AUTO-repertoire): combo bar+line, horizontal bars, scatter
        fns += (("combo", as_combo), ("hbars", as_hbars), ("scatter", lambda p: as_scatter(p, slide["panels"])))
    for i, p in enumerate(slide["panels"]):
        for tag, f in fns:
            if p.get("rest"):  # what an earlier redraw left as a table is not redrawn again (amendment V1)
                continue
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
    together = [s for n, s in enumerate(subs) if s[1] not in [t[1] for t in subs[:n]]]  # one redraw per panel
    if len(together) > 1:
        out.append(("+".join(s[0] for s in together), apply(together)))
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


def key_row(slide, median=False):
    """`slide` with its result row (implied value or price per share) tinted as a key row, when a table or labelled
    panel has one and no row of that panel is tinted yet; else None. With `median` (wave 4 V), a table's Median row
    is the key row when no result row is."""
    for pat in (_RESULT, _MEDIAN) if median else (_RESULT,):
        sl = copy.deepcopy(slide)
        for p in _all_panels(sl):
            if p["kind"] not in ("table", "labelled") or any(r.get("style") == "highlight" for r in p["rows"]):
                continue
            hits = [r for r in p["rows"] if pat.search(str(r["cells"][0]))]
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
    if any(r.get("style") == "highlight" and (_RESULT.search(str((r.get("cells") or [r.get("label", "")])[0]))
                                              or _MEDIAN.search(str((r.get("cells") or [r.get("label", "")])[0])))
           for p in _all_panels(slide) for r in p.get("rows", [])):
        tags.add("key row")
    return tags


SHORT_BULLET = 150  # characters: a bullet this short runs on one line across the full width


def notes_row(slide):
    """True when a tables slide's first row is a bullets panel alone, of short bullets, above other rows: the full-width
    commentary row that row stretch spreads into mid-page bands (HOR-r1 SOHO3.1@6, @8)."""
    ps = slide.get("panels") or [] if slide.get("layout") == "tables" else []
    first = [p for p in ps if p.get("row", 1) == 1]
    return (len(first) == 1 and first[0]["kind"] == "bullets" and len(ps) > 1
            and all(len(" ".join(map(str, r.get("cells", [])))) <= SHORT_BULLET for r in first[0].get("rows", [])))


def _prefer_side(pool):
    """The valid layouts without a notes row, if there are any; else all of them (no frame is lost)."""
    rest = [c for c in pool if not notes_row(c["slide"])]
    return rest or pool


def distinct(slide, style=None, size=(1056, 816), k=4, bank=None, min_pt=7.0, slack=0.25, min_diff=None,
             limits=STRICT, wide=False, conventions=False, balance=False, dense=False, repertoire=False):
    """Up to k strict-valid layouts of `slide` that a reader sees as different (`difference` >= min_diff, default
    DISTINCT, to every other pick), best first. Candidates are compose's arrangements of the slide as written and
    of each other visual form of its numbers (`redrawn`). After the best, each pick is the one that adds the most
    archetypes not yet shown, then the best score, among those within `slack` of the best score. If no pick shows a
    key row, the second pick gets one when the content has a result row and it stays valid.
    Returns compose's dict; each pick also carries "sig", "form" ("as written" or the redraw) and "archetypes".
    With `wide` (opt-in, wave 4 V): the wider redraws of `redrawn(wide=True)`, a page form (table, chart, mixed, ...)
    not yet picked ranks before new archetypes, and a Median row may be the key row. `balance`: as compose.
    With `dense` (opt-in, HOR-r3): `candidates(dense=True)`, a ranges-table redraw keeps the side column, and a layout
    with a full-width first row of short bullets (`notes_row`) is used only when no other layout is valid.
    With `repertoire` (opt-in, AUTO-repertoire): the combo, horizontal-bar and scatter redraws, and a pick drawing a
    chart kind not yet picked ranks after a new page form and before new archetypes."""
    min_diff = DISTINCT if min_diff is None else min_diff
    bank = bank if bank is not None else (style if isinstance(style, str) else None)
    splits = BANKS.get(bank, BANKS[None])["splits"]
    pool, rejected, seen = [], {}, set()
    for form, base in [("as written", slide)] + redrawn(slide, wide, dense, repertoire):
        for fam, cand in candidates(base, tuple(splits), dense):
            key = repr(cand)
            if key in seen:
                continue
            seen.add(key)
            c = _try(cand, style, size, bank, min_pt, limits, rejected, balance)
            if c:
                pool.append(dict(c, family=fam, form=form))
    if dense:
        pool = _prefer_side(pool)
    pool.sort(key=lambda c: -c["score"])
    picked = pool[:1]
    while pool and len(picked) < k:
        best, have = pool[0]["score"], set().union(*(p["archetypes"] for p in picked))
        ok = [c for c in pool if c not in picked and c["score"] >= best - slack
              and min(difference(c["sig"], p["sig"])[0] for p in picked) >= min_diff]
        if not ok:
            break
        forms = {page_form(p["slide"]) for p in picked}
        charts = set().union(*(_chart_kinds(p["slide"]) for p in picked))
        picked.append(max(ok, key=lambda c: (wide and page_form(c["slide"]) not in forms,
                                             repertoire and bool(_chart_kinds(c["slide"]) - charts),
                                             len(c["archetypes"] - have), c["score"])))
    if len(picked) >= 2 and not any("key row" in p["archetypes"] for p in picked):
        kr = key_row(picked[1]["slide"], median=wide)
        c = kr and _try(kr, style, size, bank, min_pt, limits, {}, balance)
        if c:
            picked[1] = dict(picked[1], **{x: c[x] for x in ("slide", "score", "terms", "desc", "opts", "sig") + (
                ("style",) if balance else ())},
                             archetypes=picked[1]["archetypes"] | {"key row"})
    res = {"picked": picked, "pool": len(pool), "rejected": rejected}
    return _advise(res, style, size) if conventions else res


def _try(cand, style, size, bank, min_pt, limits, rejected, balance=False):
    b = _balanced(cand, style, size, balance) if balance else {"slide": cand, "m": measure(cand, style, size), "top": None}
    cand, m = b["slide"], b["m"]
    total, terms = score(m, bank, min_pt, cand, **limits, top=b["top"])
    if total is None:
        reason = terms.split(" ")[0] if not terms.startswith("does") else "fit"
        rejected[reason] = rejected.get(reason, 0) + 1
        return None
    sig = signature(m)
    return {"slide": cand, "score": round(total, 4), "terms": terms, "desc": descriptor("", m), "opts": m["opts"],
            "sig": sig, "archetypes": archetypes(sig, cand), **({"style": b["style"]} if balance else {})}


# --- wider redraws (opt-in, wave 4 V: docs/research/protocols/V-forms.md) --------------------------------------
# Each redraw shows exactly the panel's own numbers, as written: charts carry the cells' strings ("verbatim") and
# reference lines come only from rows the source already holds (a Median row). Nothing is computed.

_STAT = re.compile(r"^\s*(mean|median|average|avg\.?|high|low|max(imum)?|min(imum)?|top quartile|bottom quartile|"
                   r"(25th|75th) percentile|25th|75th)\b", re.I)
_MEDIAN = re.compile(r"^\s*median\b", re.I)
_LINE = re.compile(r"^\s*(median|mean|average)\b", re.I)
_MON = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
_DATE = re.compile(rf"^\s*({_MON}[\s\-']*\d{{2,4}}|\d{{1,2}}/(\d{{1,2}}/)?\d{{2,4}}|(19|20)\d\d|q[1-4]\s*'?\d{{2,4}}|"
                   rf"\d{{1,2}}[\s\-]{_MON}[\s\-]\d{{2,4}})\s*$", re.I)
_PREMIA = re.compile(r"premi|vwap|\bday|week|month|close|unaffected|undisturbed|\b52\b", re.I)


def page_form(slide):
    """Form class of a slide spec, as deck.form_of reads it (football_field, bridge, mixed, chart, table, text)."""
    from .deck import form_of
    return form_of(slide)


def _na(c):
    from . import render_charts as rc
    return bool(rc._NA.match(str(c)))


def _col(p, j):
    return [r["cells"][j] if j < len(r["cells"]) else "" for r in p["rows"]]


def _sub_table(p, cols, rows=None, title=""):
    """`p` with only the columns at `cols` (alignment kept) and the rows at `rows` (all by default)."""
    rows = range(len(p["rows"])) if rows is None else rows
    q = dict(copy.deepcopy(p), title=title, columns=[p["columns"][j] for j in cols], rest=True,
             rows=[dict(copy.deepcopy(p["rows"][n]), cells=[p["rows"][n]["cells"][j] for j in cols]) for n in rows])
    if p.get("align"):
        q["align"] = [p["align"][j] for j in cols]
    cols = list(cols)
    if q.get("spanners"):  # spanners over kept, adjacent columns only, re-indexed
        q["spanners"] = [dict(sp, **{"from": cols.index(sp["from"]), "to": cols.index(sp["to"])})
                         for sp in p["spanners"] if all(j in cols for j in range(sp["from"], sp["to"] + 1))
                         and cols.index(sp["to"]) - cols.index(sp["from"]) == sp["to"] - sp["from"]]
        if not q["spanners"]:
            q.pop("spanners")
    return q


def _head(p, j):
    """Column j's header with the spanner over it, if any ("Revenue – LTM")."""
    span = next((sp["label"] for sp in p.get("spanners") or [] if sp["from"] <= j <= sp["to"]), "")
    return " \u2013 ".join(x for x in (str(span).strip(), str(p["columns"][j]).strip()) if x)


def _columns_panel(title, cats, series, lines=()):
    """A verbatim columns chart, or None if render_charts.check refuses it."""
    from . import render_charts as rc
    ch = {"kind": "columns", "title": title, "categories": [str(c).strip() for c in cats], "series": series,
          "verbatim": True}
    if lines:
        ch["lines"] = list(lines)
    return None if rc.check(ch) else ch


def _lines(p, j):
    """Reference lines for column j: the panel's own Median / Mean / Average rows, as written."""
    from . import render_charts as rc
    out = []
    for r in p["rows"]:
        lab, v = str(r["cells"][0]).strip(), r["cells"][j] if j < len(r["cells"]) else ""
        if _LINE.match(lab) and rc.value(v) is not None and rc.value(v) >= 0:
            out.append({"label": lab, "value": str(v).strip()})
    return out


def as_peer_columns(p, strip=False):
    """A comps table's last multiple column (cells like "9.6x") as columns, one per peer, with the table's own Median
    and Mean rows as dashed lines. The table stays: [table, columns]. With `strip`, the table's statistics rows move to
    a narrow transposed table (one row per metric) after the chart: [peers table, columns, statistics]. Or None."""
    from . import render_charts as rc
    if p["kind"] != "table" or len(p.get("columns", [])) < 3 or len(p["rows"]) < 5:
        return None
    stat = [n for n, r in enumerate(p["rows"]) if _STAT.match(str(r["cells"][0]))]
    peer_rows = lambda j: [n for n, r in enumerate(p["rows"]) if n not in stat and r.get("style") not in
                           ("highlight", "subtotal") and rc.value(r["cells"][j]) is not None]
    for j in range(len(p["columns"]) - 1, 0, -1):
        cells = [c for c in _col(p, j) if str(c).strip() and not _na(c)]
        if not cells or sum(str(c).strip().lower().endswith("x") or str(c).strip().lower().endswith("x)")
                            for c in cells) < 0.8 * len(cells):
            continue
        peers = peer_rows(j)
        if not 4 <= len(peers) <= 16 or any(rc.value(p["rows"][n]["cells"][j]) < 0 for n in peers):
            continue
        ch = _columns_panel(_head(p, j), [p["rows"][n]["cells"][0] for n in peers],
                            [{"name": _head(p, j) or "Multiple",
                              "values": [str(p["rows"][n]["cells"][j]).strip() for n in peers]}], _lines(p, j))
        if not ch:
            continue
        if not strip:
            return [copy.deepcopy(p), ch]
        if not stat:
            return None
        keep = [n for n in range(len(p["rows"])) if n not in stat]
        metrics = [i for i in range(1, len(p["columns"])) if any(str(p["rows"][n]["cells"][i]).strip() for n in stat)]
        st = {"title": "Summary statistics", "kind": "table",
              "columns": [""] + [str(p["rows"][n]["cells"][0]).strip() for n in stat],
              "align": ["left"] + ["right"] * len(stat),
              "rows": [{"cells": [_head(p, i)] + [p["rows"][n]["cells"][i] for n in stat]} for i in metrics]}
        return [_sub_table(p, range(len(p["columns"])), keep, p.get("title", "")), ch, st]
    return None


def as_date_columns(p, siblings=()):
    """A precedents table (a date column, 5 to 20 deals) with its last non-negative multiple or premium column drawn
    as columns by announcement date. The median line is the table's own Median row, else the single sibling summary
    table column whose header names this column and that has a Median row. [table, columns] or None."""
    from . import render_charts as rc
    cols = p.get("columns", [])
    if p["kind"] != "table" or len(cols) < 3:
        return None
    deals = [n for n, r in enumerate(p["rows"]) if not _STAT.match(str(r["cells"][0]))]
    dcol = next((j for j in range(len(cols)) if re.search(r"date|announced", str(cols[j]), re.I)
                 or sum(bool(_DATE.match(str(p["rows"][n]["cells"][j]))) for n in deals) >= 0.8 * len(deals)), None)
    if dcol is None or not 5 <= len(deals) <= 20 or not all(_DATE.match(str(p["rows"][n]["cells"][dcol])) for n in deals):
        return None
    for j in range(len(cols) - 1, 0, -1):
        cells = [str(p["rows"][n]["cells"][j]).strip() for n in deals]
        vals = [rc.value(c) for c in cells]
        if j == dcol or any(v is None and not _na(c) for v, c in zip(vals, cells)) or any(v is not None and v < 0 for v in vals):
            continue
        if not all(c.endswith(("%", "x", "x)", "%)")) or _na(c) for c in cells) or sum(v is not None for v in vals) < 5:
            continue
        lines = _lines(p, j)
        if not lines:
            name = str(cols[j]).strip().lower()
            hits = [(q, i) for q in siblings if q is not p and q["kind"] == "table" and any(
                _MEDIAN.match(str(r["cells"][0])) for r in q["rows"])
                for i, c in enumerate(q.get("columns", [])) if i and re.search(rf"\b{re.escape(name)}\b", str(c).lower())]
            counted = lambda h: re.findall(r"\((\d+)\)", str(h[0]["columns"][h[1]]))
            hits = [h for h in hits if not counted(h) or str(len(deals)) in counted(h)]  # a count must be these deals
            if len(hits) > 1:  # several summary columns name it: the one counting these deals
                hits = [h for h in hits if f"({len(deals)})" in str(h[0]["columns"][h[1]])]
            if len(hits) == 1:
                q, i = hits[0]
                lines = [l for l in _lines(q, i) if _MEDIAN.match(l["label"])]
        ch = _columns_panel(f"{str(cols[j]).strip()} by announcement date", [p["rows"][n]["cells"][dcol] for n in deals],
                            [{"name": str(cols[j]).strip(), "values": cells}], lines)
        if ch:
            return [copy.deepcopy(p), ch]
    return None


def as_premia(p):
    """A premiums table (its percentage columns, at most 4 statistics rows or at most 10 period rows) as columns:
    statistics rows become series over the periods, or period rows become categories. Other columns stay as a table
    after the chart. [columns] or [columns, rest], or None."""
    cols = p.get("columns", [])
    if p["kind"] != "table" or len(cols) < 2 or len(p["rows"]) < 2:
        return None
    pct = [j for j in range(1, len(cols)) if all(str(c).strip().endswith(("%", "%)")) or _na(c) for c in _col(p, j))
           and any(not _na(c) for c in _col(p, j))]
    labels = [str(r["cells"][0]).strip() for r in p["rows"]]
    if not pct or not (_PREMIA.search(p.get("title", "") + " " + " ".join(map(str, cols)))
                       or sum(bool(_PREMIA.search(l)) for l in labels) >= 0.5 * len(labels)):
        return None
    other = [j for j in range(1, len(cols)) if j not in pct]
    if not other and len(p["rows"]) <= 4 and len(pct) >= 2:
        ch = _columns_panel(p.get("title", ""), [cols[j] for j in pct],
                            [{"name": l, "values": [str(r["cells"][j]).strip() for j in pct]} for l, r in zip(labels, p["rows"])])
    elif len(p["rows"]) <= 10 and len(pct) <= 3:
        ch = _columns_panel(p.get("title", ""), labels,
                            [{"name": str(cols[j]).strip(), "values": [str(c).strip() for c in _col(p, j)]} for j in pct])
    else:
        return None
    if not ch:
        return None
    return [ch] + ([_sub_table(p, [0] + other)] if other else [])


def as_cards(p):
    """A labelled panel of 3 to 12 terms as a grid of cards (same labels, same values, highlight kept). [cards] or None."""
    if p["kind"] != "labelled" or not 3 <= len(p["rows"]) <= 12:
        return None
    rows = [{"cells": list(r["cells"]), **({"style": r["style"]} if r.get("style") else {})} for r in p["rows"]]
    if any(len(r["cells"]) != 2 or not all(str(c).strip() for c in r["cells"]) for r in rows):
        return None
    return [{"kind": "cards", "title": p.get("title", ""), "rows": rows}]


def _range_panel(groups, reference=False):
    """Keep the basis, alternative and point attached to the row even in a narrow reference panel."""
    marks = any(r.get("markers") for g in groups for r in g["rows"])
    title = "For reference" if reference else "Implied ranges"
    cols = ["Reference" if reference else "Analysis", "Basis", "Low", "High"] + (["Point"] if marks else [])
    pad = [""] if marks else []
    rows = []
    for g in groups:
        if reference and len(groups) == 1:
            title = g.get("name") or title
        else:
            rows.append({"cells": [g["name"], "", "", ""] + pad, "style": "subtotal"})
        for r in g["rows"]:
            basis = "; ".join([r.get("basis") or ""] + list(r.get("comments") or []) + [r.get("callout") or ""])
            label = f'{r["badge"]}  {r["label"]}' if r.get("badge") else r["label"]
            rows.append({"cells": [label, basis.strip("; ").strip(), r["low"], r["high"]] + pad})
            if r.get("alt"):
                a = r["alt"]
                rows.append({"cells": ["\u2013 " + a["label"], "", a["low"], a["high"]] + pad})
            for m in r.get("markers") or []:
                rows.append({"cells": ["\u2013 " + m["label"], "", "", "", m["value"]]})
    align = ["left", "left", "right", "right"] + (["right"] if marks else [])
    if reference and not any(r["cells"][1] for r in rows):
        del cols[1], align[1]
        for r in rows:
            del r["cells"][1]
    return {"title": title, "kind": "table", "columns": cols, "align": align, "rows": rows}


def as_ranges_table(slide, keep_side=False):
    """A football field as tables of its ranges, reference prices and implied metrics."""
    panels = [_range_panel(slide["groups"])]
    if slide.get("lines"):
        panels.append({"title": "Reference prices", "kind": "cards" if len(slide["lines"]) >= 2 else "labelled", "rows": [
            {"cells": rp.reference_price_cells(ln["label"], ln["value"], (slide.get("axis") or {}).get("format")),
             **({"style": "highlight"} if ln.get("emphasis") else {})}
            for ln in slide["lines"]]})
    if slide.get("strip"):
        panels.append(_strip_table(slide["strip"], False))
    keep = {k: copy.deepcopy(v) for k, v in slide.items()
            if k in ("title", "subtitle", "footnotes", "source") + (("side",) if keep_side else ())}
    return {"layout": "tables", **keep, "panels": panels}


def continuation(slide):
    """(tag, first page, continued page) for each way to split a tables slide's panels in reading order across two
    pages (opt-in, wave 4 V): the second page's title gains "(cont'd)"; subtitle, notes and source go on both. Slides
    with their own side column or band are not split."""
    if slide.get("layout") != "tables" or slide.get("side") or slide.get("below") or len(slide["panels"]) < 2:
        return []
    out = []
    for i in range(1, len(slide["panels"])):
        a = dict(copy.deepcopy(slide), panels=[{k: v for k, v in q.items() if k not in ("row", "width")}
                                               for q in copy.deepcopy(slide["panels"][:i])])
        b = dict(copy.deepcopy(slide), title=slide.get("title", "") + " (cont'd)",
                 panels=[{k: v for k, v in q.items() if k not in ("row", "width")} for q in copy.deepcopy(slide["panels"][i:])])
        out.append((f"split{i}", a, b))
    return out


# --- repertoire redraws (opt-in, AUTO-repertoire: docs/research/protocols/AUTO-repertoire.md) -------------------
# As the wide redraws: every chart label is a cell of the source panel, as written; nothing is computed.

_PCT_ROW = re.compile(r"%|margin|growth", re.I)
_GROWTH = re.compile(r"growth|cagr", re.I)


def _chart_kinds(slide):
    from . import render_charts as rc
    return {p.get("kind") for p in _all_panels(slide)} & (set(rc.KINDS) - {"cards"})


def _gap(c):
    """n.a., NM or a dash: a cell with no number to draw."""
    return _na(c) or str(c).strip() in ("", "\u2013", "-", "\u2014")


def _drawn(c):
    """A cell for a chart series: as written, or "n.a." for a gap (gaps are never drawn)."""
    return "n.a." if _gap(c) else str(c).strip()


def _unit(cells, suffix):
    """Share test: at least 80% of the non-gap cells end with the suffix ("x" or "%"), and there is at least one."""
    got = [str(c).strip().lower().rstrip(")") for c in cells if not _gap(c)]
    return bool(got) and sum(g.endswith(suffix) for g in got) >= 0.8 * len(got)


def as_combo(p):
    """A projection table's % row (margin or growth, 3+ numbers over 3+ period columns) with the nearest amount row
    above it (non-negative): the amount as columns and the % as a line, over the period columns. The two rows leave
    the table unless they hold cells outside the period columns, then the table stays whole.
    [combo, rest] or [combo, table], or None."""
    from . import render_charts as rc
    cols, rows = p.get("columns", []), p.get("rows", [])
    if p["kind"] != "table" or len(cols) < 4:
        return None
    per = [j for j in range(1, len(cols)) if _PERIOD.search(str(cols[j])) and not re.search(r"terminal", str(cols[j]), re.I)]
    if len(per) < 3 or len(per) < 0.6 * (len(cols) - 1):
        return None
    for n, r in enumerate(rows):
        lab = str(r["cells"][0]).strip()
        pc = [r["cells"][j] for j in per]
        if not _PCT_ROW.search(lab) or not _unit(pc, "%") or sum(not _gap(c) for c in pc) < 3:
            continue
        m = next((i for i in range(n - 1, -1, -1) if not _PCT_ROW.search(str(rows[i]["cells"][0]))), None)
        if m is None or _LESS.match(str(rows[m]["cells"][0])) or _PLUS.match(str(rows[m]["cells"][0])):
            continue
        am = [rows[m]["cells"][j] for j in per]
        vals = [rc.number(c) for c in am]
        if any(v is None and not _gap(c) for v, c in zip(vals, am)) or any(v is not None and v < 0 for v in vals) \
                or sum(v is not None for v in vals) < 3:
            continue
        name = str(rows[m]["cells"][0]).strip()
        ch = {"kind": "combo", "title": f"{name} and {lab}", "categories": [str(cols[j]).strip() for j in per],
              "bars": {"name": name, "values": [_drawn(c) for c in am]},
              "line": {"name": lab, "values": [_drawn(c) for c in pc]}}
        if rc.check(ch):
            continue
        outside = [j for j in range(1, len(cols)) if j not in per]
        lossy = any(not _gap(rows[i]["cells"][j]) for i in (m, n) for j in outside if j < len(rows[i]["cells"]))
        if lossy:
            return [ch, copy.deepcopy(p)]
        ch["title"] = p.get("title") or ch["title"]  # _rest blanks the table title: the chart keeps it (and its unit)
        rest = _rest(p, [i for i in range(len(rows)) if i not in (m, n)])
        return [ch] + ([rest] if rest else [])
    return None


def _entity_col(p, rows):
    """The column naming each row: the first, unless it holds dates (a precedents table), then the Target column."""
    first = [str(p["rows"][n]["cells"][0]) for n in rows]
    if not re.search(r"date|announced", str(p["columns"][0]), re.I) and sum(bool(_DATE.match(c)) for c in first) < 0.8 * len(first):
        return 0
    return next((j for j, c in enumerate(p["columns"]) if re.search(r"target", str(c), re.I)), None)


def as_hbars(p):
    """A comps or precedents table's last multiple column as horizontal bars, one per entity (4 to 16), longest first,
    with the table's own Median and Mean rows as reference lines; a highlighted row is a key bar. The table stays:
    [table, hbars], or None."""
    from . import render_charts as rc
    cols = p.get("columns", [])
    if p["kind"] != "table" or len(cols) < 2 or len(p["rows"]) < 4:
        return None
    stat = {n for n, r in enumerate(p["rows"]) if _STAT.match(str(r["cells"][0]))}
    for j in range(len(cols) - 1, 0, -1):
        ents = [n for n, r in enumerate(p["rows"]) if n not in stat and r.get("style") != "subtotal"
                and j < len(r["cells"]) and rc.number(r["cells"][j]) is not None]
        if not 4 <= len(ents) <= 16 or not _unit(_col(p, j), "x"):
            continue
        e = _entity_col(p, ents)
        if e is None or e == j or any(rc.number(p["rows"][n]["cells"][j]) < 0 for n in ents):
            continue
        ents.sort(key=lambda n: -rc.number(p["rows"][n]["cells"][j]))
        ch = {"kind": "hbars", "title": _head(p, j), "categories": [str(p["rows"][n]["cells"][e]).strip() for n in ents],
              "values": [str(p["rows"][n]["cells"][j]).strip() for n in ents], "lines": _lines(p, j),
              "key": [i for i, n in enumerate(ents) if p["rows"][n].get("style") == "highlight"]}
        if not ch["lines"]:
            ch.pop("lines")
        if not rc.check(ch):
            return [copy.deepcopy(p), ch]
    return None


def as_scatter(p, siblings=()):
    """A comps table's last multiple column (y) against a growth or margin column (x) of the same table, or of a
    sibling table whose first column names the same companies: one labelled point per company with both values (4+).
    Growth columns are preferred to margin. The table stays: [table, scatter], or None."""
    from . import render_charts as rc
    cols, rows = p.get("columns", []), p.get("rows", [])
    if p["kind"] != "table" or len(cols) < 2:
        return None
    stat = {n for n, r in enumerate(rows) if _STAT.match(str(r["cells"][0]))}
    ents = [n for n, r in enumerate(rows) if n not in stat and r.get("style") != "subtotal"
            and any(rc.number(c) is not None for c in r["cells"][1:])]
    if len(ents) < 4 or _entity_col(p, ents) != 0:
        return None
    labels = [str(rows[n]["cells"][0]).strip() for n in ents]
    yj = next((j for j in range(len(cols) - 1, 0, -1) if _unit(_col(p, j), "x")), None)
    if yj is None:
        return None
    pool = []
    for q in [p] + [q for q in siblings if q is not p and q.get("kind") == "table"]:
        by = {str(r["cells"][0]).strip(): r for r in q.get("rows", [])}
        if q is not p and not all(l in by for l in labels):
            continue
        for j, c in enumerate(q.get("columns", [])):
            if j and _unit(_col(q, j), "%") and re.search(r"growth|cagr|margin", _head(q, j), re.I):
                pool.append((not _GROWTH.search(_head(q, j)), q is not p, j, q, by))
    for _, _, j, q, by in sorted(pool, key=lambda t: t[:3]):
        xs = [_drawn(by[l]["cells"][j]) for l in labels]
        ys = [_drawn(rows[n]["cells"][yj]) for n in ents]
        ch = {"kind": "scatter", "title": f"{_head(p, yj)} vs. {_head(q, j)}", "labels": labels,
              "x": {"name": _head(q, j), "values": xs}, "y": {"name": _head(p, yj), "values": ys},
              "key": [i for i, n in enumerate(ents) if rows[n].get("style") == "highlight"]}
        if not rc.check(ch):
            return [copy.deepcopy(p), ch]
    return None
