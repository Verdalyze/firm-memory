"""Project Titan open-reference study. Effort is ordinal, closure is quantitative."""
from hashlib import sha256
import json
from math import cos, pi, sin
import re

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE

from native_trends import ROOT, STUDIO, label, paint, px, rgb
from composition_panel import rule

OUT = STUDIO/'effort'
BOOK = ROOT/'corpus/edgar/0001104659-26-134396/tm2630555d2_ex16-cxiii'
INK = '152D4D'
ACCENT = '2457BA'
MUTED = '475E74'
FAINT = 'DBE4EC'


def figures(lines,calls,questions):
    requested,calendar,completed = map(int,lines[calls:calls+3])
    submitted = int(lines[questions])
    closed,pct = map(int,re.fullmatch(r'(\d+) \((\d+)%\)',lines[questions+1]).groups())
    if calendar+completed != requested or not 0<=closed<=submitted or round(100*closed/submitted)!=pct:
        raise ValueError('Check call counts or question closure against reference')
    return requested,calendar,completed,submitted,closed,pct


def symbol(slide,x,y,r,quarters):
    if quarters not in (2,3,4):
        raise ValueError('Only observed marks can be drawn')
    disk = slide.shapes.add_shape(MSO_SHAPE.OVAL,*map(px,(x-r,y-r,2*r,2*r)))
    disk._element.xpath('./p:style/a:effectRef')[0].set('idx','0')
    paint(disk.fill,'FFFFFF' if quarters<4 else ACCENT)
    disk.line.color.rgb = rgb(ACCENT)
    disk.line.width = px(1.4)
    disk.name = 'Relative effort, '+{2:'lower',3:'middle',4:'higher'}[quarters]
    if quarters==4:
        return
    start = pi/2 if quarters==2 else 0
    points = [(x+r*cos(start+i*pi/90),y+r*sin(start+i*pi/90)) for i in range(quarters*45+1)]
    builder = slide.shapes.build_freeform(x,y,scale=px(1))
    builder.add_line_segments(points)
    wedge = builder.convert_to_shape()
    wedge._element.xpath('./p:style/a:effectRef')[0].set('idx','0')
    paint(wedge.fill,ACCENT)
    wedge.line.fill.background()


