"""Spec v2 chart panels (docs/research/2026-12-23-wave2-i-charts.md): `bridge` (waterfall), `line` (share price
history with event markers and reference lines), `columns` (stacked or clustered, with data labels), `ring` (donut
with a centre label) and `timeline` (deal chronology).

They are panel kinds of a v2 `tables` slide, so they share panel rows and side columns with tables, grids and bullets.
Each chart is one group of native DrawingML shapes: bars are rectangles, slices are block arcs, series are freeform
paths, labels are text boxes. A banker can move, recolour and retype every element, but not "Edit Data" as in a
native c:chart. That is the trade-off: a c:chart part hands label placement to PowerPoint, so the renderer could no
longer promise that labels fit and never collide, and it needs chart parts in the package writer. Here every label
box is known; a chart that cannot be drawn without a collision raises ValueError, like any panel that does not fit.

`check(panel)` validates a chart panel for spec.check: shapes, bare numbers as strings (so the receipt rule sees
them), bridge and stacked totals that add up, ring shares that sum to 100%.
"""
import math
import re

from . import render_pptx as rp

KINDS = ("bridge", "line", "columns", "ring", "timeline", "cards", "combo", "hbars", "scatter")
IN = rp.EMU_IN


def value(v):
    """A spec number as a float ("$1,234.5", "62%", "(27)", "-0.12"); None for "n.a." and other text."""
    s = str(v).strip().replace("\u2212", "-")
    neg = s.startswith("(") and s.endswith(")")
    try:
        f = float(re.sub(r"[$,%x×()\s]", "", s))
    except ValueError:
        return None
    return -abs(f) if neg else f


def _fmt(fmt, default):
    f = rp._numfmt(fmt or default)
    return lambda v: f"({f(abs(v))})" if v < 0 else f(v)


def _palette():
    t = rp.THEME
    return list(dict.fromkeys([f[0] for f in rp._families()] + [t["primary"], t["accent"], t["primary_mid"],
                                                                 t["accent_light"], t["grey"], t["grey_light"]]))


def _ink(fill):
    """White text on a dark fill, body text on a light one."""
    r, g, b = (int(fill[i:i + 2], 16) for i in (0, 2, 4))
    return rp.THEME["white"] if 0.299 * r + 0.587 * g + 0.114 * b < 150 else rp.THEME["text"]


def _clash(boxes):
    """boxes: [(name, x, y, w, h)]; raises on the first pair that overlaps."""
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a[1] < b[1] + b[3] and b[1] < a[1] + a[3] and a[2] < b[2] + b[4] and b[2] < a[2] + a[4]:
                raise ValueError(f"labels collide: {a[0]!r} and {b[0]!r}")


def _label(s, boxes, name, cx, y, txt, pt, color=None, bold=True, fill=None):
    """A one-line label centred on cx, recorded for the collision check; `fill` knocks out a line behind it."""
    w = rp.text_w(txt, pt, bold) + 0.02 * IN
    h = pt * rp.LINE * rp.PT
    rp.text(s, name, cx - w / 2, y, w, h, [txt], pt, color, bold=bold, algn="ctr", fill=fill)
    boxes.append((name, cx - w / 2, y, w, h))
    return w


def _ring_mark(s, name, cx, y, w, h):
    """An emphasis ellipse round a label (Morgan Stanley's and J.P. Morgan's circled figures)."""
    rp.shape(s, name, cx - w / 2 - 0.07 * IN, y - 0.015 * IN, w + 0.14 * IN, h + 0.03 * IN, prst="ellipse",
             line=rp._ln(rp._line_style(True)[0], 1.25))


def _arrow_line(s, name, x, y1, y2, color, head):
    """A vertical connector from y1 to y2 with an arrowhead at y2."""
    end = '<a:tailEnd type="triangle" w="sm" len="sm"/>' if y2 > y1 else '<a:headEnd type="triangle" w="sm" len="sm"/>'
    s.add(f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="{s._id()}" name="{rp._attr(name)}"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr>'
          f'<p:spPr>{rp._xfrm(x, min(y1, y2), 0, abs(y2 - y1))}<a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
          f'<a:ln w="{round(0.75 * rp.PT)}">{rp._fill(color)}{end if head else ""}</a:ln></p:spPr></p:cxnSp>')


def _seg(s, name, x1, y1, x2, y2, color, pt=0.5):
    """A straight line from (x1, y1) to (x2, y2); unlike render_pptx.line it keeps the diagonal's direction."""
    flip = (' flipH="1"' if x2 < x1 else "") + (' flipV="1"' if y2 < y1 else "")
    s.add(f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="{s._id()}" name="{rp._attr(name)}"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr>'
          f'<p:spPr>{rp._xfrm(min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1)).replace("<a:xfrm>", f"<a:xfrm{flip}>")}'
          f'<a:prstGeom prst="line"><a:avLst/></a:prstGeom>{rp._ln(color, pt)}</p:spPr></p:cxnSp>')


def _path(s, name, pts, color, pt=1.5, fill=None, base=None):
    """A freeform polyline through pts (EMU); with `fill` and `base`, closed down to y=base as an area."""
    x0, y0 = min(p[0] for p in pts), min([p[1] for p in pts] + ([base] if base is not None else []))
    x1, y1 = max(p[0] for p in pts), max([p[1] for p in pts] + ([base] if base is not None else []))
    w, h = max(round(x1 - x0), 1), max(round(y1 - y0), 1)
    pt_ = lambda x, y: f'<a:pt x="{round(x - x0)}" y="{round(y - y0)}"/>'
    body = f"<a:moveTo>{pt_(*pts[0])}</a:moveTo>" + "".join(f"<a:lnTo>{pt_(*p)}</a:lnTo>" for p in pts[1:])
    if fill:
        body = (f"<a:moveTo>{pt_(pts[0][0], base)}</a:moveTo><a:lnTo>{pt_(*pts[0])}</a:lnTo>"
                + "".join(f"<a:lnTo>{pt_(*p)}</a:lnTo>" for p in pts[1:]) + f"<a:lnTo>{pt_(pts[-1][0], base)}</a:lnTo><a:close/>")
    s.add(f'<p:sp><p:nvSpPr><p:cNvPr id="{s._id()}" name="{rp._attr(name)}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>'
          f'{rp._xfrm(x0, y0, w, h)}<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/>'
          f'<a:pathLst><a:path w="{w}" h="{h}"{"" if fill else " fill=\"none\""}>{body}</a:path></a:pathLst></a:custGeom>'
          f'{rp._fill(fill)}{rp._ln(None if fill else color, pt)}</p:spPr></p:sp>')


def _cats(labels, slot, pt, most=3):
    out = [rp._wrap(str(c), pt, slot - 0.06 * IN) for c in labels]
    return out if all(out) and max(len(o) for o in out) <= most else None


def _legend(s, items, x, y, w, pt, draw=True):
    """A row of swatches and names, wrapping; returns its height. items: [(name, colour, "box" | "line")]."""
    lh, sw = pt * rp.LINE * rp.PT, 0.14 * IN
    cx, cy = x, y
    for name, c, kind in items:
        iw = sw + 0.06 * IN + rp.text_w(name, pt) + 0.25 * IN
        if cx + iw > x + w and cx > x:
            cx, cy = x, cy + lh + 0.04 * IN
        if draw:
            if kind == "line":
                rp.line(s, f"Legend line: {name}", cx, cy + lh / 2, cx + sw, cy + lh / 2, c, 2)
            else:
                rp.shape(s, f"Legend swatch: {name}", cx, cy + (lh - sw) / 2, sw, sw, fill=c)
            rp.text(s, f"Legend: {name}", cx + sw + 0.06 * IN, cy, iw - sw - 0.06 * IN, lh, [name], pt)
        cx += iw
    return cy + lh - y + 0.08 * IN


def draw(s, p, x, y, w, h):
    """Draws chart panel `p` into the box as one group, at the largest body size that fits without collisions."""
    if "aligned_rows" in p:
        _validate_rows(p)
    fn = {"bridge": _bridge, "line": _line, "columns": _columns, "ring": _ring, "timeline": _timeline,
          "cards": _cards, "combo": _combo, "hbars": _hbars, "scatter": _scatter}[p["kind"]]
    err = None
    for pt in [rp.BODY_PT - k * 0.5 for k in range(max(int((rp.BODY_PT - rp.BODY_FLOOR) * 2), 0) + 1)]:
        t = s.trial()
        try:
            fn(t, p, x, y, w, h, pt)
        except ValueError as e:
            err = e
            continue
        s.n = t.n
        s.add(f'<p:grpSp><p:nvGrpSpPr><p:cNvPr id="{s._id()}" name="{rp._attr(p["kind"].title() + ": " + (p.get("title") or ""))}"/>'
              f'<p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="{round(x)}" y="{round(y)}"/>'
              f'<a:ext cx="{round(w)}" cy="{round(h)}"/><a:chOff x="{round(x)}" y="{round(y)}"/>'
              f'<a:chExt cx="{round(w)}" cy="{round(h)}"/></a:xfrm></p:grpSpPr>{"".join(t.parts)}</p:grpSp>')
        return
    raise ValueError(f"{p['kind']} {p.get('title')!r} does not fit: {err}")


# --- bridge ---------------------------------------------------------------------------------------------------

def _bridge_ends(steps):
    ends, cur = [], 0.0
    for st in steps:
        v = value(st.get("value"))
        if v is None:
            raise ValueError(f"bridge step {st.get('label')!r} needs a number")
        a, b = (0.0, v) if st.get("total") else (cur, cur + v)
        cur = b
        ends.append((a, b))
    return ends


