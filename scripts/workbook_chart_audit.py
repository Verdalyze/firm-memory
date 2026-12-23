"""Offline exploratory XLSX audit. Compare stored numeric series only, without calculating formulas."""
import argparse
import json
import math
import posixpath
import re
from collections import Counter
from dataclasses import dataclass
from zipfile import ZipFile

from firm_memory.excel import XN
from firm_memory.office import C, R, _Zip

_LIMIT = 100_000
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


def _series(node, sheets):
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


def _chart(root, sheets):
    plots, axes = [], {}
    for node in root.find(f'{C}chart/{C}plotArea'):
        tag = node.tag.removeprefix(C)
        if tag in {'valAx', 'catAx', 'dateAx', 'serAx'}:
            pos = node.find(C + 'axPos')
            axes[_id(node, 'axId')] = (tag, pos.get('val') if pos is not None else None)
        elif tag.endswith('Chart'):
            keys = tuple(int(a.get('val')) for a in node.findall(C + 'axId'))
            plots.append(Plot(tag if tag in _PLOTS else 'unknown', keys,
                              [_series(s, sheets) for s in node.findall(C + 'ser')]))
    return Chart(plots, axes)


def _targets(pkg, part, root, tag, kind):
    directory, filename = posixpath.split(part)
    rels = pkg.opt(posixpath.join(directory, '_rels', filename + '.rels'))
    if rels is None:
        return
    frequency = Counter(r.get('Id') for r in rels)
    internal = {r.get('Id') for r in rels if r.get('TargetMode', 'Internal') == 'Internal'
                and r.get('Id') and frequency[r.get('Id')] == 1}
    links = pkg.rels(part)
    for node in root.iter(tag):
        key = node.get(R + 'id')
        if key in internal:
            role, target = links[key]
            if role == kind and target.startswith('xl/'):
                yield node, target


def extract(path):
    """Read visible worksheet drawings. Axis IDs are local to each chart."""
    with ZipFile(path) as z:
        pkg = _Zip(z)
        part = 'xl/workbook.xml'
        sheets, drawings = {}, []
        for node, sheet in _targets(pkg, part, pkg.xml(part), XN + 'sheet', 'worksheet'):
            root = pkg.xml(sheet)
            sheets[node.get('name')] = {c.get('r'): c for c in root.iter(XN + 'c')}
            if node.get('state', 'visible') == 'visible':
                drawings.extend(_targets(pkg, sheet, root, XN + 'drawing', 'drawing'))
        for _, drawing in drawings:
            for _, chart in _targets(pkg, drawing, pkg.xml(drawing), C + 'chart', 'chart'):
                yield _chart(pkg.xml(chart), sheets)


def audit(path):
    counts = Counter()
    for chart in extract(path):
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
    results = []
    for path in parser.parse_args(argv).workbooks:
        try:
            results.append(audit(path))
        except Exception:
            # Only the CLI boundary redacts paths, XML tokens and archive member names.
            results.append({'failed': 1})
    print(json.dumps(results, sort_keys=True))
    return int(any('failed' in result for result in results))


if __name__ == '__main__':
    raise SystemExit(main())
