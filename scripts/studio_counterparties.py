"""Open reference. Restore the entire comparison from the reviewed April 28 board book."""
import csv
from hashlib import sha256
from io import BytesIO
import json

from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from scripts.native_trends import ROOT, STUDIO, px, paint, rgb




def build(alt=False, revised=False):
    if alt:
        INK, TEAL, MUTE, HAIR = '151F33','2747B4','475878','CDD4E1'
    else:
        INK, TEAL, MUTE, HAIR = '172936','006C64','475D6B','C8D3D5'
    packet = json.loads((STUDIO/'packet.json').read_text())
    page = packet['pages'][20]
    source = (ROOT/packet['source']).parent/page['image']
    if sha256(source.read_bytes()).hexdigest()!=page['sha256']:
        raise ValueError('Source mismatch')
    image = Image.open(source)
    assets = {item['id']:item for item in json.loads((STUDIO/'assets.json').read_text())}
    with (STUDIO/'personalis.csv').open() as f:
        rows = list(csv.DictReader(f))
    deck = Presentation()
    deck.slide_width,deck.slide_height = px(1320 if revised else 1200),px(780)
    slide = deck.slides.add_slide(deck.slide_layouts[6])

    def shift(x):
        return x+32 if revised and x>=89 else x

    def box(x,y,w,h,color):
        if revised and x+w==1158:
            w=1278-shift(x)
        x=shift(x)
        s=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,*map(px,(x,y,w,h)))
        paint(s.fill,color)
        s.line.fill.background()
        s._element.xpath('./p:style/a:effectRef')[0].set('idx','0')

    def text(x,y,w,value,size=14,color=INK,bold=False,align='center',face='Liberation Sans'):
        x=shift(x)
        if revised:
            if value=='Acquisition capacity':
                value='Illustrative acquisition capacity'
            elif value=='Selected BD':
                value='Selected business development'
                w=222
            elif value.startswith('24 April'):
                x+=88
            elif value=='Company':
                w+=32
            elif value=='Toucan':
                y-=8
                text(54,201,142,'Existing collaboration⁵',12,MUTE)
            elif value.startswith('+'):
                bold=False
            elif x==1054 and value=='–':
                w=222
        t=slide.shapes.add_textbox(*map(px,(x,y-size*.72,w,size*1.44)))
        f=t.text_frame
        f.word_wrap=False
        f.auto_size=None
        f.margin_left=f.margin_right=f.margin_top=f.margin_bottom=0
        f.vertical_anchor=MSO_ANCHOR.MIDDLE
        p=f.paragraphs[0]
        p.alignment={'center':PP_ALIGN.CENTER,'left':PP_ALIGN.LEFT,'right':PP_ALIGN.RIGHT}[align]
        p.text=value
        if alt:
            face = 'Rubik'
            bold = bold or size>30
            size *= .95
        p.font.name,p.font.size,p.font.bold=face,px(size),bold
        p.font.color.rgb=rgb(color)
        return t

    def logo(name,bounds,x,y,w,h):
        if revised and x>1020 and y<616:
            x=1133+(x-1090)*1.47
            w*=1.22
        x=shift(x)
        img=image.crop(bounds)
        scale=min(w/img.width,h/img.height,1.1)
        buf=BytesIO()
        img.save(buf,format='PNG')
        dw,dh=img.width*scale,img.height*scale
        shape=slide.shapes.add_picture(buf,*map(px,(x-dw/2,y-dh/2,dw,dh)))
        shape.name=name
        shape._element.nvPicPr.cNvPr.set('descr',name)

    def mark(row,x,y,w,h):
        a=assets[row['asset_id']]
        if a['sha256']!=page['sha256'] or a['name']!=row['name']:
            raise ValueError('Wrong company')
        logo(a['name'],a['box'],x,y,w,h)

    text(42,49,880,'Potential strategic counterparties',36,INK,False,'left','Noto Serif')
    text(915,53,241,'24 April 2026   /   USD billions',14,MUTE,False,'right')
    for start,end,title in [(264,472,'Revenue'),(486,768,'Acquisition capacity'),(782,1020,'MRD portfolio')]:
        text(start,101,end-start,title,15,TEAL,True)
        box(start,117,end-start,1.4,TEAL)
    for x,w,value in [(42,147,'Company'),(189,75,'Mkt cap'),(264,66,'2026E'),(330,66,'2028E'),
                      (396,76,'CAGR'),(486,66,'Cash¹'),(552,66,'Debt²'),(618,66,'Equity³'),(684,84,'Total'),
                      (782,119,'Tumor naïve'),(901,119,'Tumor informed'),(1022,136,'Selected BD')]:
        text(x,137,w,value,13,MUTE,True)
    box(42,154,1116,1.8,INK)
    box(42,156,4,64,TEAL)
    box(687,156,78,460,'EDF1FC' if alt else 'EBF5F2')
    # Printed components can differ from the rounded sum. Retain the bank's totals.
    amounts = [('0.4','–','2.0'),('0.6','–','6.2'),('0.7','–','2.5⁴'),('0.3','0.4','1.2'),
               ('16.0','56.3','57.5'),('–','26.7','31.7'),('0.0','25.6','55.3')]
    comparator = ['9.8','1.6','2.3','+21%','2.3','xM MRD','NeXT Personal⁵']
    keys=['Market cap','2026E revenue','2028E revenue','CAGR','Est. acquisition capacity','Tumor naïve MRD','Tumor informed MRD']
    values = [comparator]+[[r[k].lstrip('$') for k in keys] for r in rows[:6]]
    for i,((cap,a,b,g,total,p,q),parts) in enumerate(zip(values,amounts,strict=True)):
        y=188+i*66
        if i:
            mark(rows[i-1],137,y,95,37)
        else:
            text(54,y,130,'Toucan',17,TEAL,True)
        for x,v in zip([254,320,386,464,542,608,674,753],[cap,a,b,g,*parts,total],strict=True):
            text(x-62,y,62,v,15,TEAL if x in (464,753) else INK,x in (464,753),'right')
        for x,v in [(841,p),(960,q)]:
            text(x-59,y,118,'No' if v=='-' else v,13,MUTE if v=='-' else INK)
        if i in (2,3,6):
            text(1022,y,136,'–',14,MUTE)
        box(42 if i in (0,3,5,6) else 89,y+32,1116 if i in (0,3,5,6) else 1069,1,INK if i in (0,3,5,6) else HAIR)
    for y,v in [(320,'Tier 1'),(485,'Tier 2'),(578,'Notif.'),(594,'oblig.')]:
        if revised:
            v={'Notif.':'Notification','oblig.':'obligation'}.get(v,v)
        text(42,y,78 if revised else 48,v,12 if revised else 13,TEAL,True,'left')
    for m in [('Personalis',(882,165,965,185),1090,175,80,19),('Ambry Genetics',(916,187,995,206),1121,200,70,16),
              ('Paige',(884,207,949,229),1054,200,56,19),('Foresight Diagnostics',(893,257,988,287),1090,254,102,31),
              ('Foundation Medicine',(863,455,937,477),1058,430,67,17),('SAGA Diagnostics',(941,454,984,478),1124,430,46,18),
              ('Flatiron',(865,479,928,501),1057,451,61,17),('GenMark',(934,480,991,504),1126,451,57,17),
              ('LumiraDx',(900,501,961,521),1091,472,58,16),('Exact Sciences',(903,545,972,573),1090,518,79,29)]:
        logo(*m)
    text(42,652,76,'Other',13,TEAL,True,'left')
    for j,row in enumerate(rows[6:]):
        mark(row,163+j*(113 if revised else 105),652,92,39)
    box(42,683,1116,1,HAIR)
    notes=[
        'Source   Centerview Partners and TD Cowen, Personalis board materials, 28 April 2026, p. 20. Public filings and FactSet. Listing alone cannot establish buyer interest.',
        '1   Minimum cash of $5bn above $150bn market cap and $0.5bn below.     2   Maximum gross leverage of 3.0× and 4.0× NTM EBITDA, respectively.     3   Equity issuance at 20% of market cap.',
        '4   Guardant excludes shares issuable on in-the-money convertibles.     5   Toucan entered a strategic collaboration with Personalis in November 2023 to develop and co-commercialize NeXT Personal Dx.',
        'Amounts reflect source rounding. No indicates no product per the source. NeXT Personal is a collaboration. Dashes reproduce blank capacity or selected BD entries.'
    ]
    if revised:
        notes[-1]='Roche examples include Foundation Medicine, SAGA Diagnostics, Flatiron, GenMark and LumiraDx. Amounts reflect source rounding. No indicates no product per the source.'
    for n,note in enumerate(notes):
        t=text(42,701+17*n,1116,note,11.1,MUTE,False,'left')
        if not n:
            t.click_action.hyperlink.address=assets[rows[0]['asset_id']]['url']
    out=STUDIO/'modern'
    out.mkdir(exist_ok=True)
    deck.save(out/('Personalis-Final.pptx' if revised else 'Personalis-Alt.pptx' if alt else 'Personalis.pptx'))


if __name__=='__main__':
    build()
    build(True)
    build(revised=True)
