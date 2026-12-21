"""Synthetic regression matrix derived from the clustered return chart in the CoolCo study."""
from itertools import product
import json
import re
import subprocess
import sys
from xml.etree import ElementTree as ET

import numpy as np
from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_AXIS_CROSSES, XL_DATA_LABEL_POSITION, XL_TICK_LABEL_POSITION
from pptx.util import Pt

from native_trends import STUDIO, paint, rgb, font

OUT = STUDIO/'negative'
MIXED = [(-.094,.102,.418,.208),(.158,-.696,.616,-.27),(-.381,.186,-.537,.455)]
INK = ['254D80','6A96D0','A66312']


def cases():
    for vertical,n,flag,repeat,cross,accounting in product((True,False),(1,2,3),('missing','false','true','first'),(False,True),('auto','zero'),(False,True)):
        if flag=='first' and n==1:
            continue
        yield dict(vertical=vertical,n=n,flag=flag,repeat=repeat,cross=cross,accounting=accounting)


def build():
    OUT.mkdir(exist_ok=True)
    deck = Presentation()
    deck.slide_width,deck.slide_height = Pt(740),Pt(440)
    for k,c in enumerate(cases(),1):
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        slide.shapes.add_textbox(Pt(22),Pt(5),Pt(680),Pt(25)).text = f'Synthetic return test {k}'
        data = CategoryChartData()
        data.categories = list('ABAB' if c['repeat'] else 'ABCD')
        fmt = '0.0%;(0.0%)' if c['accounting'] else '0.0%'
        for i,values in enumerate(MIXED[:c['n']]):
            data.add_series(f'Test {i+1}',values,fmt)
        kind = XL_CHART_TYPE.COLUMN_CLUSTERED if c['vertical'] else XL_CHART_TYPE.BAR_CLUSTERED
        chart = slide.shapes.add_chart(kind,Pt(30),Pt(48),Pt(680),Pt(370),data).chart
        chart.has_title = chart.has_legend = False
        axis = chart.value_axis
        axis.minimum_scale,axis.maximum_scale = -.90,.90
        axis.visible = axis.has_major_gridlines = False
        if c['cross']=='zero':
            axis.crosses = XL_AXIS_CROSSES.CUSTOM
        cat = chart.category_axis
        cat.tick_label_position = XL_TICK_LABEL_POSITION.LOW
        cat.format.line.color.rgb = rgb('A5008A')
        cat.format.line.width = Pt(1.6)
        plot = chart.plots[0]
        plot.gap_width = 90
        plot.has_data_labels = True
        labels = plot.data_labels
        labels.show_value = True
        labels.number_format = fmt
        labels.position = XL_DATA_LABEL_POSITION.OUTSIDE_END
        font(labels.font,13)
        for i,series in enumerate(chart.series):
            paint(series.format.fill,INK[i])
            if c['flag']=='first' and i==0:
                series.invert_if_negative = False
            elif c['flag'] in ('true','false'):
                series.invert_if_negative = c['flag']=='true'
    deck.save(OUT/'Stress.pptx')


def inspect():
    pdf = OUT/'Stress.pdf'
    pages = ET.fromstring(subprocess.check_output(['pdftotext','-bbox',str(pdf),'-'])).findall('.//{*}page')
    results = []
    for k,(c,page) in enumerate(zip(cases(),pages,strict=True),1):
        raster = np.asarray(Image.open(OUT/f'p-{k:03}.png').convert('RGB')).astype(int)
        horizontal = not c['vertical']
        # Normalize coordinates to increasing up or right.
        if horizontal:
            raster = raster.transpose(1,0,2)[::-1]
        magenta = (raster[:,:,0]>115)&(raster[:,:,1]<40)&(raster[:,:,2]>90)
        count = magenta.sum(axis=1)
        if count.max()<45:
            raise ValueError(f'Missing crossing on slide {k}')
        baseline = int(count.argmax())
        words = {}
        for word in page.findall('./{*}word'):
            s = word.text
            if '%' not in s:
                continue
            token = re.search(r'(\d+\.\d+)%',s)
            if token is None:
                continue
            x,y = [(float(word.attrib[a+'Min'])+float(word.attrib[a+'Max']))*.5 for a in 'xy']
            x,y = (y,740-x) if horizontal else (x,y)
            words[token[1]] = (s,x,y)
        for i,series in enumerate(MIXED[:c['n']]):
            for j,value in enumerate(series):
                row = dict(c,slide=k,series=i+1,category=j+1,negative=value<0)
                found = words.get(f'{abs(value)*100:.1f}')
                if not found:
                    results.append(dict(row,error='lost label'))
                    continue
                s,x,y = found
                sign = -1 if value<0 else 1
                correct = any(ch in s for ch in '(−-') == (value<0)
                color = list(bytes.fromhex(INK[i]))
                column = raster[:,round(x)]
                bars = np.where(np.max(abs(column-color),axis=1)<4)[0]
                extension = (baseline-bars)*sign
                if len(bars)<=2:
                    raise ValueError(f'No color match under label on page {k}')
                bar = np.median(extension)>0
                outside = bar and (baseline-y)*sign > extension.max()
                results.append(dict(row,token=s,sign=correct,bar=bool(bar),outside=bool(outside),
                                    label_side=bool((baseline-y)*sign>0)))
    if any('error' in r for r in results):
        raise ValueError('All labels must be extracted to score directions')
    (OUT/'results.json').write_text(json.dumps(results,indent=2))
    for flag in ('missing','true','false','first'):
        for negative in (True,False):
            rows = [r for r in results if r['flag']==flag and r['negative']==negative]
            print(flag,'loss' if negative else 'gain',len(rows),{q:sum(r.get(q,False) for r in rows) for q in ('sign','bar','label_side','outside')})

    fixed = [r for r in results if r['flag']=='false']
    if len(fixed)!=384 or not all(r['sign'] and r['outside'] and r['label_side'] for r in fixed):
        raise SystemExit('Inspect fixed-series renderings before using this exporter')


if __name__=='__main__':
    (build if sys.argv[1]=='build' else inspect)()
