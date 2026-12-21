"""Extract and render verified charter coverage. Preserve partial cells without inferring expiry dates."""
from pathlib import Path
import json
import re
from scripts.reference_book import Exhibit, digest

BOOK = Path('corpus/edgar/0001140361-25-040576/ny20057455x1_exc3')
OUT = Path('corpus/research/studio/coverage')
COLORS = ['254D80','6A96D0','D9D9D9']
X = [712,738,789,840,891,942,994,1045,1096,1147,1198,1249,1300,1351,1402,1453,1505]
Y = [254,307,361,415,469,523,577,630,684,738,792,845,899,952]


def packet():
    OUT.mkdir(exist_ok=True,parents=True)
    html = BOOK/'exhibit.htm'
    parser = Exhibit(BOOK)
    parser.feed(html.read_text())
    if len(parser.pages)!=7 or not parser.pages[0]['sha256'].startswith('7403bdd1f32d'):
        raise ValueError('Unexpected schedule')
    for n,page in enumerate(parser.pages,1):
        page.update(number=n,text=json.loads((BOOK/page['image']).with_suffix('.json').read_text())['text'])
    book=dict(source=str(html),sha256=digest(html),method='Local archive readings and visual review',pages=parser.pages,targets=[1])
    (OUT/'packet.json').write_text(json.dumps(book))
    first=parser.pages[0]
    return BOOK/first['image'],first['text'].split('; ')


def segments(states):
    out=[]
    for i,state in enumerate(states):
        if state is None:
            continue
        if out and state < out[-1][0]:
            raise ValueError('Unexpected period order')
        if not out or state!=out[-1][0]:
            if out:
                out[-1][2]=i
            out.append([state,i if out else 0,len(states)])
    if not out:
        raise ValueError('No usable colors')
    return list(map(tuple,out))


def bands(image):
    import numpy as np
    pixels=np.array(image,dtype=float)
    palette=np.array([list(bytes.fromhex(c)) for c in COLORS])
    for a,b in zip(Y,Y[1:]):
        strip=np.median(pixels[a+6:b-6,X[0]:X[-1]],axis=0)
        dist=np.linalg.norm(strip[:,None,:]-palette,axis=2)
        states=[int(i) if e<33 else None for i,e in zip(dist.argmin(1),dist.min(1))]
        yield segments(states)


def table(t):
    for line in t[25:38]:
        name,engine,built,capacity,appraisal,rate,*rest=line.split(', ')
        name=name.replace(' 2','²').replace(' 3,4','³,⁴').replace(' 4,5','⁴,⁵').replace(' 4','⁴')
        yield [name,engine,built,capacity,appraisal,rate,'[redacted]' if rest or rate=='[redacted]' else '']


