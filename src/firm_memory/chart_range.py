"""Explicit, bounded XLSX chart input. Return raw literals without applying number formats."""
import math
import re
import xml.etree.ElementTree as ET
import zipfile

from .excel import MAX_CELLS, MAX_CHARS, R, XN, _ON, _text
from .office import _Zip


def _point(ref):
    match = re.fullmatch(r"([A-Z]{1,3})([1-9][0-9]{0,6})", ref)
    if not match:
        raise ValueError("Invalid A1 address")
    col = 0
    for char in match[1]:
        col = 26 * col + ord(char) - 64
    row = int(match[2])
    if col > 16384 or row > 1048576:
        raise ValueError("Address outside worksheet")
    return row, col


def _literal(cell, strings):
    kind = cell.get("t", "n")
    if len(cell.findall(XN + "v")) + len(cell.findall(XN + "is")) != 1:
        raise ValueError("Expected a single cell payload")
    raw = cell.findtext(XN + "v", "")
    if kind == "s" and raw.isdecimal() and int(raw) < len(strings):
        return _text(strings[int(raw)])
    if kind == "inlineStr":
        return _text(cell.find(XN + "is"))
    if kind == "n" and re.fullmatch(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?", raw):
        if math.isfinite(float(raw)):
            return raw
    raise ValueError("Expected a literal string or number")


def _read(zf, sheet, first, last):
    r1, c1 = first
    r2, c2 = last
    wb = "xl/workbook.xml"
    rels = zf.rels(wb)
    sheets = [s for s in zf.xml(wb).iter(XN + "sheet") if s.get("name") == sheet]
    if len(sheets) != 1 or sheets[0].get("state", "visible") != "visible":
        raise ValueError("Expected one visible worksheet")
    kind, part = rels[sheets[0].get(R + "id")]
    if kind != "worksheet":
        raise ValueError("Expected worksheet")
    root = zf.xml(part)
    default = root.find(XN + "sheetFormatPr")
    if default is not None and _ON(default.get("zeroHeight")):
        raise ValueError("Hidden default rows")
    for col in root.iter(XN + "col"):
        if int(col.get("min", "1")) <= c2 and c1 <= int(col.get("max", "16384")):
            if _ON(col.get("hidden")) or float(col.get("width", "1")) <= 0:
                raise ValueError("Hidden chart column")
    # Merges and array formulas can leave stored values under covered cells.
    for node in root.iter():
        if node.tag not in (XN + "f", XN + "mergeCell"):
            continue
        if node.tag == XN + "f" and "ref" not in node.attrib:
            continue
        start, sep, end = node.get("ref", "").partition(":")
        a, b = _point(start)
        x, y = _point(end) if sep else (a, b)
        if a > x or b > y:
            raise ValueError("Reversed worksheet reference")
        if a <= r2 and r1 <= x and b <= c2 and c1 <= y:
            raise ValueError("Formula or merge intersects chart range")
    strings = next((zf.xml(t).findall(XN + "si") for k, t in rels.values() if k == "sharedStrings"), [])
    values, count = {}, 0
    for row in root.findall(f"{XN}sheetData/{XN}row"):
        index = int(row.get("r", "0"))
        if r1 <= index <= r2 and (_ON(row.get("hidden")) or float(row.get("ht", "1")) <= 0):
            raise ValueError("Hidden chart row")
        for cell in row.findall(XN + "c"):
            r, c = _point(cell.get("r", ""))
            if not (r1 <= r <= r2 and c1 <= c <= c2):
                continue
            if r != index or (r, c) in values or cell.find(XN + "f") is not None:
                raise ValueError("Ambiguous or computed chart cell")
            value = _literal(cell, strings)
            count += len(value)
            if not value.strip() or count > MAX_CHARS:
                raise ValueError("Empty or oversized chart data")
            values[r, c] = value
    if len(values) != (r2 - r1 + 1) * (c2 - c1 + 1):
        raise ValueError("Missing chart cell")
    return [[values[r, c] for c in range(c1, c2 + 1)] for r in range(r1, r2 + 1)]


def read_range(path, sheet, address) -> list[list[str]]:
    """Read one explicit, fully populated rectangle from a caller-bound workbook."""
    if not isinstance(address, str) or address.count(":") != 1 or not isinstance(sheet, str) or not sheet:
        raise ValueError("Expected worksheet name and A1:B6 range")
    first, last = map(_point, address.split(":"))
    height, width = (b - a + 1 for a, b in zip(first, last))
    if min(width, height) <= 0 or width * height > MAX_CELLS:
        raise ValueError("Reversed or oversized chart range")
    try:
        with zipfile.ZipFile(path) as archive:
            return _read(_Zip(archive), sheet, first, last)
    except (zipfile.BadZipFile, KeyError, ET.ParseError, OSError, RuntimeError, EOFError) as exc:
        raise ValueError("Unreadable chart workbook") from exc
