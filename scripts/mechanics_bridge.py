"""Reconcile Goldman Sachs' December 4 and December 15 Project Jewel funding schedules."""
from io import BytesIO
import json
import os
import subprocess

from PIL import Image
from pptx import Presentation
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.oxml.xmlchemy import OxmlElement
from pypdf import PdfWriter

from scripts.mechanics import NAVY, RED, SOURCE, OUT, label, style, units, rgb, prepare, sheet

EARLY = SOURCE.parent/'tm2534023d8_ex99-ciii'


def rule(s,x,y,w,h=1,color=NAVY,dashed=False):
    box = s.shapes.add_shape(MSO_SHAPE.RECTANGLE,*map(units,(x,y,w,h)))
    box._element.xpath('./p:style/a:effectRef')[0].set('idx','0')
    if dashed:
        box.fill.background()
        box.line.color.rgb = rgb(color)
        box.line.width = units(1.7)
        box.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    else:
        box.fill.solid()
        box.fill.fore_color.rgb = rgb(color)
        box.line.fill.background()


def grid(s,x,y,heading,rows,uses=False):
    label(s,x,y,470,22,heading,14,True,'283F60','center')
    rule(s,x,y+22,470,2)
    label(s,x+327,y+29,143,14,'Delta to $46 / Share Proposal',9.3,True,NAVY,'center')
    rule(s,x+327,y+43,143)
    for j,v in enumerate([46,48,50,52,48,50,52]):
        label(s,x+117+48*j+int(j>=4)*17,y+44,48,27,f'${v} /\nShare',9.3,True,NAVY,'center')
    rule(s,x+117,y+73,353,2)
    t = s.shapes.add_table(len(rows),9,*map(units,(x,y+75,470,len(rows)*38))).table
    t.first_row = t.horz_banding = False
    for j,width in enumerate([117,48,48,48,48,17,48,48,48]):
        t.columns[j].width = units(width)
    for i,(name,vals,delta) in enumerate(rows):
        total = i == len(rows)-1
        for j,v in enumerate([name,*vals,'',*delta]):
            cell = t.cell(i,j)
            cell.margin_left = cell.margin_right = units(2)
            cell.margin_top = cell.margin_bottom = 0
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb('E3ECF4' if total else 'D0D0D0' if j>=6 and not v else 'FFFFFF')
            for edge in 'LRTB':
                line = OxmlElement('a:ln'+edge)
                line.append(OxmlElement('a:noFill'))
                cell._tc.get_or_add_tcPr().insert(0,line)
            style(cell.text_frame,v,9.6,total,align='left' if j==0 else 'center')
    rule(s,x,y+75+38*(len(rows)-1),470,1.6,'161616')
    if not uses:
        rule(s,x+123,y+75+38*4+7,182,24,RED,True)
    for off in range(27,75+38*len(rows)-4,8):
        rule(s,x+317,y+off,1,4,'696969')


