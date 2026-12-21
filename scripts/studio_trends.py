"""Render the two-chart Penske study from the local review packet, CSV and verified marks."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import re

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas


ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT/'corpus/research/studio'
NAVY = '#1e2845'
COLORS = [NAVY, '#5982ad', '#688682', '#747985', '#504b97', '#50ac90']
PERIODS = ['2023A', '2024A', '2025A', 'H1 2026A']


def build(folder=STUDIO/'cross'):
    with (folder/'penske-context.csv').open() as f:
        rows = list(csv.DictReader(f))
    assets = {a['id']:a for a in json.loads((STUDIO/'assets.json').read_text())}
    page = json.loads((folder/'packet.json').read_text())['pages'][9]
    note = re.search(r'Management clarified.*?08/14/2026', ' '.join(page['text'].split())).group()
    source = assets[rows[0]['asset_id']]
    if page['sha256'] != sha256((ROOT/source['source']).read_bytes()).hexdigest():
        raise ValueError('Original page changed')
    faces = ['Helvetica', 'Helvetica-Bold', 'Helvetica-BoldOblique']
    fonts = Path('/System/Library/Fonts/Supplemental')
    for i, face in enumerate(['Arial', 'Arial Bold', 'Arial Bold Italic']):
        if (fonts/(face+'.ttf')).is_file():
            pdfmetrics.registerFont(TTFont(face,fonts/(face+'.ttf')))
            faces[i] = face

    out = folder/'Penske-trends.pdf'
    c = Canvas(str(out), pagesize=(792,612))
    c.setTitle('Penske Automotive Group | New vehicles')
    c.setAuthor('Firm Memory')
    c.scale(.75,.75)

    def label(x,y,text,size,face=0,center=False,color=NAVY,limit=None):
        if limit and pdfmetrics.stringWidth(text,faces[face],size)>limit:
            raise ValueError('Label exceeds allotted width: '+text)
        c.setFillColor(HexColor(color))
        c.setFont(faces[face],size)
        (c.drawCentredString if center else c.drawString)(x,816-y,text)

    def band(y,title):
        c.setFillColor(HexColor(NAVY))
        c.roundRect(46,816-y-34,959,34,5,fill=1,stroke=0)
        label(57,y+23,title,16,1,color='#ffffff')

    def baseline(y,x,width):
        c.setStrokeColor(HexColor('#8c909a'))
        c.setLineWidth(.9)
        c.line(x,816-y,x+width,816-y)

    def bar(x,y,w,h,color):
        c.setFillColor(HexColor(color))
        c.rect(x-w/2,816-y,w,h,fill=1,stroke=0)

    label(56,43,'Retail Automotive',29,2,color=COLORS[1])
    label(56,74,'Gross Margin and Gross Profit Per Unit – New Vehicles',29,1,limit=945)
    band(142,'PAG Gross Margin – New Vehicles')
    c.setFillColor(HexColor('#ddefe9'))
    c.roundRect(46,598,959,34,4,fill=1,stroke=0)
    label(525,206,'Management proposes a new vehicle gross margin of 8.5% for 2026 and 8.0% for 2027–2031¹',15,1,True)
    # The filing text layer omits the chart values. These five observations come from image 10.
    for j, (period,margin) in enumerate(zip(PERIODS+['2026B'],[11,9.5,9,8.7,8.5],strict=True)):
        x = 156+186*j
        height = margin*11.2
        bar(x,396,110,height,NAVY)
        label(x,388-height,f'{margin:.1f}%',15,1,True)
        label(x,419,period,15,center=True)
    baseline(396,63,930)
    band(436,'Gross Profit Per Unit – New Vehicles')
    label(10,493,'’23–’25',12,1)
    label(10,508,'CAGR',12,1)
    for j, (row,color) in enumerate(zip(rows,COLORS,strict=True)):
        center = 138+j*157
        amounts = [int(row[p].replace('$','').replace(',','')) for p in PERIODS]
        rate = 100*((amounts[2]/amounts[0])**.5-1)
        if row['2023–25 CAGR']!=f'({-rate:.1f}%)':
            raise ValueError('Check annual endpoints for '+row['name'])
        c.saveState()
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(1.4)
        c.setDash(6,4)
        c.setFillColor(HexColor('#f3f5f7'))
        c.ellipse(center-34,306,center+34,336,stroke=1,fill=1)
        c.restoreState()
        label(center,500,row['2023–25 CAGR'],13,1,True)
        for k,(period,amount) in enumerate(zip(PERIODS,amounts)):
            x = center+38*(k-1.5)
            h = amount*.027
            bar(x,690,34,h,color)
            label(x,683-h,row[period],10.8,1,True,limit=36)
            label(x,706,period.replace('H1 2026A','H1’26A'),10.5,center=True,limit=36)
        asset = assets[row['asset_id']]
        if asset['sha256']!=page['sha256'] or asset['name']!=row['name']:
            raise ValueError('Mismatched company mark')
        c.drawImage(str(ROOT/asset['image']),center-50,61,100,44,preserveAspectRatio=True,anchor='c')
    baseline(690,59,943)
    label(46,780,'Source: Company filings. Moelis materials for Penske Automotive Group, August 18, 2026, p. 9. SEC Exhibit 99(c)(4).',10)
    label(46,795,'1. '+note+'.',10)
    label(782,780,'Preliminary management assumptions',11)
    c.linkURL(source['url'],(46,31,620,48),relative=1)
    c.showPage()
    c.save()
    print(out)


if __name__=='__main__':
    build()
