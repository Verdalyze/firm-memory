"""Utz open-reference study. Compare a manually read timeline to the original cell colors."""
from datetime import date, timedelta
import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Pt

from reference_book import prepare

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT/'corpus/edgar/0001193125-26-362085/d75151dex9916cxiii'
OUT = ROOT/'corpus/research/studio/milestones'
BLUE, LIME, SPAN, PALE, WHITE = '1F6483','8AAB1E','AED9EC','E4F2D9','FFFFFF'
WIDTH = 756/25
DATES = [date(2026,6,15)+timedelta(days=i) for i in range(33) if i%7<5]


def verify(rendered=None):
    doc = prepare(BOOK/'exhibit.htm',[4])
    if doc != json.loads((OUT/'packet.json').read_text()):
        raise ValueError('Recheck source packet')
    page = doc['pages'][3]
    if json.loads((OUT/'marks/index.json').read_text())['source'] != page['sha256']:
        raise ValueError('Recheck source marks')
    groups = json.loads((OUT/'ledger.json').read_text())
    if [len(g[1]) for g in groups] != [5,4,5,3,3]:
        raise ValueError('Expected five source groups and 20 rows')
    with Image.open(rendered or BOOK/page['image']) as img:
        y = 231
        skipped = 0
        for i,(_,tasks) in enumerate(groups):
            for name,start,end,diamond in tasks:
                if not 0<=start<=end<len(DATES):
                    raise ValueError('Invalid task dates')
                for j in range(25):
                    x = int(444+(j+0.5)*WIDTH)
                    # The original speech bubble obscures one part of the document schedule.
                    if 990<=x<=1144 and 600<=y+8<=650:
                        skipped += 1
                        continue
                    expected = WHITE
                    if start<=j<=end:
                        expected = PALE if i==4 else SPAN
                        if diamond and j==end:
                            expected = LIME if i==4 else BLUE
                    actual = img.getpixel((x-7,y+7))
                    if max(abs(a-b) for a,b in zip(bytes.fromhex(expected),actual))>34:
                        raise ValueError((name,DATES[j],actual,expected))
                y += 30
            y += 6
    print('Verified cells',500-skipped,'Manual review',skipped)
    return groups,page


def pt(v):
    return Pt(v*0.63)


def canvas(deck,title):
    slide = deck.slides.add_slide(deck.slide_layouts[6])

    def fill(shape,color):
        shape.fill.solid()
        shape.fill.fore_color.rgb = RGBColor.from_string(color)
        shape.line.fill.background()
        shape._element.xpath('p:style/a:effectRef')[0].set('idx','0')
        return shape

    def block(x,y,w,h,color,kind=MSO_SHAPE.RECTANGLE):
        return fill(slide.shapes.add_shape(kind,pt(x),pt(y),pt(w),pt(h)),color)

    def text(x,y,w,s,size=11,color='111111',bold=False,center=False):
        lines = s.split('|')
        h = size*1.28*len(lines)
        f = slide.shapes.add_textbox(pt(x),pt(y-h/2),pt(w),pt(h)).text_frame
        f.margin_left = f.margin_right = f.margin_top = f.margin_bottom = 0
        f.auto_size = None
        f.word_wrap = False
        f.vertical_anchor = MSO_ANCHOR.MIDDLE
        for i,line in enumerate(lines):
            p = f.add_paragraph() if i else f.paragraphs[0]
            p.text = line
            p.alignment = PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
            p.line_spacing = pt(size*1.28)
            p.space_before = p.space_after = 0
            p.font.name,p.font.size,p.font.bold = 'Carlito',pt(size),bold
            p.font.color.rgb = RGBColor.from_string(color)

    block(0,0,1258,129,LIME)
    text(57,88,980,title,35,WHITE,True)
    for m in json.loads((OUT/'marks/index.json').read_text())['marks']:
        x,y,r,b = m['box']
        pic = slide.shapes.add_picture(str(OUT/'marks'/m['image']),pt(x),pt(y),pt(r-x),pt(b-y))
        pic.name = m['name']
        pic._element.nvPicPr.cNvPr.set('descr',pic.name)

    return slide,fill,block,text


def build():
    groups,page = verify()
    deck = Presentation()
    deck.slide_width,deck.slide_height = pt(1258),pt(972)
    slide,fill,block,text = canvas(deck,page['text'].split('15-Jun')[0])
    for j,d in enumerate(DATES):
        x = 444+j*WIDTH
        if j%5==0:
            block(x,200,5*WIDTH-1,15,'505050')
            text(x,207,5*WIDTH,f'{d.day}-{d.strftime("%b")}',11,WHITE,True,True)
        block(x,215,WIDTH-0.65,11,'EDEDED')
        text(x,220,WIDTH,str(d.day),10.5,'111111',True,True)
    y = 231
    for i,(group,tasks) in enumerate(groups):
        h = 30*len(tasks)
        color = LIME if i==4 else BLUE
        block(57,y,84,h,color)
        text(57,y+h/2,84,group,11,WHITE,True,True)
        for r,(name,start,end,diamond) in enumerate(tasks):
            top = y+r*30
            text(150,top+15,291,name)
            span = end-start+1-int(diamond)
            if span:
                bar = block(444+start*WIDTH,top,WIDTH*span,30,PALE if i==4 else SPAN)
                bar.name = f'{name}  {DATES[start]} to {DATES[start+span-1]}'
            if diamond:
                left = 444+end*WIDTH
                block(left,top,WIDTH,30,color)
                mark = block(left+10.5,top+10.5,9,9,WHITE,MSO_SHAPE.DIAMOND)
                mark.name = f'{name}  {DATES[end]}'
        for j in range(26):
            block(444+j*WIDTH,y,0.65,h,'DDDDDD')
        for j in range(len(tasks)+1):
            block(141,y+j*30,1059,0.65,'DDDDDD')
        y += h+5.25
    block(992,604,136,36,'665A4E',MSO_SHAPE.ROUNDED_RECTANGLE)
    builder = slide.shapes.build_freeform(1117,631,scale=pt(1))
    builder.add_line_segments([(1125,622),(1143,645)],close=True)
    fill(builder.convert_to_shape(),'665A4E')
    text(992,622,136,'Agreed at signing,|executed at closing',12,WHITE,True,True)
    text(28,929,20,'2',18)
    text(150,930,811,'Reference reconstruction     /     Utz Brands, Project Go West, June 15, 2026. Illustrative schedule. The closing analysis assumes a July 17 announcement.',11,'535353')
    return deck


if __name__=='__main__':
    build().save(OUT/'Signing.pptx')