def _bridge(s, p, x, y, w, h, pt):
    """Waterfall (Morgan Stanley SOTP p11): totals rise from the axis, steps float from the running total, a
    connector joins each bar's end to the next bar's start; values above (decreases below when there is room);
    optional dashed `brackets` naming runs of bars; `emphasis` circles a value."""
    t, steps = rp.THEME, p["steps"]
    ends = _bridge_ends(steps)
    if min(min(e) for e in ends) < 0:
        raise ValueError("a bridge that crosses zero cannot be drawn")
    top_v = max(max(e) for e in ends)
    if top_v <= 0:
        raise ValueError("a bridge needs a positive total")
    f = _fmt(p.get("format"), "0")
    up = next(c for c in _palette() if c != t["primary"])
    lh, n = pt * rp.LINE * rp.PT, len(steps)
    slot = w / n
    bw = 0.62 * slot
    labs = [f(value(st["value"])) for st in steps]
    cats = _cats([st["label"] for st in steps], slot, pt)
    if not cats or any(rp.text_w(lb, pt, True) > slot - 0.04 * IN for lb in labs):
        raise ValueError("bridge labels are wider than their columns")
    brackets = p.get("brackets") or []
    bl = [rp._wrap(b["label"], pt, (b["to"] - b["from"] + 1) * slot - 0.25 * IN, True) for b in brackets]
    if not all(bl):
        raise ValueError("a bridge bracket label does not fit over its bars")
    band = max(len(b) for b in bl) * lh + 0.2 * IN if bl else 0
    base = y + h - max(len(c) for c in cats) * lh - 0.1 * IN
    plot_top = y + band + lh + 0.08 * IN
    if base - plot_top < max(6 * lh, 0.6 * IN):
        raise ValueError("bridge plot is too short")
    k = (base - plot_top) / top_v
    Y = lambda v: base - v * k
    boxes = []
    rp.line(s, "Bridge axis", x, base, x + w, base, t["grey"], 0.75)
    for i, (st, (a, b), lab, cat) in enumerate(zip(steps, ends, labs, cats)):
        lo, hi = min(a, b), max(a, b)
        bx = x + i * slot + (slot - bw) / 2
        down = not st.get("total") and b < a
        fill = t["primary"] if st.get("total") else t["grey"] if down else up
        rp.shape(s, f"Bridge bar: {st['label']}", bx, Y(hi), bw, max((hi - lo) * k, 0.75 * rp.PT), fill=fill)
        ly = Y(hi) - lh - 0.03 * IN
        if down and Y(lo) + 0.06 * IN + lh <= base:
            ly = Y(lo) + 0.03 * IN
        lw = _label(s, boxes, f"Bridge value: {st['label']}", bx + bw / 2, ly, lab, pt, t["text"])
        if st.get("emphasis"):
            _ring_mark(s, f"Bridge emphasis: {st['label']}", bx + bw / 2, ly, lw, lh)
        rp.text(s, f"Bridge label: {st['label']}", x + i * slot + 0.03 * IN, base + 0.06 * IN, slot - 0.06 * IN,
                len(cat) * lh, cat, pt, t["text"], algn="ctr")
        if p.get("connectors", True) and i + 1 < n:
            rp.line(s, f"Bridge connector {i}", bx + bw, Y(b), bx + slot, Y(b), t["grey"], 0.75)
    for j, (br, lines) in enumerate(zip(brackets, bl)):
        c = t["primary"] if steps[br["from"]].get("total") else up
        bx0, bx1 = x + br["from"] * slot + 0.05 * IN, x + (br["to"] + 1) * slot - 0.05 * IN
        rp.shape(s, f"Bridge bracket: {br['label']}", bx0, y, bx1 - bx0, band - 0.1 * IN, prst="roundRect",
                 line=rp._ln(c, 1.25, "dash"), anchor="ctr",
                 paras=[rp._p([rp._run(ln, pt, c, True)], "ctr", pt) for ln in lines])
    _clash(boxes)


# --- columns --------------------------------------------------------------------------------------------------

_ROW_VALUE = re.compile(r"(?P<paren>\()?[-−+]?\$?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?[%x×]?(?(paren)\))")


def _line_start(ref, cats):
    if "from_category" not in ref:
        return 0
    first = ref["from_category"]
    if not isinstance(first, str) or not first.strip() or cats.count(first) != 1:
        raise ValueError("from_category must identify one column")
    return cats.index(first)


def _validate_rows(p):
    rows, cats = p["aligned_rows"], p.get("categories")
    if p.get("row_position", "below") not in ("above", "below"):
        raise ValueError("row_position must be above or below")
    if p.get("kind") != "columns" or p.get("range") or not isinstance(rows, list) or not rows:
        raise ValueError("aligned_rows requires a nonempty list on ordinary columns")
    if (not isinstance(cats, list) or not cats or not all(isinstance(c, str) and c.strip() for c in cats)
            or len(set(cats)) != len(cats)):
        raise ValueError("aligned_rows requires distinct category names")
    labels = set()
    for row in rows:
        label = row.get("label") if isinstance(row, dict) else None
        if not isinstance(label, str) or not label.strip() or label in labels or not label.isprintable():
            raise ValueError("aligned_rows requires distinct single-line labels")
        labels.add(label)
        values = row.get("values")
        if not isinstance(values, dict) or values.keys() != set(cats):
            raise ValueError("aligned_rows needs exactly one value keyed by each category")
        if not all(isinstance(v, str) and v.isprintable() and (_ROW_VALUE.fullmatch(v) or _NA.fullmatch(v))
                   for v in values.values()):
            raise ValueError("aligned_rows values must be numeric strings or explicit missing values")


def _aligned_rows(s, rows, cats, x, y, w, h, pt, lh, above):
    """Reserve a stub before the plot. Reference labels have already been deducted."""
    stub = max(rp.text_w(row["label"], pt, False) for row in rows) + .12 * IN
    slot = (w - stub) / len(cats)
    pitch = lh + .05 * IN
    height = pitch * len(rows)
    if height >= h or any(rp.text_w(v, pt, False) + .06 * IN > slot
                          for row in rows for v in row["values"].values()):
        raise ValueError("aligned rows do not fit")
    for j, row in enumerate(rows):
        top = (y if above else y + h - height) + j * pitch
        label = row["label"]
        rp.line(s, "Detail rule", x, top, x + w, top, rp.THEME["grey"], .4)
        rp.text(s, "Detail label: " + label, x, top + .025 * IN, stub, lh, [label], pt, rp.THEME["text"])
        for i, cat in enumerate(cats):
            rp.text(s, f"Column detail: {label} / {cat}", x + stub + i * slot, top + .025 * IN,
                    slot, lh, [row["values"][cat]], pt, rp.THEME["text"], algn="ctr")
    return x + stub, y + (height if above else 0), w - stub, h - height


