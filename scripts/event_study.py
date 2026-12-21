"""Open-reference Accelerant trial with the filed trajectories and native date captions."""
from datetime import date

import json
from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.util import Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

from reference_book import prepare

ROOT=Path(__file__).resolve().parents[1]
BOOK=ROOT/'corpus/edgar/0001104659-26-120740/tm2628180d1_ex99-ciii'
OUT=ROOT/'corpus/research/studio/events'
RESULTS=[
    ('2025-08-28',152,202,'Second-Quarter-2025'),
    ('2025-11-12',330,426,'Third-Quarter-2025'),
    ('2026-02-26',563,452,'Unaudited-Preliminary-Fourth-Quarter-and-Full-Year-2025-Financial'),
    ('2026-03-19',609,438,'Fourth-Quarter-and-Full-Year-2025'),
    ('2026-05-13',737,427,'First-Quarter-2026')]
OTHER=[(72,308),(185,344),(638,416),(836,411),(845,423),(869,416),(905,398)]
TEAL,ORANGE,GREY,BLACK,MAROON='24AEB0','C65723','545A68','121212','65223A'


def check():
    doc=prepare(BOOK/'exhibit.htm',[28])
    if doc!=json.loads((OUT/'packet.json').read_text()):
        raise ValueError('Re-extract the book')
    page=doc['pages'][27]
    crops=json.loads((OUT/'verified/index.json').read_text())
    if crops['source']!=page['sha256']:
        raise ValueError('Recheck crop source')
    with Image.open(BOOK/page['image']) as img:
        for record in crops['marks']:
            with Image.open(OUT/'verified'/record['image']) as crop:
                original=img.crop(record['box'])
                if original.size!=crop.size:
                    raise ValueError('Crop dimensions differ')
                # macOS sips and PIL can decode the JPEG slightly differently.
                from PIL import ImageChops,ImageStat
                delta=ImageStat.Stat(ImageChops.difference(original,crop.convert('RGB')))
                if max(delta.mean)>1:
                    raise ValueError('Crop pixels differ')
        start,end=date(2025,7,24),date(2026,8,10)
        for stamp,x,y,_ in RESULTS:
            r,g,b=img.getpixel((x,y))
            xp=75+860*(date.fromisoformat(stamp)-start)/(end-start)
            if r>90 or min(g,b)<120 or abs(xp-x)>6:
                raise ValueError('Review earnings date or marker')
            print(stamp,round(x-xp,2))
        for xy in OTHER:
            r,g,b=img.getpixel(xy)
            if r<140 or g>135 or b>100:
                raise ValueError(('Review event',xy))
    return page['text'].splitlines(),crops['marks']


