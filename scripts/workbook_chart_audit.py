"""Offline exploratory XLSX audit. Compare stored numeric series only, without calculating formulas."""
import argparse
import json
import math
import posixpath
import re
from collections import Counter
from dataclasses import dataclass
from zipfile import ZipFile

from firm_memory.excel import XN, _text
from firm_memory.office import C, R, _Zip

_LIMIT = 100_000
_XDR = '{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}'
_CELL = r'\$?([A-Z]{1,3})\$?([1-9][0-9]{0,6})'
_AREA = re.compile(r"(?:'((?:[^'\[\]:]|'')+)'|([\w.]+))!" + _CELL + '(?::' + _CELL + ')?(?=,|$)')
_PLOTS = set('barChart lineChart pieChart areaChart scatterChart bubbleChart radarChart stockChart '
             'bar3DChart line3DChart pie3DChart area3DChart doughnutChart ofPieChart surfaceChart surface3DChart'.split())


@dataclass
class Series:
    index: int | None
    order: int | None
    source: str
    points: tuple[str, ...]  # position is the original zero-based cache index


@dataclass
class Plot:
    kind: str
    axes: tuple[int, ...]
    series: list[Series]


@dataclass
class Chart:
    plots: list[Plot]
    axes: dict[int, tuple[str, str | None]]
    checks: Counter | None = None


def _letters(n):
    result = ''
    while n:
        n, i = divmod(n - 1, 26)
        result = chr(65 + i) + result
    return result


def _column(s):
    n = 0
    for c in s:
        n = n * 26 + ord(c) - 64
    return n


def references(formula):
    """Only local one-dimensional A1 ranges. Preserve union order and repeated addresses."""
    if formula.startswith('(') and formula.endswith(')'):
        formula = formula[1:-1]
    out, pos = [], 0
    while True:
        match = _AREA.match(formula, pos)
        if not match:
            raise ValueError
        quoted, plain, a, r, b, s = match.groups()
        sheet = plain or quoted.replace("''", "'")
        left, right, top, bottom = _column(a), _column(b or a), int(r), int(s or r)
        if (right > 16384 or bottom > 1048576 or right < left or bottom < top
                or (left != right and top != bottom)
                or len(out) + right - left + bottom - top + 1 > _LIMIT):
            raise ValueError
        out.extend((sheet, _letters(col) + str(row)) for row in range(top, bottom + 1)
                   for col in range(left, right + 1))
        if match.end() == len(formula):
            return out
        pos = match.end() + 1


def _number(raw):
    if not re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?', raw.strip()):
        raise ValueError
    value = float(raw)
    if not math.isfinite(value):
        raise ValueError
    return value


def _compare(cell, cached):
    if cell is not None and cell.get('t', 'n') != 'n':
        return 'non_numeric'
    raw = cell.findtext(XN + 'v') if cell is not None else None
    if not raw:
        if cell is not None and cell.find(XN + 'f') is not None:
            return 'uncached_formula'
        return 'blank' if cached is None else 'missing_cell'
    try:
        number = _number(raw)
    except ValueError:
        return 'invalid_cell'
    if cached is None:
        return 'missing_cache'
    return 'matched' if math.isclose(number, cached, rel_tol=1e-9, abs_tol=1e-9) else 'mismatch'


def _id(node, key):
    raw = node.find(C + key)
    return int(raw.get('val')) if raw is not None else None