def build():
    packet = json.loads((OUT/'packet.json').read_text())
    if len(packet['pages'])!=5 or any(sha256((BOOK/p['image']).read_bytes()).hexdigest()!=p['sha256'] for p in packet['pages']):
        raise ValueError('Review all source pages')
    lines = packet['pages'][3]['text'].splitlines()
    if lines[15]!='Intensity of Effort' or lines[75]!='Bengals':
        raise ValueError('Recheck column mapping')
    data = [figures(lines,c,q) for c,q in [(38,36),(101,104),(69,67),(56,54)]]
    pending = [s-c for _,_,_,s,c,_ in data]
    if pending != [4,140,4,5]:
        raise ValueError('Refresh interpretation')
    deck = Presentation()
    deck.slide_width,deck.slide_height = px(1600),px(1200)
    slide = deck.slides.add_slide(deck.slide_layouts[6])

    def txt(x,y,w,h,s,size=19,color=INK,bold=False,center=False):
        sh = label(slide,(x,y,w,h),str(s),size,color,bold,center=center)
        for p in sh.text_frame.paragraphs:
            p.font.name = 'Liberation Sans'
        return sh

    def box(x,y,w,h,color):
        obj = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,*map(px,[x,y,w,h]))
        obj._element.xpath('./p:style/a:effectRef')[0].set('idx','0')
        paint(obj.fill,color)
        obj.line.fill.background()

    def topic_list(x,y,a,b):
        items = ' '.join(lines[a:b]).split('▪ ')[1:]
        for item in items:
            m = re.fullmatch(r'(.+?) \((.+)\)',item.strip())
            name,when = m.groups()
            name = name.replace('Legal:', 'Legal, detail redacted') if name=='Legal:' else name
            if ' AM' in when:
                when = when.split(' ',1)[1]
            offset = 93 if ' AM' in when else 62
            txt(x,y,offset-6,21,when,15,MUTED,True)
            txt(x+offset,y,310-offset,21,name,16)
            y+=21

    txt(40,23,1230,68,lines[1],47,INK,True)
    txt(1254,46,310,36,'October 18, 2026',23,MUTED,False,True)
    rule(slide,40,100,1560,100,ACCENT,2)
    txt(41,111,1515,48,'Two parties received the highest effort mark. Bengals had 140 questions open, compared with five for the fourth party.',24)
    starts = [231+333*i for i in range(4)]
    for y in [215,315,436,591,1043]:
        rule(slide,40,y,1560,y,'B8C9D9',1.2)
    box(40,216,1520,98,'F1F5FC')
    for x in starts:
        rule(slide,x-6,172,x-6,1042,'C7D4E1')
    for y,name in [(246,'Effort'),(326,'Calls requested'),(362,'Calendared'),(398,'Completed'),(449,'Questions'),(502,'Open'),(597,'Diligence topics'),(1049,'Management')]:
        txt(42,y,180,30,name,20,INK,True)
    txt(42,278,178,23,'Relative intensity',16,MUTED)
    txt(42,479,170,22,'Closed / submitted',16,MUTED)
    txt(42,630,178,47,'Topics and calls\nare counted separately.',16,MUTED)
    txt(42,688,177,51,'Times in CST.\nDates in 2026.',16,MUTED)
    managers = ['Discussion completed October 13','In-person session held October 7','Three hours scheduled October 21','Discussion completed October 15']
    comments = ['Relied on existing data room material.', '95% of critical questions closed.', '', '']
    for i,(x,row) in enumerate(zip(starts,data)):
        name = lines[75] if i==1 else f'Party {i+1} (redacted)'
        txt(x,168,320,41,name,21,INK,True,True)
        symbol(slide,x+160,265,32,[3,4,2,4][i])
        for y,value in zip([326,362,398],row[:3]):
            txt(x,y,320,30,value,22,INK,y==398,True)
        _,_,_,submitted,closed,percent = row
        txt(x,444,320,37,f'{closed} / {submitted}   ({percent}%)',22,INK,True,True)
        box(x+35,485,250,7,FAINT)
        box(x+35,485,250*closed/submitted,7,ACCENT)
        txt(x,501,320,32,pending[i],22,ACCENT,True,True)
        txt(x,538,320,34,comments[i],16,MUTED,False,True)
        txt(x+9,597,305,26,'Completed',17,ACCENT,True)
        topic_list(x+9,626,*[(20,28),(80,101),(63,64),(42,51)][i])
        txt(x,1049,320,32,managers[i],17,INK,True,True)
    txt(starts[0]+9,778,290,28,'Upcoming on October 20',17,ACCENT,True)
    topic_list(starts[0]+9,812,29,36)
    txt(starts[2]+9,670,300,27,'Upcoming',17,ACCENT,True)
    txt(starts[2]+9,703,300,27,'October 21 AM   Management meeting',16)
    txt(starts[2]+20,747,292,93,'Bengals requested a coding audit on\nOctober 16 after the October 7 billing\nand coding discussion.',17,MUTED)
    rule(slide,starts[1]+214,783,starts[2]+8,783,ACCENT,1.3)
    rule(slide,starts[2]+8,759,starts[2]+8,820,ACCENT,2)
    rule(slide,40,1090,1560,1090,INK)
    txt(43,1100,105,36,'Effort key',17,INK,True)
    for x,q,word in [(163,2,'Lower'),(278,3,'Middle'),(404,4,'Higher')]:
        symbol(slide,x,1118,13,q)
        txt(x+23,1101,90,35,word,17)
    txt(523,1100,1020,36,'More fill indicates greater relative effort. The adviser gives no thresholds or completion percentages for these symbols.',17,MUTED)
    txt(42,1141,1510,35,'Source: Centerview Partners, Project Titan, October 18, 2026, p. 3. Party numbers follow source column order. Identities remain redacted. Open counts are calculated.',16,MUTED)
    deck.save(OUT/'Titan.pptx')


if __name__=='__main__':
    build()