def build():
    t,marks=check()
    deck=Presentation()
    deck.slide_width,deck.slide_height=Pt(999),Pt(750)
    slide=deck.slides.add_slide(deck.slide_layouts[6])
    for m in marks:
        x,y,right,bottom=m['box']
        obj=slide.shapes.add_picture(str(OUT/'verified'/m['image']),Pt(x),Pt(y),Pt(right-x),Pt(bottom-y))
        obj.name=m['name']
        obj._element.nvPicPr.cNvPr.set('descr',m['name'])

    def block(x,y,w,h,color,edge=None,kind=MSO_SHAPE.RECTANGLE):
        s=slide.shapes.add_shape(kind,Pt(x),Pt(y),Pt(w),Pt(h))
        s.fill.solid()
        s.fill.fore_color.rgb=RGBColor.from_string(color)
        s._element.xpath('p:style/a:effectRef')[0].set('idx','0')
        if edge:
            s.line.color.rgb=RGBColor.from_string(edge)
            s.line.width=Pt(1)
        else:
            s.line.fill.background()

    def text(x,y,w,lines,size=11,color=GREY,bold=False,italic=False,align=PP_ALIGN.LEFT,step=None):
        if isinstance(lines,str):
            lines=[lines]
        step=step or size*1.22
        h=step*len(lines)
        f=slide.shapes.add_textbox(Pt(x),Pt(y-h/2),Pt(w),Pt(h)).text_frame
        f.margin_left=f.margin_right=f.margin_top=f.margin_bottom=0
        f.auto_size=None
        f.word_wrap=False
        f.vertical_anchor=MSO_ANCHOR.MIDDLE
        for i,line in enumerate(lines):
            p=f.add_paragraph() if i else f.paragraphs[0]
            p.text=line
            p.space_before=p.space_after=Pt(0)
            p.line_spacing=Pt(step)
            p.alignment=align
            p.font.name='Carlito'
            p.font.bold,p.font.italic=bold,italic
            p.font.size=Pt(size)
            p.font.color.rgb=RGBColor.from_string(color)
        return f

    mid=PP_ALIGN.CENTER
    text(25,24,900,t[18],27.5,GREY,True)
    text(25,55,350,'Since IPO¹',25)
    text(27,104,220,'Closing Stock Price ($)',13,BLACK,True)
    text(710,104,265,'Daily Volume (millions)',13,BLACK,True,align=PP_ALIGN.RIGHT)
    for j in range(8):
        text(16,595-j*67.0,48,t[7+j],12,align=PP_ALIGN.RIGHT)
    for j in range(6):
        text(947,595-j*93.8,49,t[1+j],12)
    for j,month in enumerate(t[15].split()):
        text(48+105.4*j,612,54,month,12,align=mid)
    # Keep original event dots, line paths and anchored leaders. Replace only captions.
    for x,y,w,h,first,last,edge in [
        (97,118,168,48,47,50,ORANGE),(221,192,267,48,38,41,TEAL),
        (229,293,140,60,25,29,ORANGE),(383,265,161,94,41,47,TEAL),
        (572,290,122,78,29,34,ORANGE),(613,203,145,78,71,76,TEAL),
        (803,136,127,59,55,59,ORANGE),(777,213,126,105,59,66,ORANGE),
        (735,336,131,20,24,25,ORANGE),(666,453,162,59,34,38,ORANGE),
        (339,453,195,59,66,69,TEAL),(162,441,130,42,50,52,MAROON)]:
        block(x-1,y-1,w+2,h+2,'FFFFFF')
        block(x,y,w,h,'FFFFFF',edge)
        lines=t[first:last]
        if first==66:
            lines=lines[0].replace('full-year','full-\nyear').splitlines()+lines[1:]
        if first==50:
            lines[1]=lines[1][:-1]+'²'
        text(x,y+h/2,w,lines,11.2,MAROON if first==50 else GREY,first==50,first!=50,mid,13.6)

    block(111,641,35,9,'B5B5B5')
    text(150,645,145,'Daily Trading Volume',12)
    block(302,644,35,3,'006793')
    text(343,645,88,'Cherry Tree',12)
    for x in [438,464]:
        block(x,644,15,3,MAROON)
    text(482,645,150,'Current Stock Price [2]',12)
    for x,c,name in [(652,ORANGE,'Event'),(758,TEAL,'Earnings Announcement')]:
        block(x-3,642,6,6,c,kind=MSO_SHAPE.OVAL)
        text(x+19,645,180,name,12)
    text(24,700,471,t[21:24],10,'656A74',italic=True)
    text(24,734,45,'28',12,align=mid)
    block(69,723,0.8,22,GREY)
    block(24,718,165,0.8,GREY)
    text(235,732,740,'Reference reconstruction   /   Accelerant Holdings, August 13, 2026. Event markers indicate timing only.',10,align=PP_ALIGN.RIGHT)
    text(521,678,452,'Issuer release dates',11,BLACK,True)
    for i,((stamp,x,y,slug),label) in enumerate(zip(RESULTS,['Q2 2025','Q3 2025','Prelim. Q4','Q4 2025','Q1 2026'],strict=True)):
        f=text(521+90*i,703,89,[label,date.fromisoformat(stamp).strftime('%b %d, %Y')],10,'116A71',True)
        link=f.paragraphs[0].runs[0].hyperlink
        link.address=f'https://investor.accelerant.ai/news/news-details/{stamp[:4]}/Accelerant-Announces-{slug}-Results/default.aspx'
    deck.save(OUT/'Events.pptx')


if __name__=='__main__':
    build()
