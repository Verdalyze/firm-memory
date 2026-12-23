"""Static comparison of native PowerPoint chart caches with embedded worksheet cells."""

import math
import posixpath
import re
import sys
import zlib
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

from .excel import XN, _text
from .office import MAX_MEMBER, A, C, P, R, _Zip

_REF = re.compile(
    r"(?:'((?:[^'\[\]]|'')+)'|([\w.]+))!\$?([A-Z]{1,3})\$?([1-9]\d{0,6})(?::\$?\3\$?([1-9]\d{0,6}))?"
)
_KEYS = {"cat": "category", "tx": "series", "val": "value", "xVal": "x", "yVal": "y"}


_UNREADABLE = (
    OSError,
    BadZipFile,
    ET.ParseError,
    ValueError,
    KeyError,
    TypeError,
    AttributeError,
    RuntimeError,
    EOFError,
    IndexError,
    zlib.error,
    LookupError,
)


class _Package(_Zip):
    def __init__(self, z, budget):
        super().__init__(z)
        self.budget = budget
        if len(z.filelist) > 10000 or len(z.filelist) != len(z.NameToInfo):
            raise ValueError

    def data(self, part):
        size = self.z.getinfo(part).file_size
        self.budget[0] -= size
        if size > MAX_MEMBER or self.budget[0] < 0:
            raise ValueError
        return self.z.read(part)

    def xml(self, part):
        data = self.data(part)
        if b"<!DOCTYPE" in data or b"\0" in data:
            raise ValueError
        return ET.fromstring(data)

    def links(self, part):
        d, name = posixpath.split(part)
        rels = self.xml(posixpath.join(d, "_rels", name + ".rels"))
        result = {}
        for rel in rels:
            key = rel.attrib["Id"]
            if key in result:
                raise ValueError
            target = rel.attrib["Target"]
            if rel.get("TargetMode", "Internal") != "Internal" or ":" in target:
                target = None
            else:
                target = posixpath.normpath(posixpath.join(d, target)).lstrip("/")
            result[key] = rel.attrib["Type"].split("/")[-1], target
        return result


def _target(links, node, kind):
    role, target = links[node.attrib[R + "id"]]
    if role != kind or not target:
        raise ValueError
    return target


def _one(parent, tag):
    (child,) = parent.findall(C + tag)
    return child


def _workbook(pkg):
    part = "xl/workbook.xml"
    links = pkg.links(part)
    if any(not path or kind == "externalLink" for kind, path in links.values()):
        raise ValueError
    strings = []
    paths = [path for role, path in links.values() if role == "sharedStrings"]
    if paths:
        (path,) = paths
        strings = [_text(node) for node in pkg.xml(path).findall(XN + "si")]
    sheets = {}
    for sheet in pkg.xml(part).iter(XN + "sheet"):
        name = sheet.attrib["name"]
        if name in sheets:
            raise ValueError
        grid = sheets[name] = {}
        for cell in pkg.xml(_target(links, sheet, "worksheet")).iter(XN + "c"):
            address = cell.attrib["r"]
            if address in grid or len(grid) >= 100000:
                raise ValueError
            grid[address] = cell
    return sheets, strings


def _number(value):
    if not value or len(value) > 100 or "_" in value or not math.isfinite(float(value)):
        raise ValueError
    number = float(value)
    if abs(number) < sys.float_info.min and re.search("[1-9]", value.lower().split("e")[0]):
        raise ValueError
    return number


def _matches(cell, cached, numeric, strings):
    kind = cell.get("t", "n")
    (payload,) = [n for n in cell if n.tag in (XN + "v", XN + "is")]
    if (kind == "inlineStr") != (payload.tag == XN + "is"):
        raise ValueError
    value = payload.text
    if numeric:
        if kind != "n":
            raise ValueError
        a, b = _number(value), _number(cached)
        return a == b or (math.isclose(a, b, rel_tol=1e-12))
    if kind == "inlineStr":
        value = _text(cell.find(XN + "is"))
    elif kind == "s" and value and value.isdecimal():
        value = strings[int(value)]
    elif kind != "str":
        raise ValueError
    if not (value or "").strip() or not (cached or "").strip():
        raise ValueError
    return value == cached


