"""V01 public source study. Native design distributions, no words, sheet names or cell values."""

import math
import re
from collections import Counter
from zipfile import ZipFile

from firm_memory.excel import XN
from firm_memory.office import A, R, _Zip


def book_profile(units):
    totals = [Counter() for _ in range(4)]
    n = used = 0
    for unit in units:
        n += 1
        if unit is None:
            continue
        used += 1
        for total, counts in zip(totals, unit, strict=True):
            mass = counts.total()
            total.update({key: count / mass for key, count in counts.items()})
    if not used:
        return None, n, 0
    return [{k: v / used for k, v in total.items()} for total in totals], n, used


def pdf_unit(spans, w, h):
    face, size, ink, grid = [Counter() for _ in range(4)]
    count = 0
    for span in spans:
        x, y, r, b = span["bbox"]
        n = sum(not c.isspace() for c in span["text"])
        mid = (y + b) / (2 * h)
        if not (n and span["size"] > 0 and 0 <= mid < 1 and max(0, x) < min(w, r)):
            continue
        count += 1
        band = "top" if mid < .2 else "middle" if mid < .85 else "bottom"
        font = re.sub("^[A-Z]{6}[+]", "", span["font"])
        face[f"{band}|{font}|{span['flags'] & 18}"] += n
        size[f"{band}|{round(span['size'] * 2) / 2}"] += n
        rgb = f"{span['color']:06X}"
        ink[f"{band}|{rgb[::2]}"] += n
        for col in range(max(0, int(x / w * 24)), min(24, math.ceil(r / w * 24))):
            grid[str(int(mid * 24) * 24 + col)] = 1
    if count >= 5 and face.total() >= 50:
        return face, size, ink, grid


def pdf_units(path, kind):
    import pymupdf

    with pymupdf.open(path) as doc:
        for i in range(int(kind in {"deck", "sector"}), len(doc)):
            page = doc[i]
            spans = (s for block in page.get_text("dict", flags=0)["blocks"]
                     for line in block.get("lines", []) for s in line["spans"])
            # PDF text coordinates are unrotated.
            yield pdf_unit(spans, page.cropbox.width, page.cropbox.height)


def _theme(xml):
    names = "lt1 dk1 lt2 dk2 accent1 accent2 accent3 accent4 accent5 accent6 hlink folHlink".split()
    colors = {}
    scheme = xml.find(".//" + A + "clrScheme") if xml is not None else None
    for node in (() if scheme is None else scheme):
        name = node.tag.removeprefix(A)
        if name in names and len(node):
            colors[str(names.index(name))] = node[0].get("lastClr") or node[0].get("val", "")
    return colors


def _color(node, colors):
    if node is None:
        return "default"
    if "theme" in node.attrib and node.get("theme") in colors:
        return colors[node.get("theme")] + ":" + node.get("tint", "0")
    return "|".join(f"{k}={v}" for k, v in sorted(node.attrib.items()))


def _styles(xml, colors):
    def enabled(parent, tag):
        item = parent.find(XN + tag)
        return item is not None and item.get("val") not in ("false", "0")

    fonts = []
    for font in xml.find(XN + "fonts"):
        name, sz = font.find(XN + "name"), font.find(XN + "sz")
        flags = 16 * enabled(font, "b") + 2 * enabled(font, "i")
        label = name.get("val") if name is not None else "default"
        size = str(round(float(sz.get("val")) * 2) / 2) if sz is not None else "default"
        fonts.append((f"{label}|{flags}", size, _color(font.find(XN + "color"), colors)))
    fills = []
    for fill in xml.find(XN + "fills"):
        pattern = fill.find(XN + "patternFill")
        if pattern is None:
            fills.append("other")
            continue
        fills.append("|".join([pattern.get("patternType", "none"), _color(pattern.find(XN+"fgColor"), colors),
                               _color(pattern.find(XN+"bgColor"), colors)]))
    styles = []
    for xf in xml.find(XN + "cellXfs"):
        label, size, ink = fonts[int(xf.get("fontId", "0"))]
        styles.append((label, size, ink + "|" + fills[int(xf.get("fillId", "0"))]))
    return styles


def _column(cell):
    number = 0
    for letter in cell:
        if not "A" <= letter <= "Z":
            break
        number = number * 26 + ord(letter) - 64
    if not 1 <= number <= 16384:
        raise ValueError("unsupported column")
    return number


def _length(value):
    return str(round(float(value))) if value is not None else "default"


def sheet_unit(sheet, styles):
    fmt = sheet.find(XN + "sheetFormatPr")
    default_width = fmt.get("defaultColWidth") if fmt is not None else None
    default_height = fmt.get("defaultRowHeight") if fmt is not None else None
    ranges = [(int(col.get("min")), int(col.get("max")), col) for col in sheet.iter(XN + "col")]
    widths = {}
    face, size, ink, dimensions = [Counter() for _ in range(4)]
    for row in sheet.iter(XN + "row"):
        if row.get("hidden") in {"true", "1"} or row.get("ht") == "0":
            continue
        height = _length(row.get("ht", default_height))
        for cell in row.iter(XN + "c"):
            if not any(el.tag in {XN+"v", XN+"f", XN+"is"} and (el.text or len(el)) for el in cell):
                continue
            idx = _column(cell.get("r", ""))
            if idx not in widths:
                props = next((col for a, b, col in reversed(ranges) if a <= idx <= b), {})
                width = props.get("width", default_width)
                hidden = props.get("hidden") in {"true", "1"} or (width is not None and float(width) == 0)
                widths[idx] = None if hidden else _length(width)
            if widths[idx] is None:
                continue
            f, s, color = styles[int(cell.get("s", "0"))]
            face[f] += 1
            size[s] += 1
            ink[color] += 1
            dimensions[f"{height}|{widths[idx]}"] += 1
    if face.total() >= 20:
        return face, size, ink, dimensions


def xlsx_units(path):
    with ZipFile(path) as z:
        source = _Zip(z)
        book = source.xml("xl/workbook.xml")
        refs = source.rels("xl/workbook.xml")
        parts = {k: path for k, path in refs.values() if k in {"theme", "styles"}}
        colors = _theme(source.xml(parts["theme"]) if "theme" in parts else None)
        styles = _styles(source.xml(parts["styles"]), colors)
        for sheet in book.iter(XN + "sheet"):
            if sheet.get("state", "visible") != "visible":
                continue
            role, part = refs[sheet.get(R + "id")]
            if role == "worksheet":
                yield sheet_unit(source.xml(part), styles)