def _columns(s, p, x, y, w, h, pt):
    """Stacked or clustered columns with data labels (Morgan Stanley management plan p8): one colour per series, a
    legend for two or more series, values above clustered bars or inside stacked segments, optional `totals` (strings,
    so each is a checked number) above each stack. A series with `"labels": false` is drawn without values.
    Opt-in (wave 4 V): `"verbatim": true` prints each value exactly as written in the spec ("$2,991", "9.6x");
    `lines` [{"label", "value"}] are dashed reference lines (a peer median) labelled right of the plot, drawn behind
    the bars, with value labels knocked out over them."""
    if p.get("range"):
        return _range_columns(s, p, x, y, w, h, pt)
    t, cats, series = rp.THEME, p["categories"], p["series"]
    stacked = bool(p.get("stacked"))
    f = _fmt(p.get("format"), "0")
    vals = [[value(v) for v in sr["values"]] for sr in series]
    if any(v is not None and v < 0 for vs in vals for v in vs) or (stacked and any(v is None for vs in vals for v in vs)):
        raise ValueError("columns take non-negative values (n.a. only when clustered)")
    pal = _palette()
    colour = [pal[i % len(pal)] for i in range(len(series))]
    lh, nc, ns = pt * rp.LINE * rp.PT, len(cats), len(series)
    refs = [(r["label"], value(r["value"]), r["value"].strip()) for r in p.get("lines") or []]
    if refs:  # line labels sit in a column right of the plot
        rw = max(rp.text_w(f"{a}: {c}", pt, True) for a, _, c in refs) + 0.12 * IN
        if rw > 0.4 * w:
            raise ValueError("reference line labels are too wide")
        w -= rw
    if p.get("aligned_rows"):
        x, y, w, h = _aligned_rows(s, p["aligned_rows"], cats, x, y, w, h, pt, lh, p.get("row_position") == "above")
    slot = w / nc
    gw = (0.6 if stacked else 0.8) * slot
    bw = gw if stacked else gw / ns
    cl = _cats(cats, slot, pt, 2)
    if not cl:
        raise ValueError("column categories do not fit")
    items = [(sr["name"], c, "box") for sr, c in zip(series, colour)]
    leg_h = _legend(s, items, x, y, w, pt, draw=False) if ns > 1 else 0
    tops = [sum(vs[i] for vs in vals) if stacked else max([vs[i] or 0 for vs in vals]) for i in range(nc)]
    tops = tops + [v for _, v, _ in refs]
    if max(tops) <= 0:
        raise ValueError("columns need a positive value")
    base = y + h - max(len(c) for c in cl) * lh - 0.1 * IN
    plot_top = y + leg_h + lh + 0.08 * IN
    if base - plot_top < max(5 * lh, 0.5 * IN):
        raise ValueError("column plot is too short")
    k = (base - plot_top) / max(tops)
    boxes = []
    if ns > 1:
        _legend(s, items, x, y, w, pt)
    rp.line(s, "Columns axis", x, base, x + w, base, t["grey"], 0.75)
    for ref, (lab, v, raw) in zip(p.get("lines") or [], refs):
        start = _line_start(ref, cats)
        ly = base - v * k
        rp.line(s, f"Columns line: {lab}", x + start * slot, ly, x + w, ly, t["grey_dark"], 1, "dash")
        txt = f"{lab}: {raw}"
        lw_ = rp.text_w(txt, pt, True) + 0.02 * IN
        rp.text(s, f"Columns line label: {lab}", x + w + 0.08 * IN, ly - lh / 2, lw_, lh, [txt], pt, t["grey_dark"],
                bold=True)
        boxes.append((f"line label {lab}", x + w + 0.08 * IN, ly - lh / 2, lw_, lh))
    knock = t["white"] if refs else None
    totals = p.get("totals") or []
    for i in range(nc):
        gx = x + i * slot + (slot - gw) / 2
        cum = 0.0
        for j, (sr, vs) in enumerate(zip(series, vals)):
            v = vs[i]
            if v is None:
                continue
            bx = gx if stacked else gx + j * bw
            y1 = base - (cum + v) * k
            bh = v * k
            rp.shape(s, f"Column: {sr['name']} {cats[i]}", bx, y1, bw - (0 if stacked else 0.01 * IN), bh, fill=colour[j])
            if sr.get("labels", True):
                lab = sr["values"][i].strip() if p.get("verbatim") else f(v)
                if stacked:
                    if bh < lh or rp.text_w(lab, pt, True) > bw:
                        raise ValueError(f"segment {sr['name']} {cats[i]} is too small for its label")
                    _label(s, boxes, f"Column value: {sr['name']} {cats[i]}", bx + bw / 2, y1 + (bh - lh) / 2, lab, pt,
                           _ink(colour[j]))
                else:
                    # Use empty space above shorter neighbours, never print across a taller bar.
                    half = rp.text_w(lab, pt, True) / 2
                    left, right = max(bx - bw / 2, x + i * slot), min(bx + 1.5 * bw, x + (i + 1) * slot)
                    if j and (vals[j - 1][i] or 0) > v:
                        left = bx
                    if j + 1 < ns and (vals[j + 1][i] or 0) > v:
                        right = bx + bw
                    if right - left < 2 * half:
                        raise ValueError(f"label {lab} is too wide for {cats[i]}")
                    centre = min(max(bx + bw / 2, left + half), right - half)
                    _label(s, boxes, f"Column value: {sr['name']} {cats[i]}", centre, y1 - lh - 0.03 * IN, lab, pt,
                           fill=knock)
            if stacked:
                cum += v
        if stacked and i < len(totals) and value(totals[i]) is not None:
            _label(s, boxes, f"Column total: {cats[i]}", gx + gw / 2, base - cum * k - lh - 0.03 * IN,
                   totals[i].strip() if p.get("verbatim") else f(value(totals[i])), pt)
        rp.text(s, f"Column category: {cats[i]}", x + i * slot + 0.03 * IN, base + 0.06 * IN, slot - 0.06 * IN,
                len(cl[i]) * lh, cl[i], pt, t["text"], bold=True, algn="ctr")
    _clash(boxes)


def _range_columns(s, p, x, y, w, h, pt):
    """Opt-in (HOR-r2): a vertical football field (J.P. Morgan img005). One floating column per category from its low
    (series 0) to its high (series 1), coloured per category, under a header pill with the category and its `basis`;
    the high printed over the column, the low under it; `markers` [[{label, value}]] per category as diamonds, keyed
    at the left when a column has three or fewer, else labelled beside the diamond on alternating sides; reference
    `lines` horizontal and dashed across the plot, labelled at their left end. No axis, ticks or gridlines: every
    number printed is a value from the panel. The scale runs over the data, not over a spec axis."""
    t, cats = rp.THEME, p["categories"]
    f = _fmt(p.get("format"), "0.00")
    lows, highs = ([value(v) for v in sr["values"]] for sr in p["series"][:2])
    marks = p.get("markers") or [[] for _ in cats]
    refs = [(r, value(r["value"])) for r in p.get("lines") or []]
    pal = _palette()
    colour = [pal[i % len(pal)] for i in range(len(cats))]
    lh, nc = pt * rp.LINE * rp.PT, len(cats)
    keyed = [i for i, m in enumerate(marks) if 0 < len(m) <= 3]
    key = [(m["label"], f(value(m["value"])), c) for i in keyed for m, c in zip(marks[i], (t["text"], t["grey"], t["grey_light"]))]
    dia = 0.09 * IN
    gut = max([rp.text_w(f"{r['label']}:", pt, True) for r, _ in refs]
              + [dia + 0.05 * IN + rp.text_w(f"{a}: {b}", pt) for a, b, _ in key] + [0]) + 0.1 * IN
    if gut > 0.3 * w:
        raise ValueError("range labels are too wide")
    px, pw = x + gut, w - gut
    slot = pw / nc
    heads = [rp._wrap(c, pt, slot - 0.16 * IN, True) for c in cats]
    basis = [rp._wrap(b, pt, slot - 0.1 * IN) for b in (p.get("basis") or [""] * nc)]
    if not all(heads) or max(len(hd) for hd in heads) > 3 or not all(basis) or max(len(b) for b in basis) > 2:
        raise ValueError("range column headers do not fit")
    hh = max(len(hd) for hd in heads) * lh + 0.08 * IN
    bh = max(len(b) for b in basis) * lh if any(p.get("basis") or []) else 0
    top = y + hh + bh + 0.08 * IN + lh + 0.1 * IN           # room for the high label (and a diamond) at the top
    base = y + h - lh - 0.12 * IN
    vals = [v for v in lows + highs + [value(m["value"]) for ms in marks for m in ms] + [v for _, v in refs] if v is not None]
    lo, hi = min(vals), max(vals)
    if hi <= lo or base - top < 6 * lh:
        raise ValueError("range plot is too short")
    Y = lambda v: base - (v - lo) / (hi - lo) * (base - top)
    boxes = []
    for i, c in enumerate(cats):
        sx = px + i * slot
        rp.shape(s, f"Range header: {c}", sx + 0.04 * IN, y, slot - 0.08 * IN, hh, fill=colour[i],
                 paras=[rp._p([rp._run(ln_, pt, _ink(colour[i]), True)], "ctr", pt) for ln_ in heads[i]], anchor="ctr")
        if bh:
            rp.text(s, f"Range basis: {c}", sx + 0.04 * IN, y + hh + 0.03 * IN, slot - 0.08 * IN, bh, basis[i], pt,
                    colour[i], algn="ctr")
    for r, v in refs:  # behind the columns
        color, lpt, dash = rp._line_style(r.get("emphasis"))
        ly = Y(v)
        rp.line(s, f"Range line: {r['label']}", px, ly, x + w, ly, color, lpt, dash or "dash")
        rp.text(s, f"Range line label: {r['label']}", x, ly - lh, gut - 0.08 * IN, 2 * lh,
                [f"{r['label']}:", f(v)], pt, color, bold=True, algn="r", fill=t["white"])
        boxes.append((f"line {r['label']}", x, ly - lh, gut - 0.08 * IN, 2 * lh))
    bw = float(p.get("width") or 0.6) * slot
    for i, c in enumerate(cats):
        cx = px + (i + 0.5) * slot
        if lows[i] is None or highs[i] is None:
            continue
        y1, y0 = Y(highs[i]), Y(lows[i])
        rp.shape(s, f"Range column: {c}", cx - bw / 2, y1, bw, max(y0 - y1, 0.02 * IN), fill=colour[i])
        mys = [Y(value(m["value"])) for m in marks[i]]
        up, dn = min([y1] + [m - dia / 2 for m in mys]), max([y0] + [m + dia / 2 for m in mys])  # clear of diamonds
        for nm, yy, v in (("high", up - lh - 0.02 * IN, highs[i]), ("low", dn + 0.02 * IN, lows[i])):
            _label(s, boxes, f"Range {nm}: {c}", cx, yy, f(v), pt)
        side = 1
        for j, m in enumerate(sorted(marks[i], key=lambda m: -value(m["value"]))):
            my = Y(value(m["value"]))
            fill = (t["text"], t["grey"], t["grey_light"])[marks[i].index(m)] if i in keyed else colour[i]
            rp.shape(s, f"Range marker: {c} {m['label']}", cx - dia / 2, my - dia / 2, dia, dia, fill=fill,
                     line=rp._ln(t["white"], 0.5), prst="diamond")
            if i in keyed:
                continue
            txt = [m["label"], f(value(m["value"]))]
            mw = max(rp.text_w(a, pt) for a in txt) + 0.02 * IN
            mx = cx + bw / 2 + 0.04 * IN if side > 0 else cx - bw / 2 - 0.04 * IN - mw
            rp.text(s, f"Range marker label: {m['label']}", mx, my - lh, mw, 2 * lh, txt, pt, colour[i],
                    algn="l" if side > 0 else "r")
            boxes.append((f"marker {m['label']}", mx, my - lh, mw, 2 * lh))
            side = -side
    ky = top
    for a, b, c in key:  # the key sits in the gutter, over the plot's first lines
        rp.shape(s, f"Range key marker: {a}", x, ky + (lh - dia) / 2, dia, dia, fill=c, prst="diamond")
        kw = rp.text_w(f"{a}: {b}", pt) + 0.02 * IN
        rp.text(s, f"Range key: {a}", x + dia + 0.05 * IN, ky, kw, lh, [f"{a}: {b}"], pt, t["text"])
        boxes.append((f"key {a}", x + dia + 0.05 * IN, ky, kw, lh))
        ky += lh + 0.02 * IN
    _clash(boxes)