def _compare(node, key, book, issue):
    sheets, strings = book
    (ref,) = node
    numeric = ref.tag == C + "numRef"
    if ref.tag not in (C + "strRef", C + "numRef") or (key != "cat" and numeric != (key != "tx")):
        raise ValueError
    match = _REF.fullmatch(_one(ref, "f").text or "")
    if not match:
        raise ValueError
    quoted, plain, col, start, end = match.groups()
    sheet = (quoted or plain).replace("''", "'")
    width = int(end or start) - int(start) + 1
    cache = _one(ref, "numCache" if numeric else "strCache")
    points = cache.findall(C + "pt")
    if (
        not 1 <= width <= 100000
        or width != int(_one(cache, "ptCount").attrib["val"])
        or (key == "tx" and width != 1)
    ):
        raise ValueError
    if width != len(points):
        issue(_KEYS[key] + "_unverified")
    seen = set()
    for pt in points:
        i = int(pt.attrib["idx"])
        if i in seen or not 0 <= i < width:
            raise ValueError
        seen.add(i)
        try:
            cell = sheets[sheet][col + str(int(start) + i)]
            if cell.find(XN + "f") is not None:
                issue("formula_cell", i + 1)
            if not _matches(cell, _one(pt, "v").text, numeric, strings):
                issue(_KEYS[key] + "_mismatch", i + 1, "error")
        except (KeyError, IndexError, ValueError):
            issue(_KEYS[key] + "_unverified", i + 1)
    return sheet, int(start), width


def _check_nonfinite(root, report):
    # A literal NaN can print as a real zero even when no workbook is attached.
    for number, series in enumerate(root.iter(C + "ser"), 1):
        for cache in series.iter():
            if cache.tag not in (C + "numCache", C + "numLit"):
                continue
            for pt in cache.iterfind(C + "pt"):
                raw = pt.findtext(C + "v") or ""
                if not raw or len(raw) > 100:
                    continue
                try:
                    if math.isfinite(float(raw)):
                        continue
                except ValueError:
                    continue
                idx = pt.get("idx", "")
                point = int(idx) + 1 if re.fullmatch(r"[0-9]{1,10}", idx) else None
                report("nonfinite_chart_point", number, point, "error")
                break


def _export_risks(root, report, labels):
    mode = root.find(C + "chart/" + C + "dispBlanksAs")
    keep_blanks = mode is not None and mode.get("val") in ("gap", "span")
    for plot in root.iter(C + "scatterChart"):
        sizes = []
        for ser in plot.iterfind(C + "ser"):
            count = ser.find(C + "yVal//" + C + "ptCount")
            if count is not None and re.fullmatch(r"[0-9]{1,10}", count.get("val", "")):
                sizes.append(int(count.get("val")))
        # In LibreOffice a short leading guide can disappear even in gap mode.
        if len(set(sizes)) > 1 and (not keep_blanks or sizes[0] != max(sizes)):
            report("scatter_series_lengths")
    if labels is not None:
        for label in root.iter(C + "dLbl"):
            deleted = label.find(C + "delete")
            if deleted is not None and deleted.get("val", "1").lower() in ("true", "1", "on"):
                continue
            for para in label.iterfind(C + "tx/" + C + "rich/" + A + "p"):
                labels.append("".join(t.text or "" for t in para.iter(A + "t")))


def _inspect(pkg, part, report, point_labels):
    root = pkg.xml(part)
    _check_nonfinite(root, report)
    _export_risks(root, report, point_labels)
    source = _target(pkg.links(part), _one(root, "externalData"), "package")
    if not source.lower().endswith(".xlsx"):
        raise ValueError
    with ZipFile(BytesIO(pkg.data(source))) as z:
        book = _workbook(_Package(z, pkg.budget))
    area = _one(_one(root, "chart"), "plotArea")
    plots = [p for p in area if p.tag.endswith("Chart")]
    if len(plots) != 1:
        report("mixed_or_missing_plot")
    count = 0
    for plot in plots:
        if plot.tag not in {C + k + "Chart" for k in ("bar", "line", "area", "pie", "doughnut", "scatter")}:
            report("unsupported_plot")
            continue
        for ser in plot.findall(C + "ser"):
            count += 1

            def issue(code, point=None, severity="review", count=count):
                report(code, count, point, severity)

            scatter = plot.tag == C + "scatterChart"
            fields = ("xVal", "yVal") if scatter else ("cat", "val")
            ranges = {}
            for key in ("tx", *fields):
                try:
                    ranges[key] = _compare(_one(ser, key), key, book, issue)
                except (KeyError, ValueError):
                    issue(_KEYS[key] + "_unverified")
            if len({s for s, _, w in ranges.values()}) > 1:
                issue("mixed_sheets")
            if len({ranges[k][1] for k in fields if k in ranges}) > 1:
                issue("shifted_ranges")
            widths = {ranges[k][2] for k in fields if k in ranges}
            if len(widths) > 1:
                issue("unequal_lengths")
            if any(n.tag.split("}")[-1] in ("datalabelsRange", "dlblRangeCache") for n in ser.iter()):
                issue("label_unverified")
            # A few point labels can cause LibreOffice to print every value or
            # series name even when all three switches are off at plot level.
            labels = ser.find(C + "dLbls")
            if labels is not None and labels.find(C + "dLbl") is not None and any(
                labels.find(C + key) is None for key in ("showVal", "showCatName", "showSerName")
            ):
                issue("implicit_label_defaults")
            for label in ser.iter(C + "dLbl"):
                idx = int(_one(label, "idx").attrib["val"])
                if not widths or not 0 <= idx < min(widths):
                    issue("label_out_of_range")
                elif label.find(C + "tx") is not None:
                    tx = _one(label, "tx")
                    if tx.find(C + "strRef") is None:
                        issue("custom_label", idx + 1)
                    else:

                        def label_issue(code, point=None, severity="review", idx=idx):
                            issue(code.replace("series_", "label_"), idx + 1, severity)

                        try:
                            _compare(tx, "tx", book, label_issue)
                        except (KeyError, ValueError):
                            issue("label_unverified", idx + 1)
        if plot.find(C + "dLbls/" + C + "dLbl") is not None:
            report("plot_labels_unverified")
    if not count:
        report("missing_series")


