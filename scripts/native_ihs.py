"""Open-reference IHS study. Use only the local reviewed image and the full packet."""
import argparse
import json
from hashlib import sha256

from pptx import Presentation
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import PP_ALIGN

from native_trends import STUDIO, ROOT, label, paint, px, rgb

OUT = STUDIO/'ihs'
BOOK = ROOT/'corpus/edgar/0001104659-26-063825/tm2611054d2_ex99-c3'
INK = '162F44'
BLUE = '006864'
GRAY = '496172'


def bounds(a, b):
    if not (0 <= a <= 100 and 0 <= b <= 100):
        raise ValueError('Invalid percentages')
    return max(0,a+b-100), min(a,b)


def build(alternate=False, *, final=False):
    alternate = alternate or final
    ink, accent, gray = ('232646','904211','414664') if alternate else (INK,BLUE,GRAY)
    packet = json.loads((OUT/'packet.json').read_text())
    page = packet['pages'][2]
    marks = json.loads((OUT/'logos/index.json').read_text())
    if marks['source'] != page['sha256'] or page['sha256'] != sha256((BOOK/page['image']).read_bytes()).hexdigest():
        raise ValueError('Recheck reviewed source')
    logos = {m['id']:m for m in marks['marks']}
    lines = page['text'].splitlines()
    shares = [int(v[:-1]) for v in ' '.join(lines[5:22]).split() if v.endswith('%') and v[:-1].isdigit()]
    if shares != [62,15,7,7,2,2,1,1,3,59,30,11,26,19,6,5,3,40]:
        raise ValueError('Recheck annotations against original')
    customer, country, equity = shares[0],shares[9],shares[12]
    low, high = bounds(customer,country)
    deck = Presentation()
    deck.slide_width, deck.slide_height = px(1440),px(810)
    slide = deck.slides.add_slide(deck.slide_layouts[6])

    def palette(code):
        if not alternate:
            return code
        return {INK:ink,BLUE:accent,GRAY:gray,'5A8192':'444F83','94ACBA':'929AB7','E4ECEC':'EEEFF5','ADC1C6':'ADB0C3'}.get(code,code)


    def text(x,y,w,h,value,size,color=INK,bold=False,serif=False,align='l'):
        shape = label(slide,(x,y,w,h),value,size,palette(color),bold)
        for p in shape.text_frame.paragraphs:
            if alternate:
                p.font.name = 'Rubik'
            elif serif:
                p.font.name = 'Georgia'
            p.alignment = {'l':PP_ALIGN.LEFT,'r':PP_ALIGN.RIGHT,'c':PP_ALIGN.CENTER}[align]
        return shape

    def rule(x,y,x2,y2,color='ADC1C6'):
        line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,*map(px,[x,y,x2,y2]))
        line._element.xpath('./p:style/a:effectRef')[0].set('idx','0')
        line.line.color.rgb = rgb(palette(color))
        line.line.width = px(1)

    def block(x,y,w,h,color):
        rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,*map(px,[x,y,w,h]))
        rect._element.xpath('./p:style/a:effectRef')[0].set('idx','0')
        paint(rect.fill,palette(color))
        rect.line.fill.background()

    text(55,22,1324,62,lines[1].replace(' Snapshot',' snapshot'),41,serif=True)
    rule(55,98,1385,98,INK)
    text(55,123,820,34,'What share of IHS revenue could come from MTN in Nigeria?',24,bold=True)
    if final:
        text(53,164,400,84,f'{low}% to {high}%',66,BLUE)
        text(459,175,425,32,'Bounds from reported shares',23,bold=True)
        text(459,210,425,32,'The exhibit omits the actual overlap.',21,GRAY)
        text(55,262,835,65,'In Q3 2025, MTN accounted for 62% of group revenue, including Latin America.\nNigeria accounted for 59% of group revenue across all customers.',20)
        text(55,326,835,32,f'MTN was also the largest shareholder, with a {equity}% stake in IHS.',20,bold=True)
        text(55,372,835,32,'IHS revenue from MTN in Nigeria as a share of group revenue',21,bold=True)
        text(55,445,100,43,'Minimum',17,bold=True)
        text(55,531,100,43,'Maximum',17,bold=True)
    else:
        text(50,158,825,98,f'About {low}% to {high}%',80,BLUE,serif=True)
        text(55,274,815,63,'MTN accounted for 62% of group revenue in Q3 2025, including Latin America.\nNigeria accounted for 59%. The exhibit gives no customer split by country.',21)
        text(55,360,860,32,'Two ways to allocate the same quarterly revenue',21,bold=True)
    start, unit = (155,7) if final else (55,8)
    split = start + unit*country
    text(start,410,unit*country,22,'Nigeria   59%',16,GRAY,True,align='c')
    text(split,410,unit*(100-country),22,'Outside Nigeria   41%',16,GRAY,True,align='c')
    for y,overlap in [(445,low),(531,high)]:
        widths = [overlap,country-overlap,customer-overlap,100-customer-country+overlap]
        x = start
        for v,col,who,fg in zip(widths,[BLUE,'E4ECEC','5A8192','E4ECEC'],
                                ['MTN','Others','MTN','Others'],['FFFFFF',INK,'FFFFFF',INK]):
            if v:
                block(x,y,unit*v-1,43,col)
                if v >= 15:
                    text(x,y,unit*v,43,f'{who}  {v}%',17,fg,True,align='c')
                else:
                    rule(x+unit*v/2,y+43,x+unit*v/2,y+52,INK)
                    text(x-19,y+52,90,24,f'{who}  {v}%',15,GRAY,True)
                x += unit*v
    rule(split,436,split,574,INK)
    text(55,623,834,80,'At most 41% of group revenue could come from MTN outside Nigeria.\nThat leaves at least 21% inside Nigeria. The upper limit assumes MTN\naccounts for all Nigerian revenue.',20)
    rule(906,120,906,712)
    cursor = 0
    for y,header,names in [(116,'Revenue by customer',['mtn','airtel','tim','orange','vivo','claro','telkom','nine','Other']),
                            (394,'Revenue by region',['Nigeria','SSA','Latin America']),
                            (511,'Shareholders',['mtn','wendel','kic','gic','ifc','Other'])]:
        text(949,y,318,26,header,20,bold=True)
        text(1245,y,140,26,'Q3 2025',15,GRAY,align='r')
        rule(949,y+32,1385,y+32)
        for j,name in enumerate(names):
            v = shares[cursor]
            cursor += 1
            row = y+38+j*26
            if name in logos:
                m = logos[name]
                w,h = m['size']
                scale = min(95/w,23/h,1)
                pic = slide.shapes.add_picture(str(OUT/'logos'/m['image']),px(949),px(row+13-h*scale/2),px(w*scale),px(h*scale))
                if name == 'nine':
                    text(971,row,90,26,m['name'],14)
                pic.name = m['name']
                pic._element.nvPicPr.cNvPr.set('descr',m['name'])
            else:
                text(949,row,120,26,name,15)
            block(1081,row+8,3.7*v,10,BLUE if j==0 else '94ACBA')
            text(1322,row,63,26,f'{v}%',16,INK,True,align='r')
    rule(55,728,1385,728,INK)
    note = ('The bounds use rounded revenue shares and assume the same group revenue total for both breakdowns. Ownership shares total 99% as reported.'
            if final else f'MTN was the largest shareholder at {equity}%. The reported ownership shares total 99% as displayed. The overlap bounds use the displayed revenue shares alone.')
    text(55,737,1340,20,note,14,GRAY)
    text(55,759,1340,20,'Source: J.P. Morgan, Project Mango, 16 February 2026, p. 2. IHS Q3 2025 investor presentation, management and FactSet. Overlap analysis by Firm Memory.',14,GRAY)
    text(55,780,1340,20,'The bank viewed an acquisition by MTN as a way to bring infrastructure in-house while consolidating Nigerian exposure and governance control.',14,GRAY)
    deck.save(OUT/('IHS-Final.pptx' if final else 'IHS-Alt.pptx' if alternate else 'IHS.pptx'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--final', action='store_true', help='Build only the annotated IHS-Final.pptx')
    if parser.parse_args().final:
        build(final=True)
    else:
        build()
        build(True)
