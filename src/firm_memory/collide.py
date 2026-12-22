"""Geometric overlap check for a rendered slide's XML (render_pptx output): text struck through by a line, text on
text, and dark text on a dark shape it does not belong to. Text extents come from the same Arial advance widths the
renderer fits with, and only the band between baseline and cap top counts as ink, so a rule under a label's
descenders is not a strike. A text box with its own fill drawn after a line knocks the line out (banks do this).

With `tables=True` (opt-in, wave 4 Y) text ink of any other shape inside a table frame's box is a "table" collision
(notes printed over a table). Limitations: table cells' own text is not checked, nor rotated text, transformed groups
and ring slice fills."""
import xml.etree.ElementTree as ET

from .render_pptx import LINE, PT, text_w

_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
_CAP, _BASE = 0.19, 0.905      # Arial cap top and baseline below the top of a line box, in em
_TOL = 0.5 * PT                # touching is not overlapping


def _xfrm(el):
    off, ext = el.find(f".//{_A}xfrm/{_A}off"), el.find(f".//{_A}xfrm/{_A}ext")
    return int(off.get("x")), int(off.get("y")), int(ext.get("cx")), int(ext.get("cy"))


def _fill(sppr):
    c = sppr.find(f"{_A}solidFill/{_A}srgbClr")
    return c.get("val") if c is not None else None


def _dark(hexc):
    r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.299 * r + 0.587 * g + 0.114 * b < 0.5


def _inks(sp):
    """[(x0, y0, x1, y1, colour)] of each drawn text line in a frameless or filled text shape."""
    x, y, w, h = _xfrm(sp.find(f"{_P}spPr"))
    body = sp.find(f"{_P}txBody/{_A}bodyPr")
    if body is None or body.get("vert"):
        return []
    lines = []
    for p in sp.findall(f"{_P}txBody/{_A}p"):
        runs = p.findall(f"{_A}r")
        if not runs:
            continue
        rpr = runs[0].find(f"{_A}rPr")
        pt = int(rpr.get("sz")) / 100
        txt = "".join(r.findtext(f"{_A}t") or "" for r in runs).replace("\u00a0", " ")
        ppr = p.find(f"{_A}pPr")
        lines.append((txt, pt, rpr.get("b") == "1", ppr.get("algn", "l"), int(ppr.get("marL", 0)),
                      int(ppr.get("marR", 0)), _fill(rpr) or "000000"))
    total = sum(pt * LINE * PT for _, pt, *_ in lines)
    top = {"t": y, "ctr": y + (h - total) / 2, "b": y + h - total}[body.get("anchor", "t")]
    out = []
    for txt, pt, bold, algn, ml, mr, colour in lines:
        if txt.strip():
            tw = text_w(txt.strip(), pt, bold) / 1.05
            x0 = {"l": x + ml, "r": x + w - mr - tw, "ctr": x + (w - tw) / 2}[algn]
            out.append((x0 + _TOL, top + _CAP * pt * PT + _TOL, x0 + tw - _TOL, top + _BASE * pt * PT - _TOL, colour))
        top += pt * LINE * PT
    return out


def _hit(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _slide_shapes(tree):
    """Yield in paint order, descending only into renderer groups using slide coordinates."""
    for el in tree:
        if el.tag != f"{_P}grpSp":
            yield el
            continue
        xf = el.find(f"{_P}grpSpPr/{_A}xfrm")
        if xf is None or xf.get("rot", "0") != "0" or any(
                xf.get(k, "0") not in ("0", "false") for k in ("flipH", "flipV")):
            continue
        off, ext, origin, size = (xf.find(_A + k) for k in ("off", "ext", "chOff", "chExt"))
        if any(part is None for part in (off, ext, origin, size)):
            continue
        if (off.attrib == origin.attrib and ext.attrib == size.attrib
                and {"x", "y"} <= off.attrib.keys() and {"cx", "cy"} <= ext.attrib.keys()
                and int(ext.get("cx")) > 0 and int(ext.get("cy")) > 0):
            yield from _slide_shapes(el)


def collisions(slide_xml, tables=False):
    """[(kind, text shape, other shape)], kind "line" (a line strikes text), "text" (text on text), "fill" (dark
    text on another shape's dark fill) or, with `tables`, "table" (text inside a table frame). Empty when clean."""
    tree = ET.fromstring(slide_xml).find(f"{_P}cSld/{_P}spTree")
    texts, lines, fills, frames = [], [], [], []
    for z, el in enumerate(_slide_shapes(tree)):
        name = el.find(f".//{_P}cNvPr")
        name = name.get("name") if name is not None else ""
        if el.tag == f"{_P}sp":
            sppr = el.find(f"{_P}spPr")
            fill = _fill(sppr)
            inks = _inks(el)
            if inks:
                texts.append((z, name, inks, fill))
            # Ring slices share the outer square, including the empty centre.
            if fill and _dark(fill) and sppr.find(f"{_A}prstGeom[@prst='blockArc']") is None:
                x, y, w, h = _xfrm(sppr)
                fills.append((z, name, (x, y, x + w, y + h)))
        elif el.tag == f"{_P}graphicFrame" and tables:
            off, ext = el.find(f"{_P}xfrm/{_A}off"), el.find(f"{_P}xfrm/{_A}ext")
            x, y = int(off.get("x")), int(off.get("y"))
            frames.append((name, (x, y, x + int(ext.get("cx")), y + int(ext.get("cy")))))
        elif el.tag == f"{_P}cxnSp":
            ln = el.find(f".//{_A}ln")
            if ln is None or ln.find(f"{_A}noFill") is not None:
                continue
            x, y, w, h = _xfrm(el.find(f"{_P}spPr"))
            half = int(ln.get("w", PT)) / 2
            lines.append((z, name, (x - half, y - half, x + w + half, y + h + half)))
    out = []
    for i, (zt, tn, inks, tfill) in enumerate(texts):
        for zl, ln_, box in lines:
            if any(_hit(k, box) for k in inks) and not (tfill and zt > zl):
                out.append(("line", tn, ln_))
        for zo, on, oinks, _ in texts[i + 1:]:
            if any(_hit(a, b) for a in inks for b in oinks):
                out.append(("text", tn, on))
        for zf, fn, box in fills:
            if fn != tn and any(_hit(k, box) and _dark(k[4]) for k in inks):
                out.append(("fill", tn, fn))
        for fn, box in frames:
            if any(_hit(k, box) for k in inks):
                out.append(("table", tn, fn))
    return out
