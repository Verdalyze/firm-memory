"""Open-reference Bumble process study. All cited material remains local."""
from decimal import Decimal
import json
import os
import subprocess
from io import BytesIO

from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE
from pypdf import PdfWriter

from scripts.native_trends import label, paint, px, rgb
from scripts.reference_book import prepare, pdf_text
from scripts.studio_modern_review import ROOT, STUDIO, sheet

BOOK = ROOT/'corpus/edgar/0001193125-26-495326/d123773dex99cxvii'
OUT = STUDIO/'alternatives'
INK, BLACK, YELLOW = '252525','404040','FEDB60'


def evidence():
    packet=prepare(BOOK/'exhibit.htm',[2])
    pages=packet['pages']
    if len(pages)!=5 or pages[1]['sha256']!='ce64413200ce58534fd98273e14109443d5055e629be8d6baa8439a9f6915b3b':
        raise ValueError('Recheck the stage ledger against the reference')
    for p in pages:
        image=BOOK/p['image']
        p['prior_reading']=json.loads(image.with_suffix('.json').read_text())['text']
    if 'Ithaca Proposal' not in pages[2]['text'] or '$ 2.54 $ 6.05' not in pages[2]['text']:
        raise ValueError('Verify bidder and price mapping')
    # The HTML text omits most of page two and misreads the final count.
    p=pages[1]
    p['reviewed']=dict(stages=[40,16,9,7,2],second_round=4,offers=['5.15','6.05'],close='2.54')
    (OUT/'packet.json').write_text(json.dumps(packet,indent=2))
    return BOOK/p['image'],p['reviewed']


