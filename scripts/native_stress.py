"""Offline, public-input consistency trial. Writes only to the local research folder."""
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from openpyxl import load_workbook
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches

from native_consistency import inspect

STUDIO = Path(__file__).resolve().parents[1]/'corpus/research/studio'
OUT = STUDIO/'native'


def charts(deck):
    return [s.chart for s in deck.slides[0].shapes if s.has_chart]


def personalis():
    # In-memory stress fixture only. Six rows from the verified counterparties screen.
    packet = json.loads((STUDIO/'packet.json').read_text())
    page = packet['pages'][20]
    image = STUDIO.parents[2]/Path(packet['source']).parent/page['image']
    assert sha256(image.read_bytes()).hexdigest() == page['sha256']
    with (STUDIO/'personalis.csv').open() as file:
        rows = [r for r in csv.DictReader(file) if r['2026E revenue']]
    assert len(rows) == 6
    data = CategoryChartData()
    data.categories = [r['name'] for r in rows]
    for period in ['2026E revenue', '2028E revenue']:
        data.add_series(period, [float(r[period][1:]) for r in rows])
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, *map(Inches,[1,1,8,5]),data)
    return deck


def swap(book, first, second):
    sheet = book.active
    sheet[first].value, sheet[second].value = sheet[second].value, sheet[first].value


def edit(chart, change):
    part = chart.part.chart_workbook.xlsx_part
    book = load_workbook(BytesIO(part.blob))
    change(book)
    data = BytesIO()
    book.save(data)
    part.blob = data.getvalue()


def main():
    for create, profile in [(lambda: Presentation(OUT/'Penske.pptx'), True), (personalis, False)]:
        deck = create()
        result = inspect(deck, penske=profile)
        assert not result, result
        for cells, expected in [(('B2','B3'),'val'), (('A2','A3'),'cat'), (('B1','C1'),'tx')]:
            deck = create()
            edit(charts(deck)[-1], lambda book: swap(book,*cells))
            result = inspect(deck, penske=profile)
            assert any(expected in issue for issue in result), result
        deck = create()
        chart = charts(deck)[-1]
        chart._chartSpace.xpath('//c:ser/c:val//c:pt/c:v')[0].text = '1.001'
        assert any('val' in i for i in inspect(deck, penske=profile))
        print('Verified clean, swapped amounts, category labels, series headers and cache drift', 'Penske' if profile else 'Personalis')

    edited = Presentation(OUT/'Penske.pptx')
    edit(charts(edited)[-1], lambda book: book.active.cell(4, 2, 5020))
    edited.save(OUT/'workbook-only.pptx')
    assert any('val' in i for i in inspect(Presentation(OUT/'workbook-only.pptx')))
    deck = personalis()
    edit(charts(deck)[0], lambda book: [swap(book,f'B{i}',f'C{i}') for i in range(2,8)])
    assert len(inspect(deck)) == 2
    deck = Presentation(OUT/'Penske.pptx')
    chart = charts(deck)[-1]
    values = list(chart.series[0].values)
    values[2] += 100
    data = CategoryChartData()
    data.categories = [c.label for c in chart.plots[0].categories]
    data.add_series(chart.series[0].name, values, '"$"#,##0')
    chart.replace_data(data)
    deck.save(OUT/'perturbed.pptx')
    test = Presentation(OUT/'perturbed.pptx')
    assert not inspect(test)
    issues = inspect(test, penske=True)
    assert any('CAGR' in s for s in issues), issues
    print('Synchronized edit caught by profile', issues)


if __name__ == '__main__':
    main()
