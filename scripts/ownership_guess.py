"""Open-reference Guess study. Two native entity diagrams using the archived deal book."""
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Pt

from reference_book import prepare

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT/'corpus/edgar/0001193125-25-230454/d10665dex99c2'
OUT = ROOT/'corpus/research/studio/ownership'
INK, PURPLE, LIGHT, WHITE = '111111','4F0777','F6F6F6','FFFFFF'
BLUE, VIOLET, RED = '3E87CB','9677D4','CF1313'
RECT, OVAL, TRI, DIAMOND = MSO_SHAPE.RECTANGLE,MSO_SHAPE.OVAL,MSO_SHAPE.ISOSCELES_TRIANGLE,MSO_SHAPE.DIAMOND
rgb = RGBColor.from_string


def build():
    doc = prepare(BOOK/'exhibit.htm',[7,8])
    if doc!=json.loads((OUT/'packet.json').read_text()):
        raise ValueError('Reference changed')
    if json.loads((OUT/'marks/index.json').read_text())['source']!=doc['pages'][6]['sha256']:
        raise ValueError('Adviser mark must be reviewed')
    deck = Presentation()
    deck.slide_width,deck.slide_height = Pt(880),Pt(660)

    def shape(x,y,w,h,kind=RECT,color=WHITE,edge=INK):
        obj = slide.shapes.add_shape(kind,Pt(x),Pt(y),Pt(w),Pt(h))
        obj._element.xpath('p:style/a:effectRef')[0].set('idx','0')
        if color:
            obj.fill.solid()
            obj.fill.fore_color.rgb = rgb(color)
        else:
            obj.fill.background()
        if edge:
            obj.line.color.rgb = rgb(edge)
            obj.line.width = Pt(1.3)
        else:
            obj.line.fill.background()
        return obj

    def text(x,y,w,t,size=11,bold=True,color=INK,left=False):
        lines = t.split('|')
        h = len(lines)*size*1.17
        f = slide.shapes.add_textbox(Pt(x),Pt(y-h/2),Pt(w),Pt(h)).text_frame
        f.margin_top=f.margin_left=f.margin_right=f.margin_bottom=0
        f.auto_size=None
        f.word_wrap=False
        f.vertical_anchor=MSO_ANCHOR.MIDDLE
        for i,line in enumerate(lines):
            p=f.add_paragraph() if i else f.paragraphs[0]
            p.text = line
            p.line_spacing=Pt(size*1.17)
            p.space_before=p.space_after=Pt(0)
            p.alignment = PP_ALIGN.LEFT if left else PP_ALIGN.CENTER
            p.font.name='Rubik' if size>=14 else 'Liberation Sans'
            p.font.size=Pt(size)
            p.font.color.rgb=rgb(color)
            p.font.bold=bold

    def path(*points,color=INK,flow='',dash=False,weight=1.1):
        for i,((x,y),(u,v)) in enumerate(zip(points,points[1:])):
            line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Pt(x),Pt(y),Pt(u),Pt(v))
            line.line.color.rgb = rgb(color)
            line.line.width = Pt(weight)
            line._element.xpath('p:style/a:effectRef')[0].set('idx','0')
            if dash:
                line.line.dash_style = MSO_LINE_DASH_STYLE.DASH
            if flow:
                line.name = flow
                line.line.dash_style = MSO_LINE_DASH_STYLE.ROUND_DOT
                if i==len(points)-2:
                    tip = OxmlElement('a:tailEnd')
                    tip.set('type','triangle')
                    tip.set('w','lg')
                    tip.set('len','lg')
                    line.line._get_or_add_ln().append(tip)

    def entity(x,y,t,kind=RECT,color=LIGHT,w=114,overlay=None):
        shape(x-w/2,y-27.5,w,55,kind,color,None if color in (VIOLET,BLUE) else INK).name=t
        if overlay:
            shape(x-w/2,y-27.5,w,55,overlay,None)
        text(x-w/2,y+(7 if kind==TRI else 0),w,t,11,True,WHITE if color in (BLUE,VIOLET) else INK)

    def base(n,headers):
        title=doc['pages'][n-1]['text'].split(' '+headers[0][2])[0]
        text(11,47,845,title,26.5,False,PURPLE,True)
        path((0,68),(94,68),color=PURPLE)
        for x,r,heading in headers:
            y=103 if n==7 else 87
            text(x,y,r-x,heading,15)
            path((x,y+16),(r,y+16),weight=1.8)
        pic=slide.shapes.add_picture(str(OUT/'marks/solomon.png'),Pt(9),Pt(627),Pt(92),Pt(23))
        pic._element.nvPicPr.cNvPr.set('descr','Solomon Partners')
        text(112,633,636,'Source: “Project Gold-Glow STR Deck [External].pdf” provided by Latham & Watkins LLP on August 12, 2025.',8,False,'555555',True)
        text(112,645,312,'a)  The Paul Marciano Foundation is defined as “PMF”.',8,False,'555555',True)
        text(555,645,274,'Reference reconstruction   /   Solomon Partners, August 19, 2025',8,False,'555555')
        shape(838,628,32,32,RECT,PURPLE,None)
        text(838,645,32,str(n),8,True,WHITE)
        x,y=(233,544) if n==7 else (438,571)
        shape(x,y,414,48,RECT,WHITE,'BCBCBC')
        text(x,y+13,414,'Entity Legend',9)
        path((x+175,y+19),(x+239,y+19),weight=.6)
        for off,label,w,kind in [(9,'C Corporation',65,RECT),(102,'Tax Partnership',77,TRI),(211,'Individual',48,OVAL),(288,'Disregarded Entity',96,RECT)]:
            text(x+off,y+34,w,label,9,False)
            shape(x+off+w+4,y+29,19,9,kind)
            if off==288:
                shape(x+off+w+4,y+29,19,9,OVAL,None)

    slide=deck.slides.add_slide(deck.slide_layouts[6])
    base(7,[(11,425,'CURRENT STRUCTURE'),(456,870,'PROPOSED TRANSACTION')])
    path((440,94),(440,525),color='4040CA',dash=True)
    for x,name in zip([47,118,190,261],['Paul','Carlos','Maurice','PMF ⁽ᵃ⁾']):
        entity(x,184,name,OVAL,w=66)
        path((x,211),(x,245))
    path((47,245),(261,245))
    path((154,245),(154,277))
    entity(154,305,'Insider|Group',OVAL,w=109)
    entity(354,305,'Other Public|Shareholders',OVAL,w=109)
    path((154,333),(154,365),(354,365),(354,333))
    path((279,365),(279,397))
    text(155,353,40,'51%')
    text(354,353,40,'49%')
    entity(279,424,'Guess?, Inc.|(Publicly Traded)',RECT,BLUE)
    entity(528,184,'ABG',TRI,VIOLET,126)
    path((528,212),(528,277))
    entity(528,305,'ABG-Gold UK',RECT,VIOLET,overlay=OVAL)
    entity(665,184,'Other Public|Shareholders',OVAL)
    entity(803,184,'3rd Party|Debt',DIAMOND,WHITE)
    entity(734,305,'Guess?, Inc.',RECT,BLUE)
    for a,b,x,recipient in [((585,305),(677,305),631,'Guess'),((734,277),(665,211),673,'Public'),((734,277),(803,211),795,'Debt')]:
        path(a,b,color=RED,flow='Cash to '+recipient)
        text(x-22,290 if x==631 else 250,44,'Cash')
    path((665,397),(665,365),(803,365),(803,397))
    path((734,333),(734,365))
    path((635,424),(544,424),(544,333),color=BLUE,flow='Legal rights to ABG-Gold UK')
    path((803,452),(803,473),(513,473),(513,333),color=BLUE,flow='Economic rights to ABG-Gold UK')
    text(554,398,94,'51% Ownership|of Guess IP|Legal Rights',10.7)
    text(556,496,206,'51% Ownership of Guess IP|Economic / Beneficial Rights')
    entity(665,424,'Guess IP|(Legal) HoldCo',TRI,BLUE,126)
    entity(803,424,'Gold IPCo|(CH)',RECT,BLUE,overlay=TRI)

    slide=deck.slides.add_slide(deck.slide_layouts[6])
    base(8,[(11,395,'KEY STEPS'),(420,870,'PROPOSED POST-TRANSACTION STRUCTURE')])
    steps = json.loads((OUT/'steps.json').read_text())
    for t,top in zip(steps,[116,153,192,228,292,329,354,405,442,506,556],strict=True):
        sub=t.startswith('>')
        if sub:
            path((43,top+7),(49,top+7),weight=.8)
        else:
            shape(21,top+5,3,3,RECT,'20244D',None)
        text(55 if sub else 31,top+6.5*len(t.split('|')),338 if sub else 363,t.lstrip('>'),11.85,False,INK,True)
    for pts in [
        [(505,170),(505,216)],[(448,244),(425,244),(425,482),(465,482)],
        [(458,271),(458,400),(492,400)],[(805,170),(805,179)],
        [(775,207),(575,207),(575,295)],[(628,271),(628,283),(787,283),(787,235)],
        [(702,271),(702,295)],[(805,235),(805,372)],[(575,351),(575,361),(521,361),(521,373)],
        [(702,351),(702,361),(666,361),(666,372)],[(553,400),(609,400)],
        [(666,427),(666,441),(521,441),(521,454)],[(578,482),(787,482),(787,427)],
        [(805,427),(805,504)]]:
        path(*pts)
    entity(505,142,'ABG',TRI,VIOLET,126)
    entity(505,244,'ABG-Gold UK',RECT,VIOLET,overlay=OVAL)
    entity(805,142,'Paul & Carlos',OVAL)
    entity(805,207,'Investor|Holdings',TRI,w=126)
    entity(628,244,'Maurice',OVAL,w=66)
    entity(702,244,'PMF ⁽ᵃ⁾',OVAL,w=66)
    entity(575,323,'Investor IP|(Legal) LLC')
    entity(702,323,'IPCo|Holdings',TRI,w=126)
    entity(521,400,'Guess IP|(Legal) HoldCo',TRI,BLUE,126)
    entity(666,400,'Glow HoldCo')
    entity(805,400,'Investor|TopCo',overlay=OVAL)
    entity(521,482,'Gold IPCo|(CH)',RECT,BLUE,overlay=TRI)
    entity(805,532,'Gold OpCo|Holdings')
    for x,y,t in [(475,389,'51%'),(557,382,'49%'),(444,470,'51%'),(601,462,'49%'),(829,492,'100%')]:
        text(x-18,y,36,t)
    path((533,510),(533,527),(747,527),color=RED,flow='License to Gold OpCo')
    path((747,542),(510,542),(510,510),color=RED,flow='Royalties to Gold IPCo')
    text(575,517,130,'License to Guess IP')
    text(575,553,130,'Royalty Payments')
    deck.save(OUT/'Structure.pptx')


if __name__=='__main__':
    build()
