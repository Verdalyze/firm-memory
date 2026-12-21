"""Public VICI footprint study. Original map, independent property pictures and editable rent chart."""
from hashlib import sha256
import json
import re


from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.text import PP_ALIGN

from native_trends import ROOT, STUDIO, label, paint, px
from composition_panel import rule

OUT = STUDIO/'geo'
BOOK = ROOT/'corpus/edgar/0001193125-25-310152/d63318dex99c3'
BLUE = '003D68'
INK = '172936'


def property_label(name):
    if len(name)<=20:
        return name
    # Keep city names and parenthetical counts together in the two photo keys.
    break_at = next((x for x in [' at ', ' in ', ' Council ', ' Kansas ', ' Bossier ',
                                 ' St. ', ' Atlantic ', ' Southern ', ' Caruthersville', ' ('] if x in name),None)
    if break_at is None:
        raise ValueError('Check long property label')
    return name.replace(break_at,'\n'+break_at[1:],1)


def build():
    packet = json.loads((OUT/'packet.json').read_text())
    page = packet['pages'][4]
    index = json.loads((OUT/'images/index.json').read_text())
    if page['sha256']!=index['source'] or sha256((BOOK/page['image']).read_bytes()).hexdigest()!=index['source']:
        raise ValueError('Reference image changed')
    source = ' '.join(page['text'].split())
    photos = index['marks'][:-1]
    if len(photos)!=22 or ' '.join(m['name'] for m in photos) not in source:
        raise ValueError('Verify property names and ordering')
    gaming,province,regional,vegas,abroad,other,both = map(int,re.findall(r'\d+',source.split(photos[0]['name'])[0].replace('(1)','')))
    deck = Presentation()
    deck.slide_width,deck.slide_height = px(1400),px(1080)
    slide = deck.slides.add_slide(deck.slide_layouts[6])

    def txt(x,y,w,h,s,size,color=INK,bold=False,align=PP_ALIGN.LEFT):
        sh = label(slide,(x,y,w,h),s,size,color,bold)
        for p in sh.text_frame.paragraphs:
            p.font.name = 'Liberation Sans'
            p.alignment = align
        return sh

    def picture(mark,x,y,w):
        pic = slide.shapes.add_picture(str(OUT/'images'/mark['image']),px(x),px(y),px(w))
        pic.name = mark['name']
        pic._element.nvPicPr.cNvPr.set('descr',mark['name'])

    txt(47,46,1306,64,source.split(' •')[0],46)
    txt(49,124,1310,39,f'VICI’s portfolio spans {gaming+other-both} U.S. states and one Canadian province.',28,BLUE,True)
    txt(49,168,1310,31,f'Gaming properties cover {gaming} states and Alberta. Other experiential properties cover {other} states, including {both} with gaming.',21)
    rule(slide,49,219,1351,219,'A4B8C6')
    picture(index['marks'][-1],310,270,780)
    for i,mark in enumerate(photos):
        y = 240 + (i%11)*50
        picture(mark,250 if i<11 else 1105,y,44)
        txt(35 if i<11 else 1160,y,201 if i<11 else 208,44,property_label(mark['name']),17,
            align=PP_ALIGN.RIGHT if i<11 else PP_ALIGN.LEFT)
    rule(slide,49,804,1351,804,'A4B8C6')
    txt(49,821,1300,38,'Las Vegas accounted for nearly half of VICI’s contractual gaming rent',26,BLUE,True)
    data = CategoryChartData()
    data.categories = ['Gaming rent']
    for name,v in zip(['Regional','Las Vegas','International'],[regional,vegas,abroad]):
        data.add_series(name,[v/100],'0%')
    chart = slide.shapes.add_chart(XL_CHART_TYPE.BAR_STACKED,*map(px,[28,864,1236,68]),data).chart
    chart.has_legend = chart.has_title = False
    chart.category_axis.visible = chart.value_axis.visible = chart.value_axis.has_major_gridlines = False
    chart.value_axis.minimum_scale, chart.value_axis.maximum_scale = 0,1
    chart.plots[0].gap_width = 20
    chart.plots[0].overlap = 100
    for series,color in zip(chart.series,[BLUE,'297D84','C57328']):
        paint(series.format.fill,color)
        series.format.line.fill.background()
    txt(51,875,603,44,f'Regional   {regional}%',20,'FFFFFF',True,PP_ALIGN.CENTER)
    txt(655,875,565,44,f'Las Vegas   {vegas}%',20,'FFFFFF',True,PP_ALIGN.CENTER)
    txt(1244,870,136,54,f'International\n{abroad}%',16,INK,True,PP_ALIGN.CENTER)
    txt(49,946,1310,27,'Rent as of September 1, 2025. The split between Las Vegas and regional assets uses internal property allocations under the MGM Master Lease.',16)
    txt(49,973,1310,27,'Photos identify selected properties and brands. The state count removes the overlap between gaming and other experiential properties.',16)
    note = txt(49,1010,1310,27,'Source: Company filings and investor presentations. Map and photographs from Macquarie Capital, Golden Entertainment materials, October 23, 2025, p. 5.',15)
    note.click_action.hyperlink.address = 'https://www.sec.gov/Archives/edgar/data/1071255/000119312525310152/d63318dex99c3.htm'
    deck.save(OUT/'VICI.pptx')


if __name__=='__main__':
    build()