# --- cards (opt-in, wave 4 V) --------------------------------------------------------------------------------

def _cards(s, p, x, y, w, h, pt):
    """Key terms as a grid of cards (rows [{"cells": [label, value]}], `per_row` 2 or 3, else the most that fit): a
    tinted card per term, its label in the house's primary colour over the value, wrapped; a "highlight" row is a
    primary card with white text. Rows of cards share spare height up to half their own; a short last row widens its
    cards to the edge."""
    t, rows = rp.THEME, p["rows"]
    gap, pad, lh = 0.12 * IN, 0.08 * IN, pt * rp.LINE * rp.PT
    for per in [p["per_row"]] if p.get("per_row") else (3, 2):
        grid = [rows[i:i + per] for i in range(0, len(rows), per)]
        cell = []
        for g in grid:
            cw = (w - gap * (len(g) - 1)) / len(g)
            cell.append([(rp._wrap(r["cells"][0], pt, cw - 2 * pad, True), rp._wrap(r["cells"][1], pt, cw - 2 * pad), cw)
                         for r in g])
        if not all(a and b for c in cell for a, b, _ in c):
            continue
        need = [max(len(a) + len(b) for a, b, _ in c) * lh + 2 * pad + 0.04 * IN for c in cell]
        if sum(need) + gap * (len(grid) - 1) <= h:
            break
    else:
        raise ValueError("cards do not fit")
    # rows share spare height, but a card grows by at most half its text: a tall tinted box with little in it is the
    # sparse page the strict rules must still see as empty (wave 4 V amendment V1)
    extra = min((h - sum(need) - gap * (len(grid) - 1)) / len(grid), 0.5 * min(need))
    cy = y
    for g, c, n in zip(grid, cell, need):
        rh, cx = n + extra, x
        for r, (a, b, cw) in zip(g, c):
            key = r.get("style") == "highlight"
            fill, ink = (t["primary"], t["white"]) if key else (t["tint"], t["text"])
            rp.shape(s, f"Card: {r['cells'][0]}", cx, cy, cw, rh, fill=fill)
            rp.text(s, f"Card label: {r['cells'][0]}", cx + pad, cy + pad, cw - 2 * pad, len(a) * lh, a, pt,
                    t["white"] if key else t["primary"], bold=True)
            rp.text(s, f"Card value: {r['cells'][0]}", cx + pad, cy + pad + len(a) * lh + 0.04 * IN, cw - 2 * pad,
                    len(b) * lh, b, pt, ink)
            cx += cw + gap
        cy += rh + gap


# --- line -----------------------------------------------------------------------------------------------------

def _nice(span):
    raw = span / 5
    mag = 10 ** math.floor(math.log10(raw))
    return next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)


def _direct_error(p):
    if not p.get("direct"):
        return
    series = p.get("series") or []
    if len(p.get("x") or []) != 2 or p.get("events") or p.get("lines") or any(s.get("area") for s in series):
        return "direct labels require two endpoints and no areas, events or reference lines"
    names = [" ".join(s["name"].split()) if isinstance(s.get("name"), str) else "" for s in series]
    if not all(names) or len(set(names)) != len(names):
        return "direct labels require distinct, nonblank series names"
    try:
        fmt = rp._fmt(p.get("format") or "$0.00")
    except ValueError as e:
        return str(e)
    values = {value(v) for s in series for v in (s.get("values") or [])} - {None}
    if len({fmt(v) for v in values}) < len(values):
        return "increase label precision to distinguish endpoint values"


def _line(s, p, x, y, w, h, pt):
    """Share price history (Morgan Stanley p8): one freeform path per series (`area` fills below it), dashed
    reference `lines` (offer, unaffected, VWAP) labelled at the right, and numbered `events` (`at`: index into `x`)
    marked on the first series with their text in a key at the right. Ticks on `x` are thinned so they never touch."""
    t, xs, series = rp.THEME, p["x"], p["series"]
    f = _fmt(p.get("format"), "$0.00")
    vals = [[value(v) for v in sr["values"]] for sr in series]
    if any(v is None for vs in vals for v in vs) or any(len(vs) != len(xs) for vs in vals) or len(xs) < 2:
        raise ValueError("each line series needs one number per x value")
    refs, events = p.get("lines") or [], p.get("events") or []
    allv = [v for vs in vals for v in vs] + [value(r["value"]) for r in refs]
    ax = p.get("axis")
    if problem := _direct_error(p):
        raise ValueError(problem)
    direct = p.get("direct")
    if ax:
        lo, hi, step = float(ax["min"]), float(ax["max"]), float(ax["step"])
    elif direct:
        # An endpoint comparison has no axis ticks. Fit its labelled range, including flat series.
        pad = (max(allv) - min(allv)) * 0.1 or 1
        lo, hi, step = min(allv) - pad, max(allv) + pad, pad
    else:
        step = _nice(max(allv) - min(0, min(allv)))
        lo = 0.0 if min(allv) >= 0 else math.floor(min(allv) / step) * step
        hi = math.ceil(max(allv) * 1.04 / step) * step
    if hi <= lo or step <= 0 or min(allv) < lo or max(allv) > hi:
        raise ValueError("line values lie off the axis")
    pal = _palette()
    colour = [pal[i % len(pal)] for i in range(len(series))]
    lh = pt * rp.LINE * rp.PT
    emph = rp._line_style(True)[0]
    d = 1.45 * lh
    boxes = []
    kw = 0.27 * w if events else 0
    key = []
    if events:
        for n_, ev in enumerate(events, 1):
            wr = rp._wrap(ev["label"], pt, kw - d - 0.08 * IN)
            if not wr:
                raise ValueError(f"event {n_} does not fit the key")
            key.append(wr)
        if sum(max(len(k_) * lh, d) + 0.06 * IN for k_ in key) > h:
            raise ValueError("event key is taller than the chart")
    legend = len(series) > 1 and not direct
    items = [(sr["name"], c, "line") for sr, c in zip(series, colour)]
    leg_h = _legend(s, items, x, y, w - kw, pt, draw=False) if legend else 0
    labelled = direct or any(sr.get("labels") for sr in series)
    ticks = [] if labelled else [lo + i * step for i in range(int(round((hi - lo) / step)) + 1)]  # labelled: no axis
    yw = max([rp.text_w(f(v), pt) for v in ticks] + [0]) + 0.04 * IN
    rlabs = [f"{r['label']}: {f(value(r['value']))}" for r in refs]  # right of the plot, so never on the line
    rw = max([rp.text_w(lb, pt, True) + 0.1 * IN for lb in rlabs] + [0])
    px0, px1 = x + yw + 0.08 * IN, x + w - (kw + 0.25 * IN if events else 0.05 * IN) - rw
    py0, py1 = y + leg_h + 0.5 * lh, y + h - lh - 0.1 * IN
    if direct:
        # Prefer the darker family member for text on a white page.
        dark = {light: shade for light, shade in rp._families()}
        colour = [dark.get(c, c) if _ink(c) == t["text"] else c for c in colour]
        # Put the name and both prices outside the plotted segments.
        px0 = x + max(rp.text_w(sr["name"] + "  " + f(v[0]), pt, True)
                      for sr, v in zip(series, vals)) + 0.11 * IN
        crossing = sorted(range(len(vals)), key=lambda j: vals[j][0]) != sorted(range(len(vals)), key=lambda j: vals[j][1])
        def end_label(sr, v):
            return f(v) + ("  " + sr["name"] if crossing else "")
        px1 = x + w - max(rp.text_w(end_label(sr, v[1]), pt, True)
                          for sr, v in zip(series, vals)) - 0.11 * IN
        py1 -= 0.5 * lh
    if py1 - py0 < max(6 * lh, 0.8 * IN) or px1 - px0 < 1.5 * IN:
        raise ValueError("line plot is too small")
    X = lambda i: px0 + (px1 - px0) * i / (len(xs) - 1)
    Y = lambda v: py1 - (py1 - py0) * (v - lo) / (hi - lo)
    if legend:
        _legend(s, items, x, y, w - kw, pt)
    for v in ticks:
        rp.text(s, f"Line tick: {f(v)}", x, Y(v) - lh / 2, yw, lh, [f(v)], pt, t["grey_dark"], algn="r")
    rp.line(s, "Line axis", px0, py1, px1, py1, t["grey"], 0.75)
    if lo < 0 < hi:
        rp.line(s, "Line zero", px0, Y(0), px1, Y(0), t["grey_dark"], 0.75)
    tw = max(rp.text_w(str(c), pt) for c in xs) + 0.12 * IN
    # Clamping an endpoint into the panel can move it onto its nearest tick.
    # Reserve both endpoint labels before fitting the intermediate dates.
    first, last = max(px0, x + tw / 2), min(px1, x + w - tw / 2)
    if last - first < tw:
        raise ValueError("line endpoint labels do not fit")
    previous = first
    for i in range(len(xs)):
        cx = min(max(X(i), first), last)
        if 0 < i < len(xs) - 1 and (cx - previous < tw or last - cx < tw):
            continue
        previous = cx
        rp.text(s, f"Line x: {xs[i]}", cx - tw / 2, py1 + 0.06 * IN, tw, lh, [str(xs[i])], pt, t["grey_dark"], algn="ctr")
    pts = [[(X(i), Y(v)) for i, v in enumerate(vs)] for vs in vals]
    for sr, c, ps in zip(series, colour, pts):
        if sr.get("area"):
            _path(s, f"Line area: {sr['name']}", ps, c, fill=rp.THEME["accent_light"] if c == colour[0] else c, base=py1)
        _path(s, f"Line: {sr['name']}", ps, c, 1.5)
    # every 0.02 in along each series, the zero line and the reference lines: labels and markers keep off them
    flat = [(px0, Y(0)), (px1, Y(0))] if lo < 0 < hi else []
    segs = [(a, b) for ps in pts for a, b in zip(ps, ps[1:])] + ([tuple(flat)] if flat else []) + [
        ((px0, Y(value(r["value"]))), (px1, Y(value(r["value"])))) for r in refs]
    dense = [(a[0] + (b[0] - a[0]) * u / n, a[1] + (b[1] - a[1]) * u / n) for a, b in segs
             for n in [max(4, int(math.hypot(b[0] - a[0], b[1] - a[1]) / (0.02 * IN)))] for u in range(n + 1)]
    hits = lambda bx, by, bw, bh: any(bx <= px <= bx + bw and by <= py <= by + bh for px, py in dense)
    for sr, c, ps, vs in zip(series, colour, pts, vals):
        if not direct and not sr.get("labels"):
            continue
        for i, ((qx, qy), v) in enumerate(zip(ps, vs)):  # a dot and its value, above the point or else below
            rp.shape(s, f"Line point: {sr['name']} {i}", qx - 0.03 * IN, qy - 0.03 * IN, 0.06 * IN, 0.06 * IN, fill=c,
                     prst="ellipse")
            lab = f(v)
            if direct:
                lab = end_label(sr, v) if i else sr["name"] + "  " + lab
                shift = rp.text_w(lab, pt, True) / 2 + 0.09 * IN
                _label(s, boxes, f"Line value: {sr['name']} {i}", qx + (shift if i else -shift),
                       qy - lh / 2, lab, pt, c)
                continue
            lw = rp.text_w(lab, pt) + 0.02 * IN
            spots = [(min(max(qx + dx, x), px1 - lw), qy - lh - lift if up else qy + lift)
                     for lift in (0.05 * IN, 0.14 * IN, 0.24 * IN) for dx in (-lw / 2, -lw - 0.03 * IN, 0.03 * IN)
                     for up in (True, False)]  # nearest first: centred, then left, then right; above, then below
            lx, ly = next(((a, b) for a, b in spots if py0 - lh <= b <= py1 - lh and not hits(a, b, lw, lh) and not
                           any(q[1] < a + lw and a < q[1] + q[3] and q[2] < b + lh and b < q[2] + q[4] for q in boxes)),
                          (None, None))
            if lx is None:
                raise ValueError(f"point label {lab} of {sr['name']!r} would cover the line")
            rp.text(s, f"Line value: {sr['name']} {i}", lx, ly, lw, lh, [lab], pt, t["text"], algn="ctr")
            boxes.append((f"Line value: {sr['name']} {i}", lx, ly, lw, lh))
    placed = []
    for r, lab in sorted(zip(refs, rlabs), key=lambda z: -value(z[0]["value"])):
        v = value(r["value"])
        color, lpt, dash = rp._line_style(r.get("emphasis"))
        rp.line(s, f"Reference line: {r['label']}", px0, Y(v), px1, Y(v), color, lpt, dash)
        ly = max(Y(v) - lh / 2, placed[-1] + 0.02 * IN if placed else y)  # pushed down off the label above
        placed.append(ly + lh)
        rp.text(s, f"Reference label: {r['label']}", px1 + 0.08 * IN, ly, rw - 0.08 * IN, lh, [lab], pt, color,
                bold=True)
        boxes.append((f"Reference label: {r['label']}", px1 + 0.08 * IN, ly, rw - 0.08 * IN, lh))
    if placed and placed[-1] > py1 + lh:
        raise ValueError("reference labels run below the chart")
    for n_, ev in enumerate(events, 1):
        i = ev["at"]
        px_, my = X(i), Y(vals[0][i])
        mx_ = min(max(px_, px0 + d / 2), px1 - d / 2)  # the badge stays inside the plot, off the tick labels
        free = lambda cy: (py0 - 0.5 * lh <= cy - d / 2 and cy + d / 2 <= py1 and not hits(mx_ - d / 2, cy - d / 2, d, d)
                           and not any(b[1] < mx_ + d / 2 and mx_ - d / 2 < b[1] + b[3] and b[2] < cy + d / 2
                                       and cy - d / 2 < b[2] + b[4] for b in boxes))
        # nearest free place above or below the point, lifted by whole badge heights on a leader when crowded
        cy = next((c for k in range(6) for c in (my - 0.07 * IN - d / 2 - k * (d + 0.05 * IN),
                                                  my + 0.07 * IN + d / 2 + k * (d + 0.05 * IN)) if free(c)), None)
        if cy is None:
            raise ValueError(f"event {n_} marker would cover the line")
        if abs(cy - my) > d or mx_ != px_:
            _seg(s, f"Event leader {n_}", px_, my, mx_, cy + (d / 2 if cy < my else -d / 2), emph)
        rp.shape(s, f"Event point {n_}", px_ - 0.035 * IN, my - 0.035 * IN, 0.07 * IN, 0.07 * IN, fill=emph, prst="diamond")
        rp._badge(s, str(n_), mx_, cy, d, emph)
        boxes.append((f"Event {n_}", mx_ - d / 2, cy - d / 2, d, d))
    ky = y + leg_h
    for n_, wr in enumerate(key, 1):
        kx = x + w - kw
        rp._badge(s, str(n_), kx + d / 2, ky + d / 2, d, emph)
        rp.text(s, f"Event key {n_}", kx + d + 0.08 * IN, ky + (d - lh) / 2 if len(wr) == 1 else ky, kw - d - 0.08 * IN,
                len(wr) * lh, wr, pt)
        ky += max(len(wr) * lh, d) + 0.06 * IN
    if ky > y + h:
        raise ValueError("event key is taller than the chart")
    _clash(boxes)


