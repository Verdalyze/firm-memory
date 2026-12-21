"""Open-reference alternative with participant and proposal units separated."""
import json
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Pt
from process_study import OUT, packet, reconcile


def build():
    doc = packet()
    if json.loads((OUT/'packet.json').read_text()) != doc:
        raise ValueError('Review the book before rendering')
    marks = OUT/'marks'
    page = doc['pages'][8]
    if json.loads((marks/'index.json').read_text())['source'] != page['sha256']:
        raise ValueError('Reference page differs')
    pairs = [(14,4),(8,2),(5,1),(3,0),(1,1)]
    totals = reconcile([18,10,6,3,1],pairs,1)
    if '14 4 8 2 5 1 3 - 1 1' not in page['text'] or '$10.00' not in page['text']:
        raise ValueError('Unexpected source totals')
    deck = Presentation()
    deck.slide_width, deck.slide_height = Pt(960), Pt(540)
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    navy, green, teal, grey, pale = '102D38', '006954', '7DCDB7', '48606A', 'CFD9D7'

    def rect(x,y,w,h,color):
        obj = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,Pt(x),Pt(y),Pt(w),Pt(h))
        obj.fill.solid()
        obj.fill.fore_color.rgb = RGBColor.from_string(color)
        obj.line.fill.background()
        obj._element.xpath('p:style/a:effectRef')[0].set('idx','0')

    def label(x,y,w,text,size,color=navy,bold=False,serif=False,align=PP_ALIGN.LEFT):
        parts = text.split('|')
        step = size*1.32
        h = step*len(parts)
        frame = slide.shapes.add_textbox(Pt(x),Pt(y-h/2),Pt(w),Pt(h)).text_frame
        frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
        frame.auto_size = None
        frame.word_wrap = False
        frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        for i, part in enumerate(parts):
            p = frame.add_paragraph() if i else frame.paragraphs[0]
            p.alignment = align
            p.line_spacing = Pt(step)
            p.space_before = p.space_after = 0
            p.text = part
            p.font.name = 'Noto Serif' if serif else 'Liberation Sans'
            p.font.size = Pt(size)
            p.font.bold = bold
            p.font.color.rgb = RGBColor.from_string(color)

    def polygon(points,color):
        builder = slide.shapes.build_freeform(*points[0],scale=Pt(1))
        builder.add_line_segments(points[1:],close=True)
        obj = builder.convert_to_shape()
        obj.fill.solid()
        obj.fill.fore_color.rgb = RGBColor.from_string(color)
        obj.line.fill.background()
        obj._element.xpath('p:style/a:effectRef')[0].set('idx','0')

    def node(x,y,value,color):
        obj = slide.shapes.add_shape(MSO_SHAPE.OVAL,Pt(x-17),Pt(y-17),Pt(34),Pt(34))
        obj.fill.solid()
        obj.fill.fore_color.rgb = RGBColor.from_string(color)
        obj.line.fill.background()
        obj._element.xpath('p:style/a:effectRef')[0].set('idx','0')
        label(x-17,y,34,str(value),15,'FFFFFF',True,align=mid)

    mid = PP_ALIGN.CENTER
    blue = '1D5077'
    label(35,41,822,'Summary of process funnel',31,serif=True)
    rect(36,72,888,1.4,navy)
    label(36,94,323,'Parties by stage',12,navy,True,align=mid)
    label(381,94,305,'Scope of engagement',12,navy,True)
    label(687,94,120,'Private equity',12,blue,True,align=mid)
    label(806,94,120,'Strategics',12,green,True,align=mid)
    stages = [
        ('Initial discussions','The process included direct and indirect|contact with financial and strategic buyers.'),
        ('Under NDA','All ten were offered a management discussion.|Nine showed enough interest for data room access.'),
        ('Highly active post-NDA|diligence','Six parties examined the data room materials|in depth and held multiple calls with management.'),
        ('Indication of interest|as lead bidder','Three private equity firms led bids. TPG submitted|four nonbinding indications of interest. The other|two lead bidders withdrew.'),
    ]
    for i,((name,body),color) in enumerate(zip(stages,['347695','246081','174A67','0B354D'],strict=True)):
        y = 141+i*67
        half = 164-i*20
        polygon([(198-half,y-31),(198+half,y-31),(198+half-18,y+30),(198-half+18,y+30)],color)
        label(198-half+(12 if i==3 else 20),y,47,str(totals[i]),24,'FFFFFF',serif=True,align=mid)
        rect(198-half+(59 if i==3 else 73),y-16,0.7,32,'8FBBCC')
        label(198-half+(74 if i==3 else 82),y,2*half-105,name,11.6 if i==3 else 12.3 if i==2 else 14,'FFFFFF',True,align=mid)
        label(381,y,306,body,12.6)
        if i<3:
            rect(381,y+33,302,0.6,pale)
        for x,n,hue,shadow in zip((747,866),pairs[i],(blue,green),('AEC9DA','A5DCD0'),strict=True):
            if i<3:
                radius = min(14,n+4)
                polygon([(x-radius,y),(x+radius,y),(x+4,y+67),(x-4,y+67)],shadow)
            node(x,y,n,hue if n else grey)
    # Corpay participates in the joint proposal despite no strategic leading an IOI.
    rect(36,385,646,0.8,pale)
    polygon([(740,358),(754,358),(754,378),(811,405),(806,419),(740,386)],blue)
    polygon([(859,378),(873,378),(873,386),(806,419),(801,405)],green)
    label(826,367,80,'Corpay joins',10,green,True,align=mid)
    node(806,411,1,navy)
    label(713,444,186,'Joint proposal',12,navy,True,align=mid)
    label(35,419,329,'$10.00 per share',24,navy,serif=True,align=mid)
    label(35,449,329,'Final active bid',12,green,True,align=mid)
    for mark,x,w in [('tpg',381,52),('corpay',516,67.36)]:
        pic = slide.shapes.add_picture(str(marks/(mark+'.png')),Pt(x),Pt(401),Pt(w),Pt(26))
        pic.name = mark.upper() if mark=='tpg' else 'Corpay'
        pic._element.nvPicPr.cNvPr.set('descr',pic.name)
    label(381,446,121,'Lead bidder',12,blue,True)
    label(516,446,157,'Minority investor',12,green,True)
    rect(36,475,888,1,navy)
    label(36,503,890,'Source   AvidXchange, Process Overview, May 5, 2025, pp. 3, 8–9. Stage counts cover all rounds. Paths show party types and do not track individual bidders.|The last count measures proposals. TPG and Corpay participated in one bid, as confirmed by the timeline and note (a) on page 9.',10,grey)
    deck.save(OUT/'Rich.pptx')


if __name__=='__main__':
    build()
