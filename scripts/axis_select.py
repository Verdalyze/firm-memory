"""Open-reference Goldman exhibit. Keep price geometry and the visible source text together."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT/'corpus/edgar/0001104659-26-043531/tm2611660d2_ex99-cxiii'
OUT = ROOT/'corpus/research/axis-v2/select'
COLORS = ['20396C','7399C6','AC0000','F58A20','D9D9D9','D9D9D9']


def project(amount):
    return 452.5 + 2.23*amount


def read_ranges(text):
    section = text.split('Summary of Illustrative')[0]
    values = [float(x) for x in re.findall(r'(?m)^\$ (\d+\.\d\d)$',section)]
    if len(values) != 12:
        raise ValueError('Recheck both columns')
    pairs = list(zip(values[:6], values[6:]))
    if any(low >= high for low, high in pairs):
        raise ValueError('Reversed endpoint')
    return pairs, float(re.search(r'Offer: \$ (\d+\.\d\d)',text)[1])


def build():
    import json
    from io import BytesIO
    import subprocess
    import os
    import tempfile
    from PIL import Image
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.dml import MSO_LINE_DASH_STYLE
    from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
    from pptx.util import Pt
    from reportlab.pdfgen.canvas import Canvas
    from scripts.reference_book import prepare

    OUT.mkdir(exist_ok=True, parents=True)
    packet = prepare(BOOK/'exhibit.htm',[5])
    source = packet['pages'][4]
    if source['sha256'] != 'a817e35b9626603fa058d633319c5cd25690c194ee010d3bc8d829721a500b38':
        raise ValueError('Source mapping changed')
    (OUT/'packet.json').write_text(json.dumps(packet,indent=2))
    ranges, offer = read_ranges(source['text'])
    if not all(f'${v:.2f}' in packet['pages'][6]['text'] for v in ranges[1]):
        raise ValueError('Verify printed present value range against page 6')
    original = BOOK/source['image']
    for name,path in [('Source',original),('Earlier',ROOT/'corpus/research/exchange/axis/84-Row+.png')]:
        with Image.open(path) as img:
            w,h=img.size
        pdf=Canvas(str(OUT/(name+'.pdf')),pagesize=(w*.72,h*.72))
        pdf.drawImage(str(path),0,0,w*.72,h*.72)
        pdf.showPage()
        pdf.save()

    def u(x):
        return Pt(x*.72)

    rgb = RGBColor.from_string
    prs=Presentation()
    prs.slide_width,prs.slide_height=u(1100),u(849)
    slide=prs.slides.add_slide(prs.slide_layouts[6])

    def text(x,y,w,h,content,sz,bold=False,color='000000',align=PP_ALIGN.LEFT,italic=False):
        shape=slide.shapes.add_textbox(u(x),u(y),u(w),u(h))
        frame=shape.text_frame
        frame.auto_size=MSO_AUTO_SIZE.NONE
        frame.margin_left=frame.margin_right=frame.margin_top=frame.margin_bottom=0
        frame.word_wrap=False
        frame.vertical_anchor=MSO_ANCHOR.MIDDLE
        frame.text=content
        for p in frame.paragraphs:
            p.alignment=align
            p.font.name='Arial'
            p.font.size=Pt(sz)
            p.font.color.rgb=rgb(color)
            p.font.bold=bold
            p.font.italic=italic
            p.space_before=p.space_after=Pt(0)
            p.line_spacing=1.
        return shape

    def block(x,y,w,h,color,kind=MSO_SHAPE.RECTANGLE):
        sh=slide.shapes.add_shape(kind,u(x),u(y),u(w),u(h))
        sh.fill.solid()
        sh.fill.fore_color.rgb=rgb(color)
        sh.line.fill.background()
        sh._element.xpath('./p:style/a:effectRef')[0].set('idx','0')
        return sh

    def line(x,y,x2,y2,weight=.55):
        sh=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,u(x),u(y),u(x2),u(y2))
        sh.line.color.rgb=rgb('505050')
        sh.line.width=Pt(weight)
        sh._element.xpath('./p:style/a:effectRef')[0].set('idx','0')
        return sh

    mark=BytesIO()
    with Image.open(original) as img:
        img.crop((50,63,120,133)).save(mark,'PNG')
    mark.seek(0)
    slide.shapes.add_picture(mark,u(50),u(63),u(70),u(70))
    title='Summary of Illustrative & Preliminary Financial'
    text(145,62,800,38,title,22,True,'003457')
    text(145,98,280,38,'Analyses',22,True,'003457')
    text(145,136,640,28,'($ in millions, except per share data)',16,True,'003457')
    text(926,67,124,40,'INVESTMENT\nBANKING',11.5,False,'545454',PP_ALIGN.RIGHT)
    line(50,168,1050,168,.65)
    for x,w,heading in [(139,253,'Methodology'),(401,191,'Equity Value per Share'),(600,450,'Comments')]:
        block(x,193,w,28,COLORS[0],MSO_SHAPE.ROUNDED_RECTANGLE).adjustments[0]=.16
        text(x,193,w,28,heading,11,True,'FFFFFF',PP_ALIGN.CENTER)
    for y in (318,405,498,584,671,758):
        line(270 if y==671 else 138,y,390,y)
        line(611,y,1048,y)
    block(115,586,17,173,'D9D9D9')
    text(38,664,171,17,'For Reference',9.5,True,'000000',PP_ALIGN.CENTER,True).rotation=270
    methods=['Discounted\nCash Flow\nAnalysis','Present Value\nof Future\nStock Price',
             'Precedent\nTransactions\nAnalysis','Premia Paid\nAnalysis','Public Market\nPerspectives']
    bases=['Management\nProjections','Management\nProjections','Precedent\nHealthcare\nTransactions',
           'Premium to\nUndisturbed\nPrice of $14.01','52-Week High\nand Low','Forward Analyst\nPrice Targets']
    comments=[
        ['10-Year DCF discounted to 31-Dec-2025','10.0% – 12.0% WACC','1.5% – 2.5% perpetuity growth rate','Terminal D&A reflects 95% of capital expenditures'],
        ['6.0x – 8.0x NTM EV / EBITDA','Cost of equity: 12.2%'],
        ['EBITDA range: 6.2x – 11.2x based on inpatient rehabilitation and long-term acute\ncare precedent transactions since 2009','LTM adjusted EBITDA of $493mm as of 31-Dec-2025 per Select Medical\nManagement'],
        ['U.S. healthcare M&A transactions from $1 – $5bn in enterprise value since 2020,\ncash-only','Undisturbed price of $14.01 as of 24-Nov-2025','12% - 77% premia to undisturbed price (represents minimum to maximum)'],
        ['52-week low: 05-Aug-2025','52-week high: 29-Apr-2025'],
        ['Median: $17.00 per share','Based on 5 analyst price targets']]
    for i,((low,high),cy) in enumerate(zip(ranges,[274,362,451,539,628,716],strict=True)):
        if i<4:
            block(61.5,cy-23,38,38,COLORS[i],MSO_SHAPE.OVAL)
            text(61.5,cy-23,38,38,'ABCD'[i],12,True,'FFFFFF',PP_ALIGN.CENTER)
        if i<5:
            text(147,(671 if i==4 else cy)-32,120,62,methods[i],10,True)
        text(270,cy-32,127,62,bases[i],10)
        x1,x2=project(low),project(high)
        block(x1,cy-29,x2-x1,58,COLORS[i]).name=f'Range {i+1}'
        text(x1-67,cy-12,54,24,f'$ {low:.2f}',9,True,align=PP_ALIGN.RIGHT)
        text(x2+12,cy-12,64,24,f'$ {high:.2f}',9,True)
        y=cy-6.7*sum(c.count('\n')+1 for c in comments[i])-1.5
        for c in comments[i]:
            block(612,y+3.5,6.3,6.3,'294968')
            for part in c.split('\n'):
                text(635,y-1,414,14,part,8)
                y+=13.4
    x=project(offer)
    line(x,222,x,780,.9).line.dash_style=MSO_LINE_DASH_STYLE.DASH
    text(x+5,763,126,20,f'Offer: $ {offer:.2f}',9,True)
    line(50,792,1050,792,.8)
    text(50,794,965,17,'Source: Management Projections, Select Medical public filings, Market data as of 27-Feb-2026',8,italic=True)
    text(1030,797,20,16,'4',8,align=PP_ALIGN.RIGHT)
    slide.notes_slide.notes_text_frame.text=('Open-reference reconstruction of Goldman Sachs, March 2026, printed page 4. '
        'The visible page and page 6 support $14.04 to $25.72. A nonvisible editing note proposes different values. '
        'https://www.sec.gov/Archives/edgar/data/1320414/000110465926043531/tm2611660d2_ex99-cxiii.htm')
    prs.save(OUT/'Revised.pptx')
    config = Path('/opt/homebrew/etc/fonts/fonts.conf')
    env = dict(os.environ, FONTCONFIG_FILE=str(config)) if config.exists() else None
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(['soffice','-env:UserInstallation='+Path(tmp).as_uri(),'--headless','--convert-to','pdf',
                        '--outdir',OUT,OUT/'Revised.pptx'],check=True,env=env)
    subprocess.run(['pdftoppm','-scale-to','1100','-singlefile','-png',OUT/'Revised.pdf',OUT/'Revised'],check=True)


if __name__=='__main__':
    build()