# --- ring -----------------------------------------------------------------------------------------------------

THICK = 0.2  # ring thickness as a share of the diameter (J.P. Morgan p2)


def _ring(s, p, x, y, w, h, pt):
    """Donut (J.P. Morgan p2, Houlihan Lokey ownership): one block arc per slice clockwise from 12 o'clock, white
    seams, each slice's name and share outside at its angle (pushed apart, with a leader, when crowded), an optional
    `center` {value, label} in the hole; `emphasis` on a slice circles its share."""
    t, sl = rp.THEME, p["slices"]
    f = _fmt(p.get("format"), "0%")
    vals = [value(c["value"]) for c in sl]
    if any(v is None or v < 0 for v in vals) or not sum(vals):
        raise ValueError("ring slices need non-negative numbers")
    pal = _palette()
    lh = pt * rp.LINE * rp.PT
    labs = [(rp._wrap(c["label"], pt, 0.3 * w, True), f(v)) for c, v in zip(sl, vals)]
    if not all(a for a, _ in labs):
        raise ValueError("a ring label is wider than the panel allows")
    lw = max(max(rp.text_w(ln, pt, True) for ln in a + [b]) for a, b in labs) + 0.04 * IN
    D = min(h - 2 * lh, w - 2 * (lw + 0.2 * IN))
    if D < max(10 * lh, 1.0 * IN):
        raise ValueError("ring is too small")
    R, cx, cy = D / 2, x + w / 2, y + h / 2
    total, a0 = sum(vals), 0.0
    sides = {1: [], -1: []}
    for i, (c, v, (nm, vl)) in enumerate(zip(sl, vals, labs)):
        a1 = a0 + 360 * v / total
        if v:
            rp.shape(s, f"Slice: {c['label']}", cx - R, cy - R, D, D, fill=pal[i % len(pal)], prst="blockArc",
                     line=rp._ln(t["white"], 1.5),
                     av=f'<a:gd name="adj1" fmla="val {round((a0 + 270) % 360 * 60000)}"/>'
                        f'<a:gd name="adj2" fmla="val {round((a1 + 270) % 360 * 60000)}"/>'
                        f'<a:gd name="adj3" fmla="val {round(THICK * 100000)}"/>')
        mid = math.radians((a0 + a1) / 2)
        side = 1 if math.sin(mid) >= 0 else -1
        ah = (len(nm) + 1) * lh
        sides[side].append([cy - (R + 0.12 * IN) * math.cos(mid) - ah / 2, ah, i, mid, nm, vl])
        a0 = a1
    boxes = []
    for side, ls in sides.items():
        ls.sort(key=lambda r: r[0])
        for j in range(1, len(ls)):            # push down, then back up from the bottom
            ls[j][0] = max(ls[j][0], ls[j - 1][0] + ls[j - 1][1] + 0.04 * IN)
        if ls and ls[-1][0] + ls[-1][1] > y + h:
            ls[-1][0] = y + h - ls[-1][1]
            for j in range(len(ls) - 2, -1, -1):
                ls[j][0] = min(ls[j][0], ls[j + 1][0] - ls[j][1] - 0.04 * IN)
        if ls and ls[0][0] < y:
            raise ValueError("ring labels do not fit beside the ring")
        for top, ah, i, mid, nm, vl in ls:
            ex, ey = cx + R * math.sin(mid), cy - R * math.cos(mid)
            gx = cx + side * (R * abs(math.sin(mid)) + 0.15 * IN)
            want = cy - (R + 0.12 * IN) * math.cos(mid) - ah / 2
            if abs(top - want) > 0.05 * IN or abs(math.sin(mid)) < 0.35:  # displaced or near the poles: a leader
                gx = cx + side * (R + 0.15 * IN)
                ly = top + ah / 2
                _seg(s, f"Ring leader: {sl[i]['label']}", ex, ey, gx - side * 0.04 * IN, ly, t["grey"])
            lx = gx if side > 0 else gx - lw
            if lx < x or lx + lw > x + w:
                raise ValueError(f"ring label {sl[i]['label']!r} runs off the panel")
            algn = "l" if side > 0 else "r"
            rp.text(s, f"Ring label: {sl[i]['label']}", lx, top, lw, len(nm) * lh, nm, pt, t["text"], bold=True, algn=algn)
            rp.text(s, f"Ring value: {sl[i]['label']}", lx, top + len(nm) * lh, lw, lh, [vl], pt, t["grey_dark"], algn=algn)
            if sl[i].get("emphasis"):
                vw = rp.text_w(vl, pt) + 0.02 * IN
                _ring_mark(s, f"Ring emphasis: {sl[i]['label']}", lx + vw / 2 if side > 0 else lx + lw - vw / 2,
                           top + len(nm) * lh, vw, lh)
            boxes.append((sl[i]["label"], lx, top, lw, ah))
    c = p.get("center")
    if c:
        hole = D * (1 - 2 * THICK) * 0.68
        vpt, vl = rp.fit(c.get("value", ""), hole, 2 * pt * rp.LINE * rp.PT, 2 * pt, pt, bold=True) if c.get("value") else (pt, [])
        cpt, cl = rp.fit(c.get("label", ""), hole, 2 * lh, pt, rp.BODY_FLOOR) if c.get("label") else (pt, [])
        ch = len(vl) * vpt * rp.LINE * rp.PT + len(cl) * cpt * rp.LINE * rp.PT
        if vl:
            rp.text(s, "Ring centre value", cx - hole / 2, cy - ch / 2, hole, len(vl) * vpt * rp.LINE * rp.PT, vl, vpt,
                    t["primary"], bold=True, algn="ctr")
        if cl:
            rp.text(s, "Ring centre label", cx - hole / 2, cy + ch / 2 - len(cl) * cpt * rp.LINE * rp.PT, hole,
                    len(cl) * cpt * rp.LINE * rp.PT, cl, cpt, t["grey_dark"], algn="ctr")
    _clash(boxes)


