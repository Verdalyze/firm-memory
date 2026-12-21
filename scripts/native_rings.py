"""Open-reference concentration exhibit with three native PowerPoint doughnuts."""
import json
from hashlib import sha256

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_CONNECTOR
from pptx.oxml.xmlchemy import OxmlElement

from native_ihs import BOOK, OUT, bounds
from native_trends import label, paint, px, rgb

INK = '1B314C'
TEAL = '006F78'
MID = '4A6075'
COLORS = [TEAL,'CF7332','233F72','9971A1','5D8871','BE4D50','7088B1','C29A43','9CBAC4']


def build():
    packet = json.loads((OUT/'packet.json').read_text())
    page = packet['pages'][2]
    marks = json.loads((OUT/'logos/index.json').read_text())
    if page['sha256'] != marks['source'] or sha256((BOOK/page['image']).read_bytes()).hexdigest() != marks['source']:
        raise ValueError('Check mark mapping')
    logos = {m['id']:m for m in marks['marks']}
    lines = page['text'].splitlines()
    values = [int(v[:-1]) for v in ' '.join(lines[5:22]).split() if v.endswith('%') and v[:-1].isdigit()]
    if values != [62,15,7,7,2,2,1,1,3,59,30,11,26,19,6,5,3,40]:
        raise ValueError('Recheck the page and label positions')
    deck = Presentation()
    deck.slide_width, deck.slide_height = px(1600),px(900)
    slide = deck.slides.add_slide(deck.slide_layouts[6])

    def text(x,y,w,h,s,size,color=INK,bold=False,center=False):
        shape = label(slide,(x,y,w,h),s,size,color,bold,center=center)
        for p in shape.text_frame.paragraphs:
            p.font.name = 'Liberation Sans'
        return shape

    def rule(x,y,u,v,color='9AAEBA',width=1):
        ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,*map(px,(x,y,u,v)))
        ln._element.xpath('./p:style/a:effectRef')[0].set('idx','0')
        ln.line.color.rgb = rgb(color)
        ln.line.width = px(width)

    def mark(key,x,y,maxw=76,maxh=29):
        m = logos[key]
        w,h = m['size']
        k = min(maxw/w,maxh/h,1.1)
        pic = slide.shapes.add_picture(str(OUT/'logos'/m['image']),*map(px,(x-w*k/2,y-h*k/2,w*k,h*k)))
        pic.name = m['name']
        pic._element.nvPicPr.cNvPr.set('descr',m['name'])

    text(56,21,1488,58,lines[1].replace(' Snapshot',' snapshot'),43,bold=True)
    text(57,85,1488,34,'J.P. Morgan saw an MTN acquisition bringing infrastructure in-house and consolidating Nigerian exposure and governance control.',23,MID)
    for cx,heading,names,offset in [
        (295,'Revenue by customer',['mtn','airtel','tim','orange','vivo','claro','telkom','nine','Other'],0),
        (800,'Revenue by region',['Nigeria','SSA','Latin America'],9),
        (1305,'Shareholder base',['mtn','wendel','kic','gic','ifc','Other'],12),
    ]:
        text(cx-239,139,368,37,heading,24,bold=True)
        text(cx+145,139,94,37,'Q3 2025',19,MID,center=True)
        rule(cx-239,182,cx+239,182,INK,1.4)
        data = CategoryChartData()
        data.categories = [logos[k]['name'] if k in logos else k for k in names]
        data.add_series(heading,[v/100 for v in values[offset:offset+len(names)]],'0%')
        chart = slide.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT,*map(px,(cx-151,251,302,302)),data).chart
        chart.has_title = chart.has_legend = False
        ring, = chart._chartSpace.xpath('//c:doughnutChart')
        hole = ring.xpath('./c:holeSize')
        element = hole[0] if hole else OxmlElement('c:holeSize')
        element.set('val','68')
        if not hole:
            ring.append(element)
        for i,point in enumerate(chart.series[0].points):
            paint(point.format.fill, '91A5B3' if names[i] == 'Other' else COLORS[i])
            point.format.line.width = px(1.6)
            point.format.line.color.rgb = rgb('FFFFFF')
        if offset == 9:
            text(cx-85,343,170,38,'Nigeria',24,INK,True,True)
        else:
            mark('mtn',cx,362,65,29)
        text(cx-90,375,180,52,f'{values[offset]}%',47,TEAL,True,True)
        text(cx-86,427,172,24,'of equity' if offset==12 else 'of revenue',16,MID,center=True)

    def pct(i,x,y):
        text(x-25,y-13,50,26,f'{values[i]}%',17,INK,True,True)

    mark('airtel',108,443)
    pct(1,108,473)
    mark('tim',98,313)
    pct(2,98,341)
    for key,i,x,y,u,v in [('orange',3,108,271,176,319),('vivo',4,136,237,224,279),
                          ('claro',5,161,206,242,269),('telkom',6,348,206,255,266),
                          ('nine',7,347,237,264,264)]:
        if key == 'nine':
            mark(key,x-41,y,19,24)
            text(x-29,y-13,66,26,'9mobile',14)
        else:
            mark(key,x-22,y,64,24)
        pct(i,x+52 if key == 'nine' else x+32,y)
        rule(u,v,u,y)
        rule(u,y,x+58 if x<u else x-58,y)
    text(390,249,106,22,'Other  3%',16,bold=True)
    rule(281,263,281,258)
    rule(281,258,382,258)
    text(584,225,175,26,'Latin America  11%',18,bold=True)
    rule(734,253,752,268)
    text(562,462,92,26,'SSA  30%',18,bold=True)
    text(1075,318,100,26,'Other  40%',18,bold=True)
    mark('wendel',1487,471)
    pct(13,1487,502)
    for key,i,x,y in [('kic',14,1322,573),('gic',15,1234,561),('ifc',16,1130,522)]:
        mark(key,x,y,97,27)
        pct(i,x,y+26)

    rule(1186,522,1230,520)
    rule(1243,543,1255,536)
    rule(1322,552,1322,544)
    rule(56,617,1544,617,INK,1.4)
    low,high = bounds(values[0],values[9])
    text(56,636,1460,40,'How much of IHS revenue came from MTN in Nigeria?',29,bold=True)
    text(56,684,745,94,'The exhibit gives no customer split by country. At most 41% of revenue\ncould come from MTN outside Nigeria, leaving at least 21% inside.\nThe upper bound assumes MTN generated all Nigerian revenue.',21)
    start = 851
    a,b = start+low*6.5,start+high*6.5
    rule(start,729,start+650,729,'C8D4D9',4)
    rule(a,729,b,729,TEAL,10)
    for x,v in [(a,low),(b,high)]:
        rule(x,716,x,742,TEAL,3)
        text(x-55,672,110,38,f'{v}%',30,TEAL,True,True)
    for x,v in [(start,0),(start+650,100)]:
        text(x-32,741,64,27,f'{v}%',16,MID,center=True)
    text(start+70,744,510,32,'Possible share of group revenue',19,MID,True,True)
    rule(56,801,1544,801)
    text(56,812,1488,24,'MTN was the largest customer (including Latin America) and largest shareholder. Shares of equity sum to 99% as displayed. Bounds use rounded group revenue shares.',16,MID)
    text(56,839,1488,24,'Source: J.P. Morgan, Project Mango, 16 February 2026, p. 2. IHS Q3 2025 investor presentation, management and FactSet. Overlap analysis by Firm Memory.',16,MID)
    deck.save(OUT/'IHS-Rich.pptx')


if __name__ == '__main__':
    build()
