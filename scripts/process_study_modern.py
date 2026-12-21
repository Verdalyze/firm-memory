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

    label(40,49,850,'Summary of process funnel',34,serif=True)
    rect(40,83,880,1.5,navy)
    label(40,115,150,'Parties by stage',12,navy,True)
    rect(224,110,10,10,navy)
    label(240,115,120,'Private equity',11,navy,True)
    rect(352,110,10,10,teal)
    label(368,115,100,'Strategics',11,green,True)
    label(503,115,52,'Total',11,navy,True,align=PP_ALIGN.RIGHT)
    label(554,115,72,'Change',11,grey,True,align=PP_ALIGN.RIGHT)
    rect(40,132,586,0.8,pale)
    for i,stage in enumerate(['Initial interest','Under NDA','Highly active post-NDA|diligence','Lead bidders submitting|an indication of interest']):
        y = 166 + i*61
        label(40,y,170,stage,14,navy,i==3)
        a,b = pairs[i]
        rect(224,y-13,15*a,26,navy)
        label(224,y,15*a,str(a),12,'FFFFFF',True,align=PP_ALIGN.CENTER)
        if b:
            rect(224+15*a,y-13,15*b,26,teal)
            label(224+15*a,y,15*b,str(b),12,navy,True,align=PP_ALIGN.CENTER)
        label(501,y,54,str(totals[i]),20,navy,serif=True,align=PP_ALIGN.RIGHT)
        if i:
            label(562,y,64,'−'+str(totals[i-1]-totals[i]),15,grey,align=PP_ALIGN.RIGHT)
        rect(40,y+30,586,0.6,pale)
    rect(656,105,0.75,350,pale)
    label(683,115,235,'Final proposal',12,navy,True)
    label(680,170,240,'$10.00',44,green,serif=True)
    label(683,210,235,'per share',14,green)
    for mark,x,w in [('tpg',683,52),('corpay',752,67.36)]:
        pic = slide.shapes.add_picture(str(marks/(mark+'.png')),Pt(x),Pt(248),Pt(w),Pt(26))
        pic.name = mark.upper() if mark=='tpg' else 'Corpay'
        pic._element.nvPicPr.cNvPr.set('descr',pic.name)
    label(683,326,235,'TPG led the bid with Corpay|as a minority investor.',14)
    label(683,419,235,'TPG submitted four nonbinding|indications of interest. The other|two lead bidders withdrew.',13,grey)
    label(40,414,574,'Only one of three private equity bidders remained.',17,green,serif=True)
    label(40,446,580,'Of the ten under NDA, nine showed enough interest for data room access.',13,grey)
    rect(40,478,880,0.85,navy)
    label(40,504,880,'Source   AvidXchange, Process Overview, May 5, 2025, pp. 3, 8–9. Party counts span all rounds. Changes compare stage totals and do not track individual exits.|The final proposal combines one sponsor and one strategic investor. The minority role follows note (a) and the process timeline.',9.5,grey)
    deck.save(OUT/'Modern2.pptx')


if __name__ == '__main__':
    build()