# --- timeline -------------------------------------------------------------------------------------------------

def _timeline(s, p, x, y, w, h, pt):
    """Deal chronology (Goldman Sachs history p11): an arrow band with each event's date on it, boxed events
    alternating above and below with an arrow to the band; a box holds a bold title and optional square-bullet
    `text` lines; `emphasis` tints a box."""
    t, ev = rp.THEME, p["events"]
    lh, n = pt * rp.LINE * rp.PT, len(ev)
    band_h, conn, pad, ind = 1.5 * lh + 0.06 * IN, 0.22 * IN, 0.06 * IN, 0.13 * IN
    slot = (w - 0.3 * IN) / n
    bw = min(1.5 * slot - 0.1 * IN, 3.2 * IN)
    room = (h - band_h) / 2 - conn
    for e in ev:
        if rp.text_w(e["date"], pt, True) > slot - 0.06 * IN:
            raise ValueError(f"date {e['date']!r} is wider than its slot")
    boxes, plans = [], []
    for i, e in enumerate(ev):
        title = rp._wrap(e["title"], pt, bw - 2 * pad, True)
        items = e.get("text") or []
        items = [items] if isinstance(items, str) else items
        body = [rp._wrap(b, pt, bw - 2 * pad - ind) for b in items]
        if not title or not all(body):
            raise ValueError(f"event {e['title']!r} is too wide for its box")
        bh = (len(title) + sum(len(b) for b in body)) * lh + 2 * pad
        if bh > room:  # each side gets half the panel, so the band can sit in the middle
            raise ValueError(f"event {e['title']!r} is too tall")
        cx = x + (i + 0.5) * slot
        bx = min(max(cx - bw / 2, x), x + w - bw)
        above = e.get("side", "above" if i % 2 == 0 else "below") == "above"
        plans.append([e, cx, bx, 0, bh, above, title, body])
    up = max([q[4] for q in plans if q[5]] + [0])
    down = max([q[4] for q in plans if not q[5]] + [0])
    band_y = y + (h - up - down - band_h - 2 * conn) / 2 + up + conn  # the whole composition centred in the panel
    for q in plans:
        q[3] = band_y - conn - q[4] if q[5] else band_y + band_h + conn
        boxes.append((q[0]["title"], q[2], q[3], bw, q[4]))
    _clash(boxes)
    rp.shape(s, "Timeline band", x, band_y, w, band_h, fill=t["primary"], prst="homePlate")
    for e, cx, bx, by, bh, above, title, body in plans:
        rp.text(s, f"Timeline date: {e['date']}", cx - slot / 2, band_y + (band_h - lh) / 2, slot, lh, [e["date"]], pt,
                t["white"], bold=True, algn="ctr")
        rp.shape(s, f"Timeline box: {e['title']}", bx, by, bw, bh, fill=t["tint"] if e.get("emphasis") else t["white"],
                 line=rp._ln(t["grey_dark"], 0.75))
        ty = by + pad
        rp.text(s, f"Timeline title: {e['title']}", bx + pad, ty, bw - 2 * pad, len(title) * lh, title, pt, t["text"], bold=True)
        ty += len(title) * lh
        for j, b in enumerate(body):
            rp.text(s, f"Timeline bullet mark: {e['title']} {j}", bx + pad, ty, ind, lh, ["\u25aa"], pt, t["primary"])
            rp.text(s, f"Timeline bullet: {e['title']} {j}", bx + pad + ind, ty, bw - 2 * pad - ind, len(b) * lh, b, pt)
            ty += len(b) * lh
        if above:
            _arrow_line(s, f"Timeline connector: {e['title']}", cx, by + bh, band_y, t["grey_dark"], True)
        else:
            _arrow_line(s, f"Timeline connector: {e['title']}", cx, by, band_y + band_h, t["grey_dark"], True)


# --- repertoire (opt-in, AUTO-repertoire): combo, horizontal bars, scatter -------------------------------------
# Every label prints its spec string as written (the source cell); only scatter draws a derived scale, in shapes
# named "Tick ...".

def _known(vals):
    return [v for v in vals if v is not None]


def _combo(s, p, x, y, w, h, pt):
    """Columns for one amount series (`bars`) with a % series (`line`) as a marked line on its own scale in a band
    above them, as banks draw revenue with its growth or EBITDA with its margin. n.a. cells are left out."""
    t, cats, bars, ln = rp.THEME, p["categories"], p["bars"], p["line"]
    bv, lv = [value(v) for v in bars["values"]], [value(v) for v in ln["values"]]
    if any(v is not None and v < 0 for v in bv) or len(_known(bv)) < 2 or len(_known(lv)) < 2:
        raise ValueError("combo needs 2+ non-negative bars and 2+ line points")
    pal = _palette()
    cb, cln = pal[0], pal[1 % len(pal)]
    lh, nc = pt * rp.LINE * rp.PT, len(cats)
    slot = w / nc
    cl = _cats(cats, slot, pt, 2)
    if not cl:
        raise ValueError("combo categories do not fit")
    items = [(bars["name"], cb, "box"), (ln["name"], cln, "line")]
    leg_h = _legend(s, items, x, y, w, pt, draw=False)
    base = y + h - max(len(c) for c in cl) * lh - 0.1 * IN
    top = y + leg_h
    if base - top < 10 * lh:
        raise ValueError("combo plot is too short")
    l_top, l_bot = top + lh + 0.06 * IN, top + 0.3 * (base - top)
    b_top = l_bot + lh + 0.12 * IN
    lo, hi = min(_known(lv)), max(_known(lv))
    Y = lambda v: l_bot - (l_bot - l_top) * ((v - lo) / (hi - lo) if hi > lo else 0.5)
    k = (base - b_top) / (max(_known(bv)) or 1)
    _legend(s, items, x, y, w, pt)
    rp.line(s, "Combo axis", x, base, x + w, base, t["grey"], 0.75)
    boxes, gw = [], 0.6 * slot
    for i in range(nc):
        cx = x + (i + 0.5) * slot
        if bv[i] is not None:
            bh = bv[i] * k
            rp.shape(s, f"Combo bar: {cats[i]}", cx - gw / 2, base - bh, gw, bh, fill=cb)
            _label(s, boxes, f"Combo bar value: {cats[i]}", cx, base - bh - lh - 0.03 * IN, bars["values"][i].strip(), pt)
        rp.text(s, f"Combo category: {cats[i]}", x + i * slot + 0.03 * IN, base + 0.06 * IN, slot - 0.06 * IN,
                len(cl[i]) * lh, cl[i], pt, t["text"], bold=True, algn="ctr")
    run = []
    for i in range(nc + 1):  # one path per run of known points: an n.a. breaks the line
        if i < nc and lv[i] is not None:
            run.append((x + (i + 0.5) * slot, Y(lv[i])))
            continue
        if len(run) >= 2:
            _path(s, f"Combo line: {ln['name']} {len(boxes)}", run, cln, 1.75)
        run = []
    d = 0.08 * IN
    for i in range(nc):
        if lv[i] is None:
            continue
        cx, cy = x + (i + 0.5) * slot, Y(lv[i])
        rp.shape(s, f"Combo point: {cats[i]}", cx - d / 2, cy - d / 2, d, d, fill=cln, prst="ellipse")
        _label(s, boxes, f"Combo line value: {cats[i]}", cx, cy - lh - 0.05 * IN, ln["values"][i].strip(), pt, cln)
    _clash(boxes)


