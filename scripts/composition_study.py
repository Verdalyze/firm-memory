"""Barclays segment matrix and separate public mark routing diagnostics."""
from hashlib import sha256
import json

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE

from composition_panel import panel, text, rule
from native_trends import STUDIO, ROOT, paint, rgb, px
from native_rings import COLORS, BOOK

OUT = STUDIO/'composition'
PRISM = ROOT/'corpus/edgar/0001213900-26-114469/ea030984401ex99-c2'
SEG = ['812D85','008F90','009FDA']


def rect(slide,x,y,w,h,fill,outline=None):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,*map(px,[x,y,w,h]))
    s._element.xpath('./p:style/a:effectRef')[0].set('idx','0')
    paint(s.fill,fill)
    if outline:
        s.line.color.rgb = rgb(outline)
        s.line.width = px(1.2)
    else:
        s.line.fill.background()


def prism():
    packet = json.loads((OUT/'packet.json').read_text())
    page = packet['pages'][26]
    if sha256((PRISM/page['image']).read_bytes()).hexdigest() != page['sha256']:
        raise ValueError('Reference changed')
    data = json.loads((OUT/'prism.json').read_text())
    detail = packet['pages'][25]
    if sha256((PRISM/detail['image']).read_bytes()).hexdigest() != detail['sha256']:
        raise ValueError('Check segment detail on the preceding page')
    deck = Presentation()
    deck.slide_width, deck.slide_height = px(1650),px(1275)
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    text(slide,460,136,900,82,'Financial Breakdown by Segment',55,'101721',False)
    text(slide,111,241,140,22,'($ in millions)',15,bold=False)
    rect(slide,889,261,235,825,'F0F2F4')
    for j,period in enumerate(data['periods']):
        x = 301+j*235
        rect(slide,x-117,223,233,37,'006BC4')
        text(slide,x,241,232,35,period,23,'FFFFFF')
    for i,row in enumerate(data['rows']):
        top = 264+i*281
        rect(slide,47,top,123,260,'008FC9')
        text(slide,108,top+130,122,90,row['name'],24,'FFFFFF')
        if i:
            rule(slide,47,top-10,1593,top-10,'B6BFC6')
        for j,period in enumerate(data['periods']):
            x = 301+j*235
            panel(slide,x,[416,726,982][i],data['segments'],row['mix'][j],SEG,
                  row['name'].replace('\n',' ')+' '+period,f"${row['totals'][j]:,}",compact=True)
            for key,y in [('growth',top+37),('margin',top+(37 if i==2 else 68)),('pf',top+12)]:
                if key not in row or (key=='pf' and j!=4):
                    continue
                if key=='pf':
                    text(slide,x-77,y,84,22,'PF growth',13,bold=False)
                    vals = [None]+row[key]
                else:
                    vals = row[key][j]
                    if j==0:
                        text(slide,x-86,y,59,20,key.title(),13,bold=False)
                if vals:
                    for k,v in enumerate(vals):
                        if v is None:
                            continue
                        xx = x+(k-1)*56+(20 if j==0 else 0)
                        rect(slide,xx-22,y-10,44,20,'FFFFFF',SEG[2-k])
                        text(slide,xx,y,44,20,f'{v}%' if v>=0 else f'({-v}%)',12,bold=False)
    for j,name in enumerate(data['segments']):
        x = [545,808,1057][j]
        rect(slide,x,1103,45,21,SEG[j])
        text(slide,x+133,1113,170,24,name,16,bold=False)
    text(slide,825,1147,1540,25,'Segment shares, margins and growth rates exclude corporate allocations. Dollar totals inside the rings are net of corporate allocations.',19)
    text(slide,825,1176,1540,25,'Payables mix on p. 21 vs p. 20 differs for 2024A gross profit (8% vs 7%), 2025E gross profit (7% vs 8%) and 2027E adjusted EBITDA (5% vs 4%).',18,'813028',True)
    text(slide,825,1203,1540,23,'1. Pro forma 2025E includes full-year contributions from the acquisitions of Boom, DMS and Sila Money.',17,bold=False)
    rule(slide,47,1221,1603,1221,'008FC9')
    text(slide,825,1242,1550,32,'Source: Management forecasts in Barclays, Project Prism, preliminary valuation analysis, January 2026, pp. 20–21.',16,bold=False)
    deck.save(OUT/'Prism.pptx')


def routing():
    folder = STUDIO/'ihs'
    page = json.loads((folder/'packet.json').read_text())['pages'][2]
    marks = json.loads((folder/'logos/index.json').read_text())
    if marks['source'] != page['sha256'] or sha256((BOOK/page['image']).read_bytes()).hexdigest()!=page['sha256']:
        raise ValueError('Recheck public marks')
    logos = {m['name']:(folder/'logos'/m['image'],*m['size']) for m in marks['marks']}
    deck = Presentation()
    deck.slide_width,deck.slide_height = px(920),px(532)
    for n in range(4,13):
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        text(slide,460,35,900,42,f'Synthetic layout test only. {n} labels with 1% wedges.',24)
        panel(slide,460,276,list(logos)[:n],[101-n]+[1]*(n-1),COLORS+['D6AA58','824D67','6C8A7A'],'Fictional mix','Test only',logos=logos)
        text(slide,460,504,860,24,'Public logos from IHS, J.P. Morgan, printed page 2. Test allocations are fictional.',16,bold=False)
    deck.save(OUT/'Routing.pptx')


if __name__ == '__main__':
    prism()
    routing()
