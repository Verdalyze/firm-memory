"""Preserve the bank's stage order and test the target under full late-stage conversion."""
from pptx import Presentation
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Pt
from pptx.dml.color import RGBColor

from scripts.process_pipeline import OUT, analysis, packet, D


def stress(rows, target):
    early, late = rows[:2], rows[2:4]
    required = target-sum(r[-1] for r in late)
    base = sum(r[-2] for r in early)
    gross = sum(r[-1] for r in early)
    return required, base, required/gross


def build():
    doc = packet()
    rows,target,cover,gap,needed,_ = analysis(doc)
    required,base,ratio = stress(rows,target)
    if required!=D('3.6') or required!=2*base or gap!=D('3.5'):
        raise ValueError('Review scenario and stage grouping')
    deck = Presentation()
    deck.slide_width,deck.slide_height = Pt(960), Pt(706)
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    ink,muted,blue,white = '182D47','535663','316B9B','FFFFFF'
    center = PP_ALIGN.CENTER
    def text(x, y, w, value, size=12, color=ink, bold=False, align=PP_ALIGN.LEFT):
        box = slide.shapes.add_textbox(Pt(x), Pt(y-size*.7), Pt(w), Pt(size*1.4))
        frame = box.text_frame
        frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
        frame.auto_size = None
        frame.word_wrap = False
        frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = frame.paragraphs[0]
        p.text, p.alignment = value, align
        p.font.name, p.font.size, p.font.bold = 'Rubik', Pt(size), bold
        p.font.color.rgb = RGBColor.from_string(color)

    def band(x, y, w, h, color, taper=0):
        path = slide.shapes.build_freeform(x, y, scale=Pt(1))
        path.add_line_segments([(x+w,y),(x+w-taper,y+h),(x+taper,y+h)])
        shape = path.convert_to_shape()
        shape.fill.solid()
        shape.fill.fore_color.rgb = RGBColor.from_string(color)
        shape.line.fill.background()
        for ref in shape._element.xpath('p:style/a:effectRef'):
            ref.set('idx','0')

    text(26,32,915,doc['pages'][8]['text'].splitlines()[0],23,muted)
    band(26,64,908,38,'5E8AC0')
    text(26,83,908,'Current Pipeline Snapshot (December 2025)',15,white,True,center)
    text(27,128,500,'(dollars in millions)',11,muted)
    text(556,151,378,'CY 2026E Revenue',13,ink,True,center)
    band(556,164,378,1,muted)
    for x,w,title in [(26,69,'Stage'),(95,85,'Description'),(180,105,'Weighted'),(285,178,'Unweighted'),
                      (463,93,'Count'),(556,189,'Weighted'),(745,189,'Unweighted')]:
        if x in (180,285):
            text(x,159,w,title,13,ink,True,center)
            title='Value (TCV)'
        text(x,181,w,title,13,ink,True,center)
    band(26,194,908,1,muted)
    for i,(name,(a,b,n,w,g)) in enumerate(zip(['Active','Qualify','Proposed','Committed',''],rows,strict=True)):
        y = 218+48*i
        last = i==4
        col = blue if last else ink
        if not last:
            band(285+12*i,y-21,178-24*i,42,['3E3E40','59595C','727278','B8B8BB'][i],11)
            band(26,y+24,908,1,muted if i==3 else 'AEB3BB')
        for x,width,value in [(26,69,'Total' if last else f'Stage {i+1}'),(95,85,name),(180,105,f'${a}'),
                             (285,178,f'${b}'),(463,93,str(n)),(556,189,f'${w}'),(745,189,f'${g}')]:
            color = white if x==285 and i<3 else col
            text(x,y,width,value,12 if x==95 else 13,color,last or x in (26,285),center)
    text(26,461,485,'Revenue needed from Stages 1 and 2',15,ink,True)
    text(26,489,510,'Even if all proposed and committed revenue converts,',13)
    text(26,510,510,f'Forian still needs ${required}m from the first two stages. That is',13)
    text(26,531,510,f'{ratio:.0%} of their gross revenue and twice their ${base}m weighted value.',13)
    text(556,460,378,f'2026 revenue target of ${target}m',14,blue,True,center)
    split=round(378*float(cover))
    band(556,481,split,34,blue)
    band(556+split,481,378-split,34,'DDE9F4')
    text(556,498,split,f'${rows[-1][-2]} weighted  ({cover:.0%})',13,white,False,center)
    text(556+split,498,378-split,f'${gap} gap',13,ink,False,center)
    text(556,533,378,f'Target equals {needed:.0%} of the unweighted pipeline.',12,ink,False,center)
    for i,note in enumerate([
        'Stage 1 covers prospecting. Stage 2 tests fit. Stage 3 presents key terms. Stage 4 includes verbal commitments or a nearly signed scope of work.',
        'TCV means total contract value. Funnel widths indicate stage order. The projection includes about $5.6m from contracts over time and $2.9m from special projects.',
        'The scenario assumes no new deals or changes in timing. Weighted rows sum to $4.9m. Coverage uses the reported $5.0m total. Rounding may explain the difference.',
        'Source: Company management as of December 10, 2025. Houlihan Lokey preliminary materials for Forian, December 18, 2025, p. 9. Scenario calculated from displayed rows.']):
        text(26,610+17*i,908,note,10,muted)
    band(26,678,908,1,'AEB3BB')
    slide.notes_slide.notes_text_frame.text=doc['pages'][8]['text']
    dest = OUT.parent/'alignment'
    dest.mkdir(exist_ok=True)
    deck.save(dest/'Scenario.pptx')


if __name__=='__main__':
    build()
