"""Forian's preliminary 2026 revenue coverage. Research trial with a reviewed local ledger."""
from decimal import Decimal as D
from hashlib import sha256
import json
from pathlib import Path
import re
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Pt

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'corpus/edgar/0001140361-26-018703/ny20069883x4_exc2'
OUT = ROOT / 'corpus/research/studio/pipeline'


def packet():
    source = SOURCE/'exhibit.htm'
    names = re.findall(r'<img src="([^"]+)"',source.read_text())
    texts = {Path(k).name:t for k,t in map(json.loads,(OUT/'ocr.jsonl').read_text().splitlines())}
    if len(names)!=48 or sorted(texts)!=sorted(names):
        raise ValueError('Missing image or transcription')
    pages = []
    for i,name in enumerate(names,1):
        text = texts[name]
        if i==9:
            text = (OUT/'reviewed.txt').read_text()
        pages.append(dict(number=i,image=name,sha256=sha256((SOURCE/name).read_bytes()).hexdigest(),
                          text=text,ocr=texts[name]))
    return dict(source=source.name,sha256=sha256(source.read_bytes()).hexdigest(),targets=[9],pages=pages)


def analysis(doc):
    text = doc['pages'][8]['text']
    lines = text.splitlines()
    rows = [[D(t.strip('$')) for t in line.split()[-5:]] for line in lines[4:9]]
    total = rows[-1]
    delta = [t-sum(c) for t,c in zip(total,zip(*rows[:-1]))]
    if delta != [0,0,0,D('0.1'),0]:
        raise ValueError('Revisit displayed totals and rounding')
    target = D(re.search(r'projected to be \$([\d.]+)',text)[1])
    split = [D(v) for v in re.findall(r'~\$([\d.]+)',text)]
    if len(split)!=2 or sum(split)!=target:
        raise ValueError('Target differs from the footnote')
    weighted, gross = total[-2:]
    return rows, target, weighted/target, target-weighted, target/gross, weighted/gross


def build():
    doc = json.loads((OUT/'packet.json').read_text())
    if packet()!=doc:
        raise ValueError('Recheck the evidence')
    rows,target,cover,gap,needed,current = analysis(doc)
    if (target,cover.quantize(D('.01')),gap)!=(D('8.5'), D('.59'),D('3.5')):
        raise ValueError('Refresh exhibit annotations')
    total = rows[-1]
    deck = Presentation()
    deck.slide_width,deck.slide_height = Pt(960),Pt(540)
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    ink,slate,light,accent,soft = '172838','475E6E','D7E1E7','AD451B','F8E5D8'
    def block(x,y,w,h,color,kind=MSO_SHAPE.RECTANGLE):
        obj = slide.shapes.add_shape(kind,Pt(x),Pt(y),Pt(w),Pt(h))
        obj.fill.solid()
        obj.fill.fore_color.rgb = RGBColor.from_string(color)
        obj.line.fill.background()
        obj._element.xpath('p:style/a:effectRef')[0].set('idx','0')
    def label(x,y,w,s,size,color=ink,bold=False,align=PP_ALIGN.LEFT,face='Arial'):
        frame = slide.shapes.add_textbox(Pt(x),Pt(y-size),Pt(w),Pt(size*2)).text_frame
        frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
        frame.auto_size = None
        frame.word_wrap = False
        frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = frame.paragraphs[0]
        p.text = s
        p.alignment = align
        p.font.name,p.font.size,p.font.bold = face,Pt(size),bold
        p.font.color.rgb = RGBColor.from_string(color)

    right,center = PP_ALIGN.RIGHT,PP_ALIGN.CENTER
    label(38,41,890,'Base Feather Business | Pipeline & Go-Get Overview',26,bold=True)
    block(40,69,880,1.4,ink)
    label(40,97,520,'2026 new business revenue',14,bold=True)
    label(580,97,340,'December 10, 2025    /    USD millions',11,slate,align=right)
    scale = 880/float(total[-1])
    x1 = 40 + float(total[-2])*scale
    x2 = 40 + float(target)*scale
    block(40,132,x1-40,44,ink)
    block(x1,132,x2-x1,44,soft)
    block(x2,153,920-x2,2,slate)
    block(918,147,2,14,slate)
    block(x2-1,121,2,67,accent)
    label(52,154,300,f'${total[-2]} weighted   /   {cover:.0%} of target',16,'FFFFFF',True)
    label(x1,154,x2-x1,f'${gap} gap',17,accent,True,center)
    label(x2+12,134,260,f'${target} target',13,accent,True)
    label(709,173,211,f'${total[-1]} unweighted',13,slate,True,right)
    label(40,214,880,f'The target requires {needed:.0%} of gross pipeline revenue, versus {current:.0%} implied by current weights.',18,face='Georgia')
    block(40,245,880,1,ink)
    label(40,267,160,'Stage',12,bold=True)
    label(158,267,75,'Count',12,bold=True,align=right)
    label(258,267,245,'2026 revenue by stage',12,bold=True)
    label(510,267,55,'Weighted',11,ink,True,right)
    label(587,267,65,'Gross',11,slate,True,right)
    label(694,259,213,'Total contract value',11,bold=True,align=right)
    label(765,276,55,'Weighted',10,ink,True,right)
    label(842,276,65,'Gross',10,slate,True,right)
    block(40,284,880,0.7,light)
    for i,(name,values) in enumerate(zip(['Active','Qualify','Proposed','Committed','Total'],rows,strict=True)):
        y = 301+i*31
        bold = i==4
        a,b,count,w,g = values
        label(40,y,120,name,12,bold=bold)
        label(164,y,69,str(count),12,bold=bold,align=right)
        if not bold:
            block(258,y-5,float(g)*55,10,light)
            block(258,y-5,float(w)*55,10,ink)
        for x,left,val in [(510,w,g),(765,a,b)]:
            label(x,y,55,f'${left}',12,ink,bold,right)

            label(x+77,y,65,f'${val}',12,slate,bold,right)
        block(40,y+15,880,0.65,ink if i>=3 else light)
    label(40,462,880,'The target includes about $5.6m (~65%) from contracts recognized over time and $2.9m (~35%) from special projects. Committed includes verbal agreements.',10,slate)
    label(40,480,880,'Weighted revenue rows sum to $4.9m. Coverage uses the reported $5.0m total. The $0.1m difference is consistent with rounding.',10,slate)
    label(40,498,880,'Gross amounts are unweighted. Total contract value spans all periods. The conversion test assumes no new opportunities or changes in timing.',10,slate)
    label(40,519,880,'Source   Company management, Houlihan Lokey preliminary materials for Forian, December 18, 2025, p. 9. Estimates remain subject to review.',9.5,slate)
    deck.save(OUT/'Coverage.pptx')


if __name__=='__main__':
    build()