def _series(node, sheets, diagnostics=None):
    index, order = _id(node, 'idx'), _id(node, 'order')
    values = node.find(C + 'val')
    if values is None:
        values = node.find(C + 'yVal')
    if values is None:
        return Series(index, order, 'unsupported', ())
    ref = values.find(C + 'numRef')
    if ref is None:
        kind = 'literal_series' if values.find(C + 'numLit') is not None else 'unsupported'
        return Series(index, order, kind, ())
    try:
        coords = references(ref.findtext(C + 'f') or '')
        cells = [sheets[name].get(address) for name, address in coords]
    except (ValueError, KeyError):
        return Series(index, order, 'unsupported', ())
    if diagnostics is not None:
        for cell in cells:
            if cell is not None and cell.find(XN + 'f') is not None:
                diagnostics['formula_positions'] += 1
                if cell.findtext(XN + 'v'):
                    diagnostics['cached_formula_positions'] += 1
    cache = ref.find(C + 'numCache')
    if cache is None:
        return Series(index, order, 'absent_cache', ())
    points = {}
    try:
        if _id(cache, 'ptCount') != len(cells):
            raise ValueError
        for pt in cache.findall(C + 'pt'):
            i = int(pt.get('idx', ''))
            if i in points or not 0 <= i < len(cells):
                raise ValueError
            points[i] = _number(pt.findtext(C + 'v') or '')
    except (ValueError, TypeError):
        return Series(index, order, 'invalid_cache', ())
    return Series(index, order, 'numeric_series',
                  tuple(_compare(cell, points.get(i)) for i, cell in enumerate(cells)))


def _label(cell, strings):
    if cell is None:
        return None
    kind, value = cell.get('t', 'n'), cell.findtext(XN + 'v')
    if kind == 'inlineStr' and cell.find(XN + 'is') is not None:
        return _text(cell.find(XN + 'is'))
    if value is None and cell.find(XN + 'f') is None and kind == 'n':
        return None
    if kind == 'str' and value is not None:
        return value
    if kind == 's' and value and value.isdecimal() and int(value) < len(strings):
        return strings[int(value)]
    raise ValueError  # No number formatting, date reconstruction or formula evaluation.


def _categories(cat, width, sheets, strings, counts):
    ref = cat.find(C + 'strRef')
    if ref is None:
        literal = cat.find(C + 'strLit') is not None or cat.find(C + 'numLit') is not None
        counts['literal_labels' if literal else 'unsupported_labels'] += 1
        return None
    counts['label_refs'] += 1
    cache = ref.find(C + 'strCache')
    try:
        coords = references(ref.findtext(C + 'f') or '')
        if cache is None or _id(cache, 'ptCount') != len(coords):
            raise ValueError
        cells = [sheets[name].get(address) for name, address in coords]
        points = {}
        for pt in cache.findall(C + 'pt'):
            i = int(pt.get('idx', ''))
            if i in points or not 0 <= i < len(coords) or pt.find(C + 'v') is None:
                raise ValueError
            points[i] = pt.findtext(C + 'v')
    except (KeyError, TypeError, ValueError):
        counts['invalid_labels'] += 1
        return None
    if width and width != len(coords):
        counts['label_width_mismatch'] += 1
    verified = []
    for i, cell in enumerate(cells):
        try:
            value = _label(cell, strings)
        except ValueError:
            counts['label_unsupported'] += 1
            continue
        if value is None:
            status = 'blank' if i not in points else 'missing_cell'
        elif i not in points:
            status = 'missing_cache'
        elif value == points[i]:
            status = 'matched'
        elif value.strip(' ') and value.strip(' ') == points[i].strip(' '):
            status = 'padding'
        else:
            status = 'mismatch'
        counts['label_' + status] += 1
        if status == 'matched' and value.strip(' '):
            verified.append(value)
    # A partial, stale or misaligned provider must never justify another series.
    return tuple(verified) if width == len(coords) == len(verified) else None