def build():
    from PIL import Image
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
    from pptx.dml.color import RGBColor
    from pptx.util import Pt
    path,t=packet()
    image=Image.open(path)
    rows=list(table(t))
    periods=list(bands(image))
    if len(rows)!=13 or image.size!=(1584,1224):
        raise ValueError('Check schedule dimensions')
    (OUT/'periods.json').write_text(json.dumps(periods))
    deck=Presentation()
    pt=lambda n:Pt(n/2)
    rgb=RGBColor.from_string
    navy=COLORS[0]
    deck.slide_width,deck.slide_height=pt(1584),pt(1224)
    slide=deck.slides.add_slide(deck.slide_layouts[6])

    def rect(x,y,w,h,color,name='Rule'):
        box=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,*map(pt,(x,y,w,h)))
        box.name=name
        box.fill.solid()
        box.fill.fore_color.rgb=rgb(color)
        box.line.fill.background()
        box._element.xpath('./p:style/a:effectRef')[0].set('idx','0')

    def style(tf,text,size,color,bold,center):
        tf.word_wrap=False
        tf.vertical_anchor=MSO_ANCHOR.MIDDLE
        tf.text=text
        for p in tf.paragraphs:
            p.alignment=PP_ALIGN.CENTER if center else PP_ALIGN.LEFT
            f=p.font
            f.name='Liberation Sans'
            f.size=pt(size)
            f.bold=bold
            f.color.rgb=rgb(color)

    def label(x,y,w,h,text,size,color=navy,bold=True,center=True):
        tf=slide.shapes.add_textbox(*map(pt,(x,y,w,h))).text_frame
        tf.auto_size=MSO_AUTO_SIZE.NONE
        tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
        style(tf,text,size,color,bold,center)

    label(86,96,1400,48,t[1],36,center=False)
    rect(72,149,1440,4,navy)
    rect(72,1120,1440,4,navy)
    bounds=[73,174,258,333,420,523,621,712]
    headers=t[2:9]
    headers[4]=headers[4].replace(' Appraisal 1','\nAppraisal¹')
    headers[5]=headers[5].replace(' Charter','\nCharter')
    for j,(a,b,text) in enumerate(zip(bounds,bounds[1:],headers)):
        label(a,197 if j in [4,5] else 224,b-a,54 if j in [4,5] else 27,text,14.5)
        rect(a+2,249,b-a-4,2,navy)
    grid=slide.shapes.add_table(13,7,*map(pt,(73,254,639,698))).table
    grid.first_row=grid.horz_banding=False
    for col,a,b in zip(grid.columns,bounds,bounds[1:]):
        col.width=pt(b-a)
    for i,(row,spans) in enumerate(zip(rows,periods,strict=True)):
        y,h=Y[i],Y[i+1]-Y[i]
        grid.rows[i].height=pt(h)
        for j,text in enumerate(row):
            cell=grid.cell(i,j)
            cell.vertical_anchor=MSO_ANCHOR.MIDDLE
            cell.margin_top=cell.margin_bottom=cell.margin_right=0
            cell.margin_left=pt(3 if j==0 else 0)
            cell.fill.solid()
            cell.fill.fore_color.rgb=rgb('FFFFFF')
            if text=='[redacted]':
                rect(bounds[j]+6,y+7,bounds[j+1]-bounds[j]-12,h-14,'000000','Redacted')
            else:
                style(cell.text_frame,text,16,'111111',False,j!=0)
        rect(73,y+h-1,639,2,'111111')
        for state,a,b in spans:
            rect(X[0]+a,y+1,b-a,h-2,COLORS[state],f'{row[0]} {state}')
    for a,b,year in zip(X,X[1:],t[9:25]):
        rect(a,178,b-a,75,navy,'Year')
        label(a,205,b-a,44,year.replace(' ','\n'),14,'FFFFFF')
    for x in X[1:-1]:
        rect(x-1,178,2,774,'FFFFFF')
    for j,(x,color) in enumerate([(840,'DE0000'),(951,'F17400')]):
        for y in range(254,948,17):
            rect(x-1,y,2,10,color,'Duration marker')
        label(x-54,954,133,68,t[38+j].replace(': ',':\n').replace('Firm ','Firm\n').replace(' Incl.','\nIncl.'),17,color)
    rect(1256,995,254,112,'111111')
    rect(1260,999,246,104,'FFFFFF')
    for i,tag in enumerate(t[40].split(': ')[1].split(', ')):
        rect(1272,1016+29*i,36,14,COLORS[i])
        label(1328,1010+29*i,170,28,tag,23,'111111',False,False)
    for name,box in [('Redacted source notes',(76,1005,1240,1119)),('Issuer',(1332,1141,1518,1186))]:
        x,y,r,b=box
        dest=OUT/(name+'.png')
        image.crop(box).save(dest)
        pic=slide.shapes.add_picture(str(dest),*map(pt,(x,y,r-x,b-y)))
        pic.name=name
    label(85,1138,1210,40,'Reference study of Evercore materials, exhibit 99(c)(3), p. 1. Bar lengths are approximate. Black cells reflect source redactions.',17,navy,False,False)
    deck.save(OUT/'Coverage.pptx')


if __name__=='__main__':
    build()
