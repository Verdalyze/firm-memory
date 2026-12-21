"""Verify reconstructed charts, linked data and 35 labels against the reviewed inputs."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import csv
import subprocess
import sys

from openpyxl import load_workbook
from pptx import Presentation


def check(path):
    with (path.parent.parent/'cross/penske-context.csv').open() as file:
        rows = list(csv.DictReader(file))
    periods = ['2023A', '2024A', '2025A', 'H1 2026A']
    amounts = [int(row[p][1:].replace(',', '')) for row in rows for p in periods]
    slide, = Presentation(path).slides
    charts = [s.chart for s in slide.shapes if s.has_chart]
    assert len(charts) == 2
    assert [s.name for s in slide.shapes if s.shape_type == 13] == [r['name'] for r in rows]
    with ZipFile(path) as z:
        assert len([x for x in z.namelist() if x.endswith('.xlsx')]) == 2
    for chart, expected in zip(charts, [[.11, .095, .09, .087, .085], amounts]):
        assert chart.plots[0].has_data_labels
        series, = chart.series
        assert list(series.values) == expected
        book = load_workbook(BytesIO(chart.part.chart_workbook.xlsx_part.blob), data_only=True)
        assert [c.value for c in book.active['B'][1:]] == expected
        if expected == amounts:
            assert [c.value for c in book.active['C'][1:]] == [r['name'] for r in rows for _ in periods]
    text = subprocess.check_output(['pdftotext', str(path.with_suffix('.pdf')), '-'], text=True)
    for token in ['11.0%', '9.5%', '9.0%', '8.7%', '8.5%'] + [r['2023–25 CAGR'] for r in rows] + [f'${v:,}' for v in amounts]:
        assert token in text, token
    print('Verified both editable chart caches, workbooks, six logo names and 35 rendered values.')


if __name__ == '__main__':
    check(Path(sys.argv[1]))