def _label_checks(area, plots, sheets, strings):
    counts, axes, providers, absent = Counter(), {}, {}, []
    for ax in area:
        if ax.tag in {C + k for k in ('valAx', 'catAx', 'dateAx', 'serAx')}:
            axes.setdefault(_id(ax, 'axId'), []).append(ax)
    for node, plot in zip((n for n in area if n.tag.endswith('Chart')), plots, strict=True):
        group = None
        if plot.kind in ('barChart', 'lineChart'):
            ids = plot.axes
            if len(set(ids)) == len(ids) == 2 and all(len(axes.get(k, [])) == 1 for k in ids):
                first, second = (axes[k][0] for k in ids)
                if (first.tag in (C + 'catAx', C + 'dateAx') and second.tag == C + 'valAx'
                        and _id(first, 'crossAx') == ids[1] and _id(second, 'crossAx') == ids[0]):
                    group = ids[0]
            counts['axis_pairs' if group is not None else 'axis_ambiguous'] += 1
        for ser, values in zip(node.findall(C + 'ser'), plot.series, strict=True):
            width = len(values.points)
            cat = ser.find(C + 'cat')
            if cat is None:
                absent.append((group, width))
                continue
            sequence = _categories(cat, width, sheets, strings, counts)
            if group is not None:
                providers.setdefault(group, set()).add(sequence)
    for group, width in absent:
        choices = providers.get(group, set())
        candidate = len(choices) == 1 and None not in choices and len(next(iter(choices))) == width
        counts['inheritance_candidate' if candidate else 'ambiguous_group'] += 1
    return counts


def _chart(root, sheets, strings, diagnostics=None):
    plots, axes = [], {}
    area = root.find(f'{C}chart/{C}plotArea')
    for node in area:
        tag = node.tag.removeprefix(C)
        if tag in {'valAx', 'catAx', 'dateAx', 'serAx'}:
            pos = node.find(C + 'axPos')
            axes[_id(node, 'axId')] = (tag, pos.get('val') if pos is not None else None)
        elif tag.endswith('Chart'):
            keys = tuple(int(a.get('val')) for a in node.findall(C + 'axId'))
            plots.append(Plot(tag if tag in _PLOTS else 'unknown', keys,
                              [_series(s, sheets, diagnostics) for s in node.findall(C + 'ser')]))
    return Chart(plots, axes, _label_checks(area, plots, sheets, strings) if strings is not None else None)


def _internal(pkg, part):
    directory, filename = posixpath.split(part)
    rels = pkg.opt(posixpath.join(directory, '_rels', filename + '.rels'))
    if rels is None:
        return {}
    frequency = Counter(r.get('Id') for r in rels)
    internal = {r.get('Id') for r in rels if r.get('TargetMode', 'Internal') == 'Internal'
                and r.get('Id') and frequency[r.get('Id')] == 1}
    return {key: item for key, item in pkg.rels(part).items() if key in internal and item[1].startswith('xl/')}


def _targets(pkg, part, root, tag, kind):
    links = _internal(pkg, part)
    for node in root.iter(tag):
        role, target = links.get(node.get(R + 'id'), (None, None))
        if role == kind:
            yield node, target


def extract(path, *, labels=False):
    """Read visible worksheet drawings. Axis IDs are local to each chart."""
    yield from _extract(path, labels, None)


def _hidden(node, parents):
    # Inspect only the enclosing frame and groups. A sibling shape can be hidden independently.
    while node in parents:
        node = parents[node]
        if node.tag in (_XDR + 'graphicFrame', _XDR + 'grpSp'):
            props = 'nvGrpSpPr' if node.tag == _XDR + 'grpSp' else 'nvGraphicFramePr'
            flags = node.find(f'{_XDR}{props}/{_XDR}cNvPr')
            if flags is not None and flags.get('hidden') in ('1', 'true'):
                return True
    return False


