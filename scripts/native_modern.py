"""Alternate editorial layout for the same open-reference Penske exhibit."""
import argparse
from statistics import median

from pptx.enum.shapes import MSO_CONNECTOR

from native_trends import STUDIO, PERIODS, build, label, paint, px, rgb
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx import Presentation

TEAL = '00675B'
INK = '162C38'
GRAY = '485F68'


def modern(revision=False):
    original = STUDIO/'native/Penske.pptx'
    if not original.is_file():
        build()
    deck = Presentation(original)
    deck.slide_width, deck.slide_height = px(1440), px(810)
    slide = deck.slides[0]
    title = slide.shapes[1].text
    notes = slide.shapes[-3].text, slide.shapes[-2].text
    url = slide.shapes[-3].click_action.hyperlink.address
    pictures = [s for s in slide.shapes if s.shape_type == MSO_SHAPE_TYPE.PICTURE]
    panels = [s for s in slide.shapes if s.has_chart]
    # Reuse the validated native charts and marks. Recompose the remaining elements.
    for shape in list(slide.shapes):
        if not shape.has_chart and shape.shape_type != MSO_SHAPE_TYPE.PICTURE:
            slide.shapes._spTree.remove(shape._element)
    if [c.label for c in panels[1].chart.plots[0].categories][:3] != PERIODS[:3]:
        raise ValueError('Check annual periods')
    amounts = panels[1].chart.series[0].values
    rates = [(amounts[i+2]/amounts[i])**.5-1 for i in range(0,24,4)]
    if rates[0] <= max(rates[1:]) or max(rates) >= 0:
        raise ValueError('Revisit peer conclusion')
    margin = (45,142,615,166) if revision else (45,150,615,207)
    for panel, frame in zip(panels,[margin,(33,441,1374,229)]):
        panel.left, panel.top, panel.width, panel.height = map(px,frame)
        chart = panel.chart
        if revision:
            chart.category_axis.tick_labels.font.name = 'Liberation Sans'
            chart.plots[0].data_labels.font.name = 'Liberation Sans'
        chart.category_axis.tick_labels.font.size = px(13)
        chart.plots[0].data_labels.font.size = px(14 if panel == panels[1] else 16)
        chart.plots[0].data_labels.font.color.rgb = rgb(INK)
    top = panels[0].chart.series[0]
    for i,p in enumerate(top.points):
        paint(p.format.fill, TEAL if i < 4 else '8ABFB2')
    panels[1].chart.value_axis.maximum_scale = 7400
    bottom = panels[1].chart.series[0]
    for i,p in enumerate(bottom.points):
        paint(p.format.fill,TEAL if i < 4 else '91A6AE')
    for y in [91,373,746]:
        rule = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, px(55),px(y),px(1385),px(y))
        rule.line.width = px(1)
        rule.line.color.rgb = rgb('AABABA')
    if revision:
        # Measured gap centers on the 1440px LibreOffice render. Stop before period labels.
        for x in [280,500,720,940,1160]:
            divider = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, px(x),px(429),px(x),px(642))
            divider._element.xpath('./p:style/a:effectRef')[0].set('idx','0')
            divider.line.width = px(1)
            divider.line.color.rgb = rgb('BDCBCD')
    def text(x,y,w,h,value,size,color=INK,bold=False,serif=False,center=False):
        s = label(slide,(x,y,w,h),value,size,color,bold,center=center)
        for p in s.text_frame.paragraphs:
            if revision:
                p.font.name = 'Noto Serif' if serif else 'Liberation Sans'
            elif serif:
                p.font.name = 'Georgia'
        return s
    text(55,19,1330,59,title,43,serif=True)
    text(55,107,620,33,'Penske gross margin',23,bold=True)
    text(704,108,681,32,'Gross profit per new vehicle, 2023 to 2025',19,TEAL,True)
    text(704,150,681,77,'Penske recorded the smallest annual\ndecline among the six dealers.',31,serif=True)
    text(704,235,681,56,f'Gross profit per unit fell {-rates[0]:.1%} a year at Penske, compared with\na median decline of {-median(rates[1:]):.1%} across the other five dealers.',20)
    if revision:
        text(55,312,623,49,'Management proposed an 8.5% gross margin for 2026 and 8.0%\nfor 2027 to 2031.¹ The first half of 2026 came in at 8.7%.',17,GRAY)
    else:
        text(704,305,681,50,'Management proposed an 8.5% gross margin for 2026 and 8.0%\nfor 2027 to 2031.¹ The first half of 2026 came in at 8.7%.',18,GRAY)
    text(55,385,650,34,'Gross profit per new vehicle',23,bold=True)
    if revision:
        text(1087,390,300,26,'2023–25 CAGR excludes H1 2026.',16,GRAY)
    else:
        text(1050,390,341,26,'Growth rates exclude the interim period.',16,GRAY)
    for j,(pic,rate) in enumerate(zip(pictures,rates,strict=True)):
        center = 60+(j+.5)*220
        pic.left, pic.top = px(center)-pic.width//2, px(709)-pic.height//2
        text(center-100,426,200,31,f'({-rate:.1%}) CAGR',17,TEAL if j==0 else GRAY,True,center=True).name = 'CAGR'
    text(55,756,1070,19,notes[0],12,GRAY).click_action.hyperlink.address = url
    text(55,775,1090,19,notes[1],12,GRAY)
    text(1125,756,270,19,'Preliminary management assumptions',13,GRAY)
    deck.save(original.with_name('Modern2.pptx' if revision else 'Modern.pptx'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--revision', action='store_true')
    modern(parser.parse_args().revision)
