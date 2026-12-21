"""Local open-reference reconstruction of exhibit 10 with editable chart data."""
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re

from openpyxl import load_workbook
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_DATA_LABEL_POSITION, XL_TICK_MARK
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Pt

ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT/'corpus/research/studio'
INK = '1E2845'
PALETTE = [INK, '5982AD', '688682', '747985', '504B97', '50AC90']
PERIODS = ['2023A', '2024A', '2025A', 'H1 2026A']
rgb = RGBColor.from_string


def px(value):
    return Pt(.75 * value)


def paint(fill, color):
    fill.solid()
    fill.fore_color.rgb = rgb(color)


def font(f, size, color=INK, bold=True, italic=False):
    f.name, f.size = 'Arial', px(size)
    f.color.rgb = rgb(color)
    f.bold, f.italic = bold, italic


def label(slide, rect, value, size, color=INK, bold=True, italic=False, center=False, fill=None, stroke=None):
    kind = MSO_SHAPE.OVAL if stroke else MSO_SHAPE.ROUNDED_RECTANGLE
    shape = slide.shapes.add_shape(kind, *map(px, rect))
    if fill:
        paint(shape.fill, fill)
        if not stroke:
            shape.adjustments[0] = .13
    else:
        shape.fill.background()
    if stroke:
        shape.line.color.rgb = rgb(stroke)
        shape.line.width = px(1.6)
        shape.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    else:
        shape.line.fill.background()
    shape._element.xpath("./p:style/a:effectRef")[0].set("idx", "0")
    t = shape.text_frame
    t.margin_left = px(11 if fill and not center else 0)
    t.margin_right = t.margin_top = t.margin_bottom = 0
    t.vertical_anchor = MSO_ANCHOR.MIDDLE
    t.word_wrap = False
    t.text = value
    for p in t.paragraphs:
        p.alignment = PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
        font(p.font, size, color, bold, italic)
    return shape


def columns(slide, rect, name, periods, values, companies=None):
    data = CategoryChartData()
    data.categories = periods
    fmt = '"$"#,##0' if companies else '0.0%'
    data.add_series(name, values, fmt)
    chart = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, *map(px, rect), data).chart
    chart.has_legend = chart.has_title = False
    y = chart.value_axis
    y.has_major_gridlines = y.visible = False
    y.minimum_scale, y.maximum_scale = 0, 6400 if companies else .145
    x = chart.category_axis
    x.format.line.color.rgb = rgb('8C909A')
    x.format.line.width = px(.8)
    x.major_tick_mark = XL_TICK_MARK.NONE
    font(x.tick_labels.font, 10.8 if companies else 15, bold=False)
    plot = chart.plots[0]
    plot.gap_width = 14 if companies else 69
    plot.vary_by_categories = False
    plot.has_data_labels = True
    labels = plot.data_labels
    labels.show_value = True
    labels.number_format = fmt
    labels.position = XL_DATA_LABEL_POSITION.OUTSIDE_END
    font(labels.font, 11.1 if companies else 15)
    paint(chart.series[0].format.fill, INK)
    if companies:
        for i, point in enumerate(chart.series[0].points):
            paint(point.format.fill, PALETTE[i//4])
        # Disambiguate repeated periods when the analyst opens Edit Data.
        part = chart.part.chart_workbook.xlsx_part
        book = load_workbook(BytesIO(part.blob))
        for i, company in enumerate(['Company'] + companies, 1):
            book.active.cell(i, 3, company)
        book.active.column_dimensions['C'].width = 30
        buf = BytesIO()
        book.save(buf)
        part.blob = buf.getvalue()


def build():
    work = STUDIO/'cross'
    with (work/'penske-context.csv').open() as file:
        rows = list(csv.DictReader(file))
    assets = {a['id']:a for a in json.loads((STUDIO/'assets.json').read_text())}
    page = json.loads((work/'packet.json').read_text())['pages'][9]
    text = ' '.join(page['text'].split()).replace('GrossMarginandGross', 'Gross Margin and Gross')
    note = re.search(r'Management clarified.*?08/14/2026', text).group()
    source = assets[rows[0]['asset_id']]
    if sha256((ROOT/source['source']).read_bytes()).hexdigest() != page['sha256']:
        raise ValueError('Changed reference')
    sector, title, margin, profit = re.search(r'(Retail Automotive) (.*?) (PAG Gross Margin.*?) (Gross Profit.*?) Source:', text).groups()
    deck = Presentation()
    deck.slide_width, deck.slide_height = px(1056), px(816)
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    label(slide, (56,14,800,36), sector, 29, PALETTE[1], italic=True)
    label(slide, (56,45,950,36), title, 29)
    for y, heading in [(142,margin), (436,profit)]:
        label(slide, (46,y,959,34), heading, 16, 'FFFFFF', fill=INK)
    label(slide, (46,184,959,34), 'Management proposes a new vehicle gross margin of 8.5% for 2026 and 8.0% for 2027–2031¹', 15, center=True, fill='DDEFE9')
    # These observations were checked on the original image. OCR drops the margins.
    columns(slide, (44,229,968,192), margin, PERIODS+['2026B'], [.11,.095,.09,.087,.085])
    label(slide, (5,478,48,34), '’23–’25\nCAGR', 12, italic=True, center=True)
    values = []
    for j, (row, color) in enumerate(zip(rows, PALETTE, strict=True)):
        numbers = [int(row[p][1:].replace(',', '')) for p in PERIODS]
        values.extend(numbers)
        rate = 100*((numbers[2]/numbers[0])**.5-1)
        if row['2023–25 CAGR'] != f'({-rate:.1f}%)':
            raise ValueError('Mismatch in annual growth')
        x = 138+j*157
        label(slide, (x-34,480,68,30), row['2023–25 CAGR'], 13, center=True, fill='F3F5F7', stroke=color)
        asset = assets[row['asset_id']]
        if asset['name'] != row['name'] or asset['sha256'] != page['sha256']:
            raise ValueError('Mismatched mark')
        w,h = asset['size']
        pic = slide.shapes.add_picture(str(ROOT/asset['image']), px(x-w/2), px(733-h/2), px(w), px(h))
        pic.name = row['name']
        pic._element.nvPicPr.cNvPr.set('descr', row['name'])
    columns(slide, (40,513,980,196), profit, (PERIODS[:3]+['H1’26A'])*6, values, [r['name'] for r in rows for _ in PERIODS])
    src = label(slide, (46,767,700,15), 'Source: Company filings. Moelis materials for Penske Automotive Group, August 18, 2026, p. 9. SEC Exhibit 99(c)(4).', 10, bold=False)
    src.click_action.hyperlink.address = source['url']
    label(slide, (46,782,700,15), '1. '+note+'.', 10, bold=False)
    label(slide, (781,767,235,15), 'Preliminary management assumptions', 11, bold=False)
    out = STUDIO/'native'
    out.mkdir(exist_ok=True)
    deck.save(out/'Penske.pptx')


if __name__ == '__main__':
    build()