def _frame_charts(node):
    charts = [n for n in node.iter() if n.tag.split("}")[-1] in ("chart", "chartEx")]
    # A consumer selects one compatibility branch. Never audit both as separate charts.
    if charts and not any(n.tag.endswith("}AlternateContent") for n in node.iter()):
        yield from charts
    elif charts or any(n.get("uri", "").endswith(("/chart", "/chartEx")) for n in node.iter()):
        yield node


def _frames(node):
    for child in node:
        if child.tag.endswith("}AlternateContent"):
            yield from _frame_charts(child)
        elif child.tag in (P + "grpSp", P + "graphicFrame"):
            flags = child.find("./*/" + P + "cNvPr")
            if flags is not None and flags.get("hidden") in ("true", "1"):
                continue
            if child.tag == P + "grpSp":
                yield from _frames(child)
            else:
                yield from _frame_charts(child)


def visible_slides(pkg):
    """Keep PowerPoint slide numbers even when the PDF omits hidden slides."""
    main = "ppt/presentation.xml"
    links = pkg.links(main)
    slides = pkg.xml(main).find(P + "sldIdLst")
    for page, slide in enumerate(slides.findall(P + "sldId"), 1):
        part = _target(links, slide, "slide")
        root = pkg.xml(part)
        if root.get("show", "1").strip().lower() not in ("false", "0", "off"):
            yield page, part, root.find(P + "cSld/" + P + "spTree")


def check_charts(pptx: Path) -> dict:
    """One-based presentation page, visible chart, document-order series and cache point.

    Checked means all source fields were comparable. Mismatches and custom
    annotations still appear in issues. No workbook formulas are evaluated.
    """
    return _audit_charts(pptx)


def _audit_charts(pptx, point_labels=None):
    issues = []
    charts = checked = 0
    page = None
    try:
        if isinstance(pptx, (str, Path)) and Path(pptx).suffix.lower() != ".pptx":
            raise ValueError
        with ZipFile(pptx) as z:
            pkg = _Package(z, [256 * 1024 * 1024])
            for page, part, tree in visible_slides(pkg):
                labels = []
                if point_labels is not None:
                    point_labels.append(labels)
                for node in _frames(tree):
                    charts += 1
                    before = len(issues)
                    if charts > 2000:
                        raise ValueError

                    def report(code, series=None, point=None, severity="review", page=page, charts=charts):
                        if len(issues) >= 10000:
                            raise ValueError
                        item = {"page": page, "chart": charts, "code": code, "severity": severity}
                        if series is not None:
                            item["series"] = series
                        if point is not None:
                            item["point"] = point
                        issues.append(item)

                    if node.tag != C + "chart":
                        report("unsupported_chart")
                        continue
                    try:
                        _inspect(pkg, _target(pkg.links(part), node, "chart"), report,
                                 labels if point_labels is not None else None)
                    except _UNREADABLE:
                        report("chart_unverified")
                    if all(i["severity"] == "error" or i["code"] in {
                            "custom_label", "implicit_label_defaults", "scatter_series_lengths"}
                           for i in issues[before:]):
                        checked += 1
    except _UNREADABLE:
        issues.append({"page": page, "chart": 0, "code": "deck_unverified", "severity": "review"})
    return {"charts": charts, "checked": checked, "issues": issues}