def _hbars(s, p, x, y, w, h, pt):
    """One horizontal bar per entity (peer benchmarking), in the order given, the value printed at the bar's end;
    `lines` [{"label", "value"}] are dashed reference lines (the table's own Median, Mean) labelled above and below
    the plot. A `key` row index list tints those bars in the accent colour."""
    t, cats = rp.THEME, p["categories"]
    vals = [value(v) for v in p["values"]]
    if any(v is None or v < 0 for v in vals):
        raise ValueError("horizontal bars take non-negative values")
    refs = [(r["label"], value(r["value"]), r["value"].strip()) for r in p.get("lines") or []][:2]
    lh, n = pt * rp.LINE * rp.PT, len(cats)
    lab_w = min(max(rp.text_w(str(c), pt) for c in cats) + 0.12 * IN, 0.38 * w)
    wrapped = [rp._wrap(str(c), pt, lab_w - 0.08 * IN) for c in cats]
    if not all(wrapped) or max(len(c) for c in wrapped) > 2:
        raise ValueError("bar labels do not fit")
    head, foot = (lh + 0.06 * IN if refs else 0), (lh + 0.06 * IN if len(refs) > 1 else 0)
    row_h = (h - head - foot) / n
    if row_h < max(len(c) for c in wrapped) * lh + 0.04 * IN:
        raise ValueError("horizontal bars are too tall for the panel")
    vw = max(rp.text_w(v.strip(), pt, True) for v in p["values"]) + 0.1 * IN
    px0, px1 = x + lab_w, x + w - vw
    top_v = max(vals + [v for _, v, _ in refs])
    if px1 - px0 < 1.2 * IN or top_v <= 0:
        raise ValueError("horizontal bar plot is too narrow")
    k = (px1 - px0) / top_v
    bar_h = min(0.62 * row_h, 0.32 * IN)
    boxes = []
    y0, y1 = y + head, y + h - foot
    for j, (lab, v, raw) in enumerate(refs):
        lx = px0 + v * k
        rp.line(s, f"Bars line: {lab}", lx, y0, lx, y1, t["grey_dark"], 1, "dash")
        ly = y if j == 0 else y1 + 0.06 * IN
        txt = f"{lab}: {raw}"
        tw = rp.text_w(txt, pt, True) + 0.02 * IN
        bx = min(max(lx - tw / 2, px0), x + w - tw)
        rp.text(s, f"Bars line label: {lab}", bx, ly, tw, lh, [txt], pt, t["grey_dark"], bold=True, algn="ctr")
        boxes.append((f"line label {lab}", bx, ly, tw, lh))
    rp.line(s, "Bars axis", px0, y0, px0, y1, t["grey"], 0.75)
    key = set(p.get("key") or [])
    for i, (c, v) in enumerate(zip(cats, vals)):
        cy = y0 + (i + 0.5) * row_h
        rp.text(s, f"Bars category: {c}", x, cy - len(wrapped[i]) * lh / 2, lab_w - 0.08 * IN, len(wrapped[i]) * lh,
                wrapped[i], pt, t["text"], algn="r")
        bw = v * k
        rp.shape(s, f"Bar: {c}", px0, cy - bar_h / 2, bw, bar_h, fill=t["accent"] if i in key else t["primary"])
        raw = p["values"][i].strip()
        tw = rp.text_w(raw, pt, True) + 0.02 * IN
        rp.text(s, f"Bar value: {c}", px0 + bw + 0.04 * IN, cy - lh / 2, tw, lh, [raw], pt, t["text"], bold=True,
                fill=t["white"] if refs else None)
        boxes.append((f"value {c}", px0 + bw + 0.04 * IN, cy - lh / 2, tw, lh))
    _clash(boxes)


def _tick_fmt(raws, step):
    """A formatter for derived scale labels, in the cells' own unit (%, x or plain) at the step's precision."""
    unit = "%" if sum("%" in r for r in raws) * 2 > len(raws) else "x" if sum(
        r.lower().rstrip(")").endswith("x") for r in raws) * 2 > len(raws) else ""
    dec = max(0, -math.floor(math.log10(step) + 1e-9)) if step < 1 else (1 if step % 1 else 0)
    return lambda v: (f"({abs(v):.{dec}f}{unit})" if v < 0 else f"{v:.{dec}f}{unit}")


def _scale(vals):
    lo, hi = min(vals), max(vals)
    step = _nice((hi - lo) or abs(hi) or 1)
    lo_, hi_ = math.floor(lo / step) * step, math.ceil(hi / step) * step
    if hi_ - lo_ < step:
        hi_ = lo_ + step
    return lo_, hi_, step


def _scatter(s, p, x, y, w, h, pt):
    """One labelled point per company, x and y from two columns of a comps frame (a multiple against growth or
    margin). Axes carry derived scale labels ("Tick ..." shapes) and the two column names; a `key` index list marks
    those points in the accent colour. Each label is placed right, left, above or below its point, whichever first
    stays inside the plot and clear of every point and label; a label with no clear place refuses the chart."""
    t = rp.THEME
    xs, ys = [value(v) for v in p["x"]["values"]], [value(v) for v in p["y"]["values"]]
    pts = [(i, lab, a, b) for i, (lab, a, b) in enumerate(zip(p["labels"], xs, ys)) if a is not None and b is not None]
    if len(pts) < 4:
        raise ValueError("scatter needs 4+ points with both values")
    lh = pt * rp.LINE * rp.PT
    xlo, xhi, xst = _scale([a for _, _, a, _ in pts])
    ylo, yhi, yst = _scale([b for _, _, _, b in pts])
    fx = _tick_fmt([str(v) for v in p["x"]["values"]], xst)
    fy = _tick_fmt([str(v) for v in p["y"]["values"]], yst)
    yt = [ylo + i * yst for i in range(int(round((yhi - ylo) / yst)) + 1)]
    xt = [xlo + i * xst for i in range(int(round((xhi - xlo) / xst)) + 1)]
    yw = max(rp.text_w(fy(v), pt) for v in yt) + 0.06 * IN
    px0, px1 = x + yw + 0.06 * IN, x + w - 0.1 * IN
    py0, py1 = y + lh + 0.12 * IN, y + h - 2 * lh - 0.16 * IN
    if px1 - px0 < 2 * IN or py1 - py0 < max(8 * lh, 1.2 * IN):
        raise ValueError("scatter plot is too small")
    X = lambda v: px0 + (px1 - px0) * (v - xlo) / (xhi - xlo)
    Y = lambda v: py1 - (py1 - py0) * (v - ylo) / (yhi - ylo)
    rp.text(s, f"Scatter y title: {p['y']['name']}", x, y, w, lh, [p["y"]["name"]], pt, t["grey_dark"], bold=True)
    xtitle = p["x"]["name"]
    rp.text(s, f"Scatter x title: {xtitle}", px0, y + h - lh, px1 - px0, lh, [xtitle], pt, t["grey_dark"], bold=True,
            algn="ctr")
    rp.line(s, "Scatter axis y", px0, py0, px0, py1, t["grey"], 0.75)
    rp.line(s, "Scatter axis x", px0, py1, px1, py1, t["grey"], 0.75)
    if ylo < 0 < yhi:
        rp.line(s, "Scatter zero y", px0, Y(0), px1, Y(0), t["grey_light"], 0.5, "dash")
    if xlo < 0 < xhi:
        rp.line(s, "Scatter zero x", X(0), py0, X(0), py1, t["grey_light"], 0.5, "dash")
    for v in yt:
        rp.text(s, f"Tick y {fy(v)}", x, Y(v) - lh / 2, yw, lh, [fy(v)], pt, t["grey_dark"], algn="r")
    last = -1e18
    for v in xt:
        tw = rp.text_w(fx(v), pt) + 0.04 * IN
        if X(v) - tw / 2 < last + 0.06 * IN:
            continue  # thinned so labels never touch
        rp.text(s, f"Tick x {fx(v)}", X(v) - tw / 2, py1 + 0.04 * IN, tw, lh, [fx(v)], pt, t["grey_dark"], algn="ctr")
        last = X(v) + tw / 2
    d, key = 0.1 * IN, set(p.get("key") or [])
    marks = [(f"point {lab}", X(a) - d / 2, Y(b) - d / 2, d, d) for _, lab, a, b in pts]
    placed = []
    for i, lab, a, b in pts:
        cx, cy = X(a), Y(b)
        tw = rp.text_w(str(lab), pt) + 0.02 * IN
        for lx, ly in ((cx + d, cy - lh / 2), (cx - d - tw, cy - lh / 2), (cx - tw / 2, cy - d / 2 - lh),
                       (cx - tw / 2, cy + d / 2)):
            box = (f"label {lab}", lx, ly, tw, lh)
            inside = px0 < lx and lx + tw < x + w and y + lh < ly and ly + lh < py1
            if inside and not any(o[0] != f"point {lab}" and lx < o[1] + o[3] and o[1] < lx + tw and ly < o[2] + o[4]
                                   and o[2] < ly + lh for o in marks + placed):
                placed.append(box)
                break
        else:
            raise ValueError(f"no clear place for the label {lab!r}")
    for (i, lab, a, b), box in zip(pts, placed):
        rp.shape(s, f"Scatter point: {lab}", X(a) - d / 2, Y(b) - d / 2, d, d,
                 fill=t["accent"] if i in key else t["primary"], prst="ellipse")
        rp.text(s, f"Scatter label: {lab}", box[1], box[2], box[3], lh, [str(lab)], pt,
                t["accent"] if i in key else t["text"], bold=i in key)


# --- spec.check -----------------------------------------------------------------------------------------------