def build():
    OUT.mkdir(exist_ok=True)
    packet = prepare(EARLY/'exhibit.htm',[9,10])
    later = prepare(SOURCE/'exhibit.htm',[3])
    assert packet['sha256']=='77f9ac4958d46ba62f7137ce151c3804dc5c3396ae8372ccc99a85c77198b27d'
    assert 'New Cash Equity 1,742' in later['pages'][2]['text']
    (OUT/'ciii.json').write_text(json.dumps(packet,indent=2))
    original = EARLY/packet['pages'][9]['image']
    deck = Presentation()
    deck.slide_width,deck.slide_height = units(1100),units(849)
    s = deck.slides.add_slide(deck.slide_layouts[6])
    mark = BytesIO()
    Image.open(original).crop((49,62,120,134)).save(mark,'PNG')
    s.shapes.add_picture(mark,units(49),units(62),units(71),units(72)).name = 'Goldman Sachs, source exhibit'
    label(s,145,64,785,40,'Illustrative Sources and Uses at Various Share Prices (2/2)',27.9,True,NAVY)
    label(s,145,102,791,33,'($ in millions, except per share)  |  Assumes $450mm Cash Required on BS',22.2,True,NAVY)
    for i,v in enumerate(['INVESTMENT','BANKING']):
        label(s,916,66+i*20,134,20,v,16,False,'515151','right')
    stamp = label(s,683,29,367,30,'DRAFT Preliminary – Subject to Refinement',16.5,True,RED,'center')
    stamp.line.color.rgb = rgb(RED)
    stamp.line.width = units(1.3)
    for y in (167,792):
        rule(s,50,y,1000,1,'242424')
    for y in range(192,780,8):
        rule(s,550,y,1,4,'696969')
    blank = ['']*3
    dash = ['-']*3
    total = ['$ 7,733','$ 8,045','$ 8,360','$ 8,670']
    diff = ['$ 312','$ 627','$ 937']
    grid(s,50,172,'Sources',[
        ('Excess Cash¹',['$ 547']*4,blank),('Debt Issuance²',['2,000']*4,blank),
        ('Pref. Equity Issuance²',['1,000']*4,blank),('Trian Equity Roll³˒⁴',['1,466','1,530','1,593','1,657'],blank),
        ('New Cash Equity',['2,720','2,969','3,220','3,466'],['249','500','746']),('Total Sources',total,diff)])
    grid(s,579,172,'Uses',[
        ('Equity Purchase Price⁴',['$ 7,113','$ 7,425','$ 7,737','$ 8,050'],['312','624','937']),
        ('Debt',['395']*4,dash),('Transaction Expenses⁵',['225']*4,dash),('Total Uses',total,diff)],True)
    grid(s,50,482,'(/) LTM Q3 2025 EBITDA',[
        ('Excess Cash¹',['0.7 x']*4,blank),('Debt Issuance²',['2.6']*4,blank),
        ('Pref. Equity Issuance²',['1.3']*4,blank),('Trian Equity Roll³˒⁴',['1.9','2.0','2.1','2.1'],blank),
        ('New Cash Equity',['3.5','3.8','4.1','4.5'],['0.3 x','0.6 x','1.0 x']),
        ('Total Sources',['10.0 x','10.4 x','10.8 x','11.2 x'],['0.4 x','0.8 x','1.2 x'])])
    label(s,579,426,470,22,'Change in new cash equity across proposals',14,True,'283F60','center')
    rule(s,579,448,470,2)
    movements = [('Dec. 4 at $46 per share',2720),('Higher equity purchase price',7270-7113),
                 ('Higher transaction fees',250-225),('Additional bank financing',2000-2600),
                 ('Additional excess cash',547-800),('Seed capital at midpoint',-275),
                 ('Additional Trian rollover',1466-1498)]
    assert sum(v for _,v in movements)==1742 and 8360-(7737+395+225)==3
    for i,(name,v) in enumerate(movements+[('Dec. 15 at $47 per share',1742)]):
        y = 457+i*24
        if i==7:
            rule(s,579,y,470,24,'E3ECF4')
            rule(s,579,y,470,1.5,'161616')
        label(s,586,y,318,24,name,13,i in (0,7))
        label(s,916,y,124,24,f'${v:,}' if i in (0,7) else f'({-v:,})' if v<0 else f'+{v}',13,i in (0,7),align='right')
    for i,txt in enumerate([
            'New cash equity falls $978 million. Reducing the required cash balance',
            'from $450 million to a $300 million minimum explains at most $150 million',
            'of the $253 million rise in excess cash. At least $103 million is unexplained.',
            'In the $50 case above, the listed uses sum to $8,357 million. The bank',
            'shows $8,360 million. This $3 million difference remains unexplained.']):
        label(s,581,656+i*21+(10 if i>2 else 0),468,21,txt,13,False,NAVY if i<3 else '73332B')
    for i,line in enumerate([
        'Source: Goldman Sachs, Project Jewel, Dec. 4, 2025, p. 10. Firm Memory added the comparison to Dec. 15, p. 3. ¹ Cash of $997 million less $450 million for operations. ² Assumes $2 billion in debt and $1 billion in preferred equity.',
        '³ Trian rolls its 31,867,800 shares as of Oct. 26, 2025. ⁴ Management estimates 154,625,624, 154,688,073, 154,745,527 and 154,798,561 diluted shares at $46, $48, $50 and $52 per share, respectively.',
        '⁵ Illustrative transaction expenses of $225 million. The comparison uses the displayed figures for each proposal. The December 15 balance sheet cash figure is not disclosed on the funding schedule.']):
        label(s,50,798+i*12,982,12,line,9.35,italic=True)
    label(s,1030,795,20,20,'10',12,align='right')
    deck.save(OUT/'Bridge.pptx')
    subprocess.run(['soffice',f'-env:UserInstallation=file:///tmp/fm-bridge-{os.getpid()}','--headless',
                    '--convert-to','pdf','--outdir',OUT,OUT/'Bridge.pptx'],check=True)
    writer = PdfWriter()
    writer.add_page(sheet('Janus Henderson   /   Financing assumptions','Goldman Sachs, December 4, page 10',
                    'Firm Memory reconstruction with comparison to December 15',original,OUT/'Bridge.pdf',
                    'The $47 proposal requires $978 million less new cash equity than the earlier $46 proposal. The separate $50 case has a $3 million discrepancy.'))
    writer.write(OUT/'BridgeComparison.pdf')


if __name__ == '__main__':
    build()
