"""Open-reference Forian page 9. Reuse the reviewed OCR ledger without modifying it."""
import json

from pptx import Presentation
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Pt

from pptx.dml.color import RGBColor
from process_pipeline import OUT, D, analysis, packet


def build():
    doc = json.loads((OUT/'packet.json').read_text())
    if packet() != doc:
        raise ValueError('Recheck the local OCR and reviewed page against the source')
    rows, target, cover, gap, needed, current = analysis(doc)
    if (target, gap) != (D('8.5'), D('3.5')):
        raise ValueError('Revisit the fixed annotations')
    total = rows[-1]
    deck = Presentation()
    deck.slide_width, deck.slide_height = Pt(960), Pt(540)
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    ink, muted, teal, pale, rust, white = '172D41','445F70','006963','DBE8EC','993E16','FFFFFF'
    right, center = PP_ALIGN.RIGHT, PP_ALIGN.CENTER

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

    text(34,32,900,doc['pages'][8]['text'].splitlines()[0],25)
    band(35,57,890,1,ink)
    text(35,79,510,'2026 new business revenue',15,bold=True)
    text(550,79,375,'December 10, 2025    /    USD millions',11,muted,align=right)
    scale = 890/float(total[-1])
    weighted = round(float(total[-2])*scale)
    goal = round(float(target)*scale)
    band(35,101,weighted,35,teal)
    band(35+weighted,101,goal-weighted,35,'F8E6D9')
    band(35+goal,117,890-goal,2,muted)
    band(923,110,2,16,muted)
    band(34+goal,94,2,50,rust)
    text(47,118,335,f'${total[-2]} weighted   /   {cover:.0%} of target',15,white,True)
    text(35+weighted,118,goal-weighted,f'${gap} gap',15,rust,True,center)
    text(45+goal,103,150,f'${target} target',12,rust,True)
    text(740,134,185,f'${total[-1]} unweighted',12,muted,True,right)
    text(35,159,890,f'To reach the target, Forian would need to realize {needed:.0%} of unweighted pipeline revenue. Current weights imply {current:.0%}.',13)
    band(35,179,890,1,ink)
    text(227,196,302,'Total contract value',13,bold=True,align=center)
    text(552,196,373,'2026 estimated revenue',13,bold=True,align=center)
    for x,w in [(227,302),(552,373)]:
        band(x,210,w,1,muted)
    text(35,225,120,'Stage',11,bold=True)
    text(158,225,50,'Count',11,bold=True,align=right)
    text(227,225,80,'Weighted',11,bold=True,align=right)
    text(326,225,203,'Unweighted',11,bold=True,align=center)
    text(552,225,130,'Revenue by stage',11,bold=True)
    text(680,225,77,'Weighted',11,teal,True,right)
    text(805,225,104,'Unweighted',11,muted,True,right)
    band(35,240,890,1,muted)
    for i,(name,row) in enumerate(zip(['Active','Qualify','Proposed','Committed','Total'],rows,strict=True)):
        y = 258+36*i
        last = i==4
        a,b,n,w,g = row
        text(35,y,122,name if last else f'{i+1}   {name}',12,bold=last)
        text(158,y,50,str(n),12,bold=last,align=right)
        text(227,y,80,f'${a}',12,bold=last,align=right)
        if not last:
            band(332+16*i,y-16,192-32*i,32,['183449','2E5369','436B80','577889'][i],15)
            band(552,y+1,round(float(g)*31),7,muted)
            band(552,y-8,round(float(w)*31),7,teal)
        text(326,y,203,f'${b}',12,ink if last else white,True,center)
        text(692,y,65,f'${w}',12,teal,True,right)
        text(813,y,96,f'${g}',12,muted,last,right)
        band(35,y+18,890,1,ink if i>=3 else pale)
    text(35,436,890,'Funnel width shows stage order only. Contract values span all periods. Each pair of bars shows weighted revenue above unweighted revenue.',10,muted)
    text(35,453,890,'Active means prospecting. Qualify means assessing the opportunity. Proposed means presenting key terms. Committed includes verbal commitments or a nearly signed scope of work.',9.6,muted)
    text(35,470,890,'The target includes about $5.6m (65%) from contracts recognized over time and $2.9m (35%) from special projects. The comparison assumes no new deals or timing changes.',9.6,muted)
    text(35,487,890,'Weighted revenue by stage totals $4.9m. Coverage uses the reported $5.0m total. Rounding may explain the $0.1m difference.',10,muted)
    text(35,513,890,'Source   Company management, Houlihan Lokey preliminary materials for Forian, December 18, 2025, p. 9. Estimates remain subject to review.',9.6,muted)
    slide.notes_slide.notes_text_frame.text = doc['pages'][8]['text']
    deck.save(OUT/'Rich.pptx')


if __name__ == '__main__':
    build()
