"""Inspect trusted local PPTX column charts without invoking an office application."""
import argparse
from io import BytesIO
import math
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils.cell import range_boundaries
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE


def consistent(ref, book):
    sheet, address = ref.findtext(qn('c:f')).rsplit('!', 1)
    sheet = sheet.strip("'").replace("''", "'")
    left, top, right, bottom = range_boundaries(address)
    if left != right or not (1 <= top <= bottom <= 1048576 and bottom-top < 10000):
        return False
    ws = book[sheet]
    cache, = ref.findall(qn('c:numCache')) + ref.findall(qn('c:strCache'))
    count = bottom-top+1
    if int(cache.find(qn('c:ptCount')).get('val')) != count:
        return False
    points = sorted(cache.findall(qn('c:pt')), key=lambda p: int(p.get('idx')))
    if len(points) != count:
        return False
    for i, point in enumerate(points):
        cell = ws.cell(top+i,left)
        if int(point.get('idx')) != i or cell.data_type == 'f':
            return False
        value = point.findtext(qn('c:v'))
        if ref.tag.endswith('numRef'):
            if not math.isclose(float(value), float(cell.value), rel_tol=1e-12):
                return False
        elif value != str(cell.value):
            return False
    return True


def growth(slide, chart, book):
    issues = []
    shapes = sorted([s for s in slide.shapes if s.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE and
                     s.auto_shape_type == MSO_SHAPE.OVAL], key=lambda s:s.left)
    if not shapes:
        shapes = sorted([s for s in slide.shapes if s.name == 'CAGR'], key=lambda s:s.left)
    companies = [s.name for s in sorted(slide.shapes,key=lambda s:s.left) if s.shape_type == MSO_SHAPE_TYPE.PICTURE]
    values = chart.series[0].values
    if len(shapes) != 6 or len(values) != 24 or len(companies) != 6:
        return ['Penske layout changed']
    if [c.value for c in book.active['C'][1:]] != [name for name in companies for _ in range(4)]:
        issues.append('Penske row-to-logo mapping')
    if [c.label for c in chart.plots[0].categories] != ['2023A','2024A','2025A','H1’26A']*6:
        issues.append('Penske period order')
    for i, shape in enumerate(shapes):
        start, end = values[4*i], values[4*i+2]
        if start <= 0 or end < 0:
            issues.append(f'group {i+1} invalid CAGR endpoints')
            continue
        rate = (end/start)**.5-1
        if shape.text.removesuffix(" CAGR") != (f'({-rate:.1%})' if rate < 0 else f'{rate:.1%}'):
            issues.append(f'group {i+1} stale CAGR')
    return issues


def inspect(deck, penske=False):
    issues = []
    count = 0
    for page, slide in enumerate(deck.slides,1):
        for shape in slide.shapes:
            if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
                issues.append(f'slide {page} grouped content unverified')
            if not shape.has_chart:
                continue
            count += 1
            chart = shape.chart
            prefix = f'slide {page} chart {count}'
            part = chart.part.chart_workbook.xlsx_part
            if part is None:
                issues.append(prefix+' missing embedded workbook')
                continue
            book = load_workbook(BytesIO(part.blob), keep_links=False)
            series = chart._chartSpace.xpath('//c:ser')
            if not series:
                issues.append(prefix+' unsupported chart')
            for j, item in enumerate(series,1):
                for field in ('tx','cat','val'):
                    try:
                        ref, = item.xpath(f'./c:{field}/c:strRef|./c:{field}/c:numRef')
                        valid = consistent(ref, book)
                    except (KeyError, TypeError, ValueError, IndexError):
                        valid = False
                    if not valid:
                        issues.append(f'{prefix} series {j} {field} mismatch or unsupported')
            if penske and count == 2:
                issues += growth(slide,chart,book)
    if not count or (penske and count != 2):
        issues.append('unexpected chart count')
    return issues


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    parser.add_argument('--penske',action='store_true')
    args = parser.parse_args()
    try:
        issues = inspect(Presentation(args.file), args.penske)
    except Exception:
        raise SystemExit('Unverified file or unsupported chart structure') from None
    print('\n'.join(issues) or 'Checked linked series, categories and values')
    raise SystemExit(bool(issues))
