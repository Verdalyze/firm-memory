"""Open-reference alternatives. Preserve original local exports as controls."""
from hashlib import sha256
import json
import os
import subprocess

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE

from scripts.native_trends import label, paint, px, rgb
from scripts.studio_finish import replace
from scripts.studio_modern_review import ROOT, STUDIO

OUT = STUDIO/'alignment'


def historical():
    directory = STUDIO/'markaudit'
    chosen = json.loads((directory/'historical.json').read_text())
    deck = Presentation(STUDIO/'finish/Personalis.pptx')
    slide = deck.slides[0]
    # The replacement versions have different frames. Recover the historical aspect first.
    base = Presentation(STUDIO/'modern/Matrix.pptx')
    boxes = {obj.name:obj for obj in base.slides[0].shapes if obj.shape_type==13}
    for obj in slide.shapes:
        if obj.shape_type!=13 or obj.name not in chosen:
            continue
        item = chosen.pop(obj.name)
        path = directory/item['file']
        if path.parent!=directory or sha256((ROOT/'corpus/edgar'/item['source']).read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError(obj.name)
        orig = boxes[obj.name]
        obj.left,obj.top,obj.width,obj.height = orig.left,orig.top,orig.width,orig.height
        replace(slide,obj,path,historical=True)
    if chosen:
        raise ValueError('Unresolved mark')
    deck.save(OUT/'Personalis.pptx')


def concentration():
    deck = Presentation(STUDIO/'finish/IHS Towers.pptx')
    slide = deck.slides[0]
    shapes = list(slide.shapes)
    if len(shapes)!=81 or not shapes[67].text.startswith('How much'):
        raise ValueError('Review IHS shape groups')
    blue = '1B7C96'
    for obj in shapes[:2]:
        obj.top += px(52)
    p = shapes[1].text_frame.paragraphs[0]
    p.font.color.rgb = rgb('885C34')
    p.font.italic = True
    for obj in shapes[2:66]:
        obj.top += px(76 if obj.top<px(190) else 117)
        if obj.has_chart:
            chart = obj.chart
            chart._chartSpace.xpath('//c:holeSize')[0].set('val','75')
            for point,color in zip(chart.series[0].points,[blue,'E06D21','061C35','A15A9C','31825D','B54D3D','6E8FB0','C39B42','9CBAC4']):
                paint(point.format.fill,color)
            if len(chart.series[0].points)==6:
                paint(chart.series[0].points[4].format.fill,'B54D3D')
                paint(chart.series[0].points[5].format.fill,'31825D')
        if obj.has_text_frame and obj.text in ['62%','26%','59%']:
            obj.text_frame.paragraphs[0].font.color.rgb = rgb(blue)
    # The analyst's range is a derived constraint. Keep it beside its two inputs.
    for obj in shapes[66:79]:
        slide.shapes._spTree.remove(obj._element)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,*map(px,(56,735,1488,65)))
    paint(bar.fill,blue)
    bar.line.fill.background()
    bar._element.xpath('p:style/a:effectRef')[0].set('idx','0')
    label(slide,(56,735,1488,65),'MTN was the largest customer (62% of revenue) and shareholder (26% of equity). Nigeria accounted for 59% of revenue.\nRevenue from MTN in Nigeria could account for 21% to 59% of the group total.',21,'FFFFFF',False,center=True)
    shapes[79].text_frame.paragraphs[0].runs[0].text = 'At most 41% of revenue could come from MTN outside Nigeria. The exhibit gives no customer split by country. Shares are rounded and equity totals 99%.'
    deck.save(OUT/'IHS.pptx')


def footprint():
    deck = Presentation(STUDIO/'geo/VICI.pptx')
    slide = deck.slides[0]
    objects = list(slide.shapes)
    if len(objects)!=58 or not objects[51].has_chart:
        raise ValueError('Review geography shape groups')
    for obj in objects[4:49]:
        obj.top += px(145)
    for obj in objects[49:55]:
        obj.top -= px(584)
    objects[3].top = px(365)
    objects[50].text_frame.paragraphs[0].font.bold=False
    deck.save(OUT/'Footprint.pptx')


def build():
    OUT.mkdir(exist_ok=True)
    historical()
    concentration()
    footprint()
    subprocess.run(['soffice',f'-env:UserInstallation=file:///tmp/fm-align-{os.getpid()}',
                    '--headless','--convert-to','pdf','--outdir',OUT,OUT/'IHS.pptx',
                    OUT/'Footprint.pptx',OUT/'Personalis.pptx',OUT/'Scenario.pptx'],check=True)


if __name__=='__main__':
    build()