def _placement(node, parents):
    """Key a direct frame by its worksheet anchor. Group children have local transforms."""
    while node in parents and node.tag != _XDR + 'graphicFrame':
        node = parents[node]
    anchor = parents.get(node)
    parts_by_kind = {_XDR + 'oneCellAnchor': ('from', 'ext'), _XDR + 'twoCellAnchor': ('from', 'to'),
                     _XDR + 'absoluteAnchor': ('pos', 'ext')}
    if anchor is None or anchor.tag not in parts_by_kind:
        return None
    coords = []
    for key in parts_by_kind[anchor.tag]:
        parts = anchor.findall(_XDR + key)
        if len(parts) != 1:
            return None
        part = parts[0]
        if key in ('ext', 'pos'):
            raw = [part.get(k) for k in (('cx', 'cy') if key == 'ext' else ('x', 'y'))]
        else:
            raw = []
            for name in ('col', 'colOff', 'row', 'rowOff'):
                fields = part.findall(_XDR + name)
                if len(fields) != 1:
                    return None
                raw.append(fields[0].text)
        if not all(re.fullmatch(r'-?[0-9]{1,19}', v or '') for v in raw):
            return None
        values = tuple(map(int, raw))
        if (key == 'ext' and min(values) <= 0) or (key in ('from', 'to') and min(values[::2]) < 0):
            return None
        coords.extend(values)
    return tuple(coords)


def _extract(path, labels, diagnostics):
    with ZipFile(path) as z:
        pkg = _Zip(z)
        part = 'xl/workbook.xml'
        sheets, drawings = {}, []
        strings = None
        if labels:
            paths = [p for role, p in _internal(pkg, part).values() if role == 'sharedStrings']
            strings = [_text(si) for si in pkg.xml(paths[0]).findall(XN + 'si')] if len(paths) == 1 else []
        for node, sheet in _targets(pkg, part, pkg.xml(part), XN + 'sheet', 'worksheet'):
            root = pkg.xml(sheet)
            sheets[node.get('name')] = {c.get('r'): c for c in root.iter(XN + 'c')}
            visible = node.get('state', 'visible') == 'visible'
            if visible or diagnostics is not None:
                for _, drawing in _targets(pkg, sheet, root, XN + 'drawing', 'drawing'):
                    drawings.append((drawing, visible))
        for drawing, visible in drawings:
            root = pkg.xml(drawing)
            if diagnostics is not None:
                parents = {child: parent for parent in root.iter() for child in parent}
                placements = set()
            for node, chart in _targets(pkg, drawing, root, C + 'chart', 'chart'):
                if diagnostics is not None:
                    if not visible:
                        diagnostics['hidden_sheet_charts'] += 1
                        continue
                    if _hidden(node, parents):
                        diagnostics['hidden_charts'] += 1
                        continue
                    key = _placement(node, parents)
                    if key is None:
                        diagnostics['unknown_placements'] += 1
                    elif key in placements:
                        diagnostics['repeated_placements'] += 1
                    else:
                        diagnostics['chart_positions'] += 1
                        placements.add(key)
                yield _chart(pkg.xml(chart), sheets, strings, diagnostics)


def audit(path, *, labels=False, visibility=False):
    counts = Counter()
    for chart in _extract(path, labels, counts if visibility else None):
        if labels:
            counts.update(chart.checks)
        counts['charts'] += 1
        counts['multi_plot'] += int(len(chart.plots) > 1)
        counts['combinations'] += int(len({p.kind for p in chart.plots}) > 1)
        for plot in chart.plots:
            counts[plot.kind] += 1
            counts['multi_series_plots'] += int(len(plot.series) > 1)
            counts['unresolved_axes'] += sum(i not in chart.axes for i in plot.axes)
            for series in plot.series:
                counts['series'] += 1
                counts[series.source] += 1
                counts.update(series.points)
    return counts


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workbooks', nargs='+')
    parser.add_argument('--labels', action='store_true', help='check text categories and bar/line axis pairs')
    parser.add_argument('--visibility', action='store_true',
                        help='exclude explicitly hidden charts and count exact placements and formula positions')
    args = parser.parse_args(argv)
    results = []
    for path in args.workbooks:
        try:
            results.append(audit(path, labels=args.labels, visibility=args.visibility))
        except Exception:
            # Only the CLI boundary redacts paths, XML tokens and archive member names.
            results.append({'failed': 1})
    print(json.dumps(results, sort_keys=True))
    return int(any('failed' in result for result in results))


if __name__ == '__main__':
    raise SystemExit(main())