_NA = re.compile(r"(?i)^\s*(n\.?a\.?|n/a|nm)\s*$")
_BARE = re.compile(r"^\(?-?\$?\s?(\d{1,3}(,\d{3})+|\d+)(\.\d+)?\)?\s?(%|x)?$")
# a signed number with its unit, brackets round the whole ("(36.8%)", "($1)"): no footnote marker such as "13.4x (1)"
_SIGNED = re.compile(r"^\(?-?\$?\s?(\d{1,3}(,\d{3})+|\d+)(\.\d+)?\s?(%|x)?\)?$")


def number(v):
    """value(v) for a cell that is only a number (see _SIGNED), else None."""
    return value(v) if isinstance(v, str) and _SIGNED.match(v.strip()) else None


def _decimals(v):
    m = re.search(r"\.(\d+)", str(v))
    return len(m.group(1)) if m else 0


def check(p) -> list[str]:
    """Problems with chart panel `p` (spec v2), before any drawing. Numbers must be strings, so that spec.check's
    receipt rule sees every one; totals must add up to the displayed precision; events must not sit on each other."""
    kind, name = p.get("kind"), p.get("title") or p.get("kind")
    probs = []
    if "aligned_rows" in p:
        try:
            _validate_rows(p)
        except ValueError as exc:
            return [str(exc)]
    bare = lambda v: isinstance(v, str) and bool(_BARE.match(v.strip()))
    if kind == "bridge":
        steps = p.get("steps") or []
        if len(steps) < 2 or any(not st.get("label") or not bare(st.get("value")) for st in steps):
            return [f"bridge {name!r}: needs 2+ steps, each with a label and a number as a string"]
        if not steps[0].get("total") and value(steps[0]["value"]) < 0:
            probs.append(f"bridge {name!r}: the first step cannot fall below zero")
        cur, run = 0.0, 0
        for st in steps:
            v = value(st["value"])
            if st.get("total"):
                tol = 0.5 * 10 ** -_decimals(st["value"]) * (run + 1)  # each step is rounded on its own
                if run and abs(v - cur) > tol + 1e-9:
                    probs.append(f"bridge {name!r}: total {st['label']!r} is {st['value']} but the steps before it "
                                 f"add up to {cur:g}")
                cur, run = v, 0
            else:
                cur, run = cur + v, run + 1
            if cur < 0:
                probs.append(f"bridge {name!r}: the running total falls below zero at {st['label']!r}")
        for br in p.get("brackets") or []:
            if not (br.get("label") and type(br.get("from")) is int and type(br.get("to")) is int
                    and 0 <= br["from"] <= br["to"] < len(steps)):
                probs.append(f"bridge {name!r}: bracket {br.get('label')!r} is outside the steps")
    elif kind == "columns" and p.get("range"):
        cats, series = p.get("categories") or [], p.get("series") or []
        if not cats or len(series) != 2 or any(len(sr.get("values") or []) != len(cats) for sr in series):
            return [f"columns {name!r}: a range needs categories and two series (low, high), one value each"]
        for c, a, b in zip(cats, *(sr["values"] for sr in series)):
            if not (bare(a) and bare(b)) or value(a) > value(b):
                probs.append(f"columns {name!r}: {c!r} needs a low <= high, as numbers in strings")
        ms = p.get("markers")
        if ms is not None and (len(ms) != len(cats) or not all(bare(m.get("value")) and m.get("label") for mm in ms for m in mm)):
            probs.append(f"columns {name!r}: markers need one list per category, each with a label and a number")
    elif kind == "columns":
        cats, series = p.get("categories") or [], p.get("series") or []
        if not cats or not series or any(not sr.get("name") for sr in series):
            return [f"columns {name!r}: needs categories and named series"]
        for sr in series:
            vs = sr.get("values") or []
            if len(vs) != len(cats) or not all(bare(v) or (not p.get("stacked") and bool(_NA.match(str(v)))) for v in vs):
                probs.append(f"columns {name!r}: series {sr['name']!r} needs one number (as a string) per category")
            elif any((value(v) or 0) < 0 for v in vs):
                probs.append(f"columns {name!r}: series {sr['name']!r} has a negative value")
        for r in p.get("lines") or []:
            if not r.get("label") or not bare(r.get("value")) or (value(r["value"]) or 0) < 0:
                probs.append(f"columns {name!r}: reference lines need a label and a non-negative number as a string")
            try:
                _line_start(r, cats)
            except ValueError as exc:
                probs.append(str(exc))
        if p.get("totals") is not None:
            if not p.get("stacked") or len(p["totals"]) != len(cats) or not all(bare(v) for v in p["totals"]):
                probs.append(f"columns {name!r}: totals need a stacked chart and one number per category")
            elif not probs:
                for i, tv in enumerate(p["totals"]):
                    got = sum(value(sr["values"][i]) for sr in series)
                    if abs(value(tv) - got) > 0.5 * 10 ** -_decimals(tv) * len(series) + 1e-9:
                        probs.append(f"columns {name!r}: total {tv} for {cats[i]!r} is not the sum {got:g}")
    elif kind == "line":
        if problem := _direct_error(p):
            probs.append(problem)
        xs, series = p.get("x") or [], p.get("series") or []
        if len(xs) < 2 or not series:
            return [f"line {name!r}: needs 2+ x values and a series"]
        for sr in series:
            if len(sr.get("values") or []) != len(xs) or not all(bare(v) for v in sr["values"]):
                probs.append(f"line {name!r}: series {sr.get('name')!r} needs one number (as a string) per x value")
        for r in p.get("lines") or []:
            if not r.get("label") or not bare(r.get("value")):
                probs.append(f"line {name!r}: reference lines need a label and a number as a string")
        ats = [e.get("at") for e in p.get("events") or []]
        if any(type(a) is not int or not 0 <= a < len(xs) for a in ats) or any(not e.get("label") for e in p.get("events") or []):
            probs.append(f"line {name!r}: each event needs a label and an `at` index into x")
        elif ats != sorted(ats):
            probs.append(f"line {name!r}: events must be in x order")
        elif any(b - a < max(1, len(xs) / 40) for a, b in zip(ats, ats[1:])):
            probs.append(f"line {name!r}: two events are closer than 2.5% of the series; their markers would touch")
    elif kind == "ring":
        sl = p.get("slices") or []
        if len(sl) < 2 or any(not c.get("label") or not bare(c.get("value")) for c in sl):
            return [f"ring {name!r}: needs 2+ slices, each with a label and a number as a string"]
        if any(value(c["value"]) < 0 for c in sl):
            probs.append(f"ring {name!r}: a slice is negative")
        if len(sl) > 10:
            probs.append(f"ring {name!r}: more than 10 slices; group the smallest as Other")
        if "%" in (p.get("format") or "0%") or all("%" in c["value"] for c in sl):
            got, dec = sum(value(c["value"]) for c in sl), max(_decimals(c["value"]) for c in sl)
            if abs(got - 100) > 0.5 * 10 ** -dec * len(sl) + 1e-9:
                probs.append(f"ring {name!r}: shares add up to {got:g}%, not 100%")
    elif kind == "cards":
        rows = p.get("rows") or []
        if not 2 <= len(rows) <= 12 or any(len(r.get("cells") or []) != 2 or not all(str(c).strip() for c in r["cells"])
                                           for r in rows):
            probs.append(f"cards {name!r}: needs 2 to 12 rows, each a label and a value")
        if p.get("per_row") not in (None, 2, 3):
            probs.append(f"cards {name!r}: per_row is 2 or 3")
    elif kind == "timeline":
        ev = p.get("events") or []
        if not 2 <= len(ev) <= 10 or any(not e.get("date") or not e.get("title") for e in ev):
            probs.append(f"timeline {name!r}: needs 2 to 10 events, each with a date and a title")
    elif kind == "combo":
        cats, bars, ln = p.get("categories") or [], p.get("bars") or {}, p.get("line") or {}
        ok = lambda v: isinstance(v, str) and (number(v) is not None or bool(_NA.match(v)))
        for sr in (bars, ln):
            vs = sr.get("values") or []
            if not sr.get("name") or len(vs) != len(cats) or not all(ok(v) for v in vs):
                return [f"combo {name!r}: bars and line each need a name and one number (as a string) per category"]
        if len(cats) < 2 or any((value(v) or 0) < 0 for v in bars["values"]):
            probs.append(f"combo {name!r}: needs 2+ categories and non-negative bars")
    elif kind == "hbars":
        cats, vs = p.get("categories") or [], p.get("values") or []
        if len(cats) < 2 or len(vs) != len(cats) or not all(bare(v) and value(v) >= 0 for v in vs):
            probs.append(f"hbars {name!r}: needs 2+ categories, one non-negative number (as a string) each")
        for r in p.get("lines") or []:
            if not r.get("label") or not bare(r.get("value")) or (value(r["value"]) or 0) < 0:
                probs.append(f"hbars {name!r}: reference lines need a label and a non-negative number as a string")
    elif kind == "scatter":
        labs, ax, ay = p.get("labels") or [], p.get("x") or {}, p.get("y") or {}
        ok = lambda v: isinstance(v, str) and (number(v) is not None or bool(_NA.match(v)))
        if not (ax.get("name") and ay.get("name")) or any(len(a.get("values") or []) != len(labs) or not all(
                ok(v) for v in a["values"]) for a in (ax, ay)):
            return [f"scatter {name!r}: x and y need a name and one number (as a string) per label"]
        if sum(value(a) is not None and value(b) is not None for a, b in zip(ax["values"], ay["values"])) < 4:
            probs.append(f"scatter {name!r}: needs 4+ points with both values")
    return probs