def build():
    OUT.mkdir(exist_ok=True)
    path,data=evidence()
    counts=data['stages']
    n=data['second_round']
    low,high=map(Decimal,data['offers'])
    premiums=[round(100*(v/Decimal(data['close'])-1)) for v in (low,high)]
    if premiums!=[103,138] or not counts[-1]<=n<=counts[-2]:
        raise ValueError('Review premiums or advancement')
    if [a-b for a,b in zip(counts,counts[1:])]!=[24,7,2,5]:
        raise ValueError('Review participation changes')
    deck=Presentation()
    deck.slide_width,deck.slide_height=px(1440),px(810)
    slide=deck.slides.add_slide(deck.slide_layouts[6])

    def text(x,y,w,h,value,size=18,bold=False,color=INK,center=False):
        return label(slide,(x,y,w,h),value,size,color,bold,center=center)

    def box(x,y,w,h,color,kind=MSO_SHAPE.RECTANGLE):
        shape=slide.shapes.add_shape(kind,*map(px,[x,y,w,h]))
        paint(shape.fill,color)
        shape.line.fill.background()
        shape._element.xpath('p:style/a:effectRef')[0].set('idx','0')
        return shape

    def picture(name,rect,x,y,width):
        with Image.open(path) as im:
            buf=BytesIO()
            im.crop(rect).save(buf,format='PNG')
        pic=slide.shapes.add_picture(buf,px(x),px(y),px(width))
        pic.name=name
        pic._element.nvPicPr.cNvPr.set('descr',name)

    box(0,0,1440,144,YELLOW)
    text(45,13,1340,69,'Project Oak Process Overview',48,True)
    text(45,83,1000,37,'As of October 12, 2026',23)
    text(45,149,383,36,'Process Summary',20,True)
    text(453,149,940,36,'Overview of Project Oak Participants¹',20,True)
    box(45,188,386,524,'FFF6D9')
    blocks=[
        (215,'Four of seven initial bidders advanced','Ithaca and three other parties moved\nto Round 2. All four received equal\naccess to the data room.'),
        (334,'Diligence expanded in Round 2','Participants attended about 20 or more\nmanagement and diligence sessions.\nThey submitted over 700 additional\nquestions on financial performance,\nuser and subscriber trends, marketing,\nsales, legal, regulatory and tax matters.'),
        (530,'Two parties submitted final offers',f'The bids of ${low} and ${high} per share\nrepresented premiums of {premiums[0]}% and {premiums[1]}%\nto the October 9 share price of $2.54.')]
    for y,heading,body in blocks:
        text(64,y,352,24,heading,18,True)
        text(64,y+32,352,23*(body.count('\n')+1),body,18)
    picture('Ithaca Holdings',(825,470,940,491),64,661,134)
    text(211,655,214,37,f'${high} per share²',18,True)
    box(453,188,946,38,'FFEEAD')
    text(464,188,175,38,'Stage',16,True)
    text(633,188,210,38,'Participants',16,True,center=True)
    text(855,188,530,38,'Share of original outreach¹',16,True)
    names=['Buyer Outreach','NDAs Signed','Management Meetings\nand Diligence','Initial Proposals','Final Proposals']
    for i,(stage,count,width,color) in enumerate(zip(names,counts,[164,145,125,99,72],[YELLOW,'FFEDAC','B7B0A6','D5D0CB','D5D0CB'],strict=True)):
        y=226+97*i
        box(453,y,946,1.3,'716F69')
        box(459,y+34,29,29,BLACK,MSO_SHAPE.OVAL)
        text(459,y+34,29,29,str(i+1),16,True,'FFFFFF',True)
        text(500,y+10,169,77,stage,15,True)
        h=70-5*i
        left=738-width/2
        top=y+48-h/2
        f=slide.shapes.build_freeform(0,0,scale=px(1))
        f.add_line_segments([(width,0),(width-12,h),(12,h)])
        shape=f.convert_to_shape(px(left),px(top))
        paint(shape.fill,color)
        shape.line.fill.background()
        shape._element.xpath('p:style/a:effectRef')[0].set('idx','0')
        cap=box(left,top-9,width,18,color,MSO_SHAPE.OVAL)
        cap.line.color.rgb=rgb('FFFFFF')
        text(680,y+36,116,39,str(count),18,True,center=True)
        for j in range(counts[0]):
            box(856+11.2*j,y+24,8.2,18,BLACK if j<count else 'E6E4DF')
        text(1314,y+16,82,34,f'{100*count/counts[0]:g}%',18,True,center=True)
        line=['Each dark mark represents one participant at this stage.',
              'The largest drop came before NDA signing (24 parties).',
              'Nine of 16 NDA signatories took part in initial diligence.',
              f'{n} of {count} initial bidders advanced to Round 2 ({n/count:.0%}).',
              f'{count} of {n} Round 2 participants submitted final bids ({count/n:.0%}).'][i]
        text(856,y+51,540,28,line,16)
    box(453,711,946,1.3,'716F69')
    picture('Goldman Sachs and Morgan Stanley',(33,532,192,559),45,742,212)
    text(280,730,1102,24,'1. Counts as of October 12. The funnel indicates stage order. The right column uses the 40 original contacts as the denominator. Only Ithaca is identified.',13)
    text(280,753,1102,24,f'2. Ithaca offered ${high-low} more per share than the other bidder. Source: Oak Special Committee Materials, October 12, 2026, pp. 2–3. Firm Memory reconstruction.',13)
    text(1350,744,48,24,'2',14,center=True)
    deck.save(OUT/'Study.pptx')
    shapes=Presentation(OUT/'Study.pptx').slides[0].shapes
    if sum(sh.shape_type==MSO_SHAPE_TYPE.FREEFORM for sh in shapes)!=len(counts):
        raise ValueError('Check funnel segments')
    for i,count in enumerate(counts):
        row=[sh for sh in shapes if sh.top==px(250+97*i) and sh.width==px(8.2)]
        if len(row)!=40 or sum(str(sh.fill.fore_color.rgb)==BLACK for sh in row)!=count:
            raise ValueError('Check highlighted participant marks')
    subprocess.run(['soffice',f'-env:UserInstallation=file:///tmp/oak-{os.getpid()}','--headless','--convert-to','pdf','--outdir',OUT,OUT/'Study.pptx'],check=True)
    pdf=OUT/'Study.pdf'
    content,=pdf_text(pdf)
    for token in ['103%','138%','22.5%','17.5%','$0.90','57%','50%']:
        if token not in content:
            raise ValueError(token)
    review=PdfWriter()
    review.add_page(sheet('Bumble','Filed exhibit   /   Image 2','Process study',path,pdf,
        'The two final proposals represent 5% of original outreach and 50% of Round 2 participants. Counts replace the redacted roster. No other bidder is identified.'))
    review.write(OUT/'Comparison.pdf')


if __name__=='__main__':
    build()
