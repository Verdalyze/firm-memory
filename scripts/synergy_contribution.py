"""Open-reference contribution matrix immediately preceding the CIBC synergy bridge."""
import json
import os
import re
import subprocess

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pypdf import PdfWriter

from scripts.native_trends import px, paint, label, font, rgb
from scripts.reference_book import prepare, pdf_text
from scripts.studio_modern_review import sheet
from scripts.synergy import BOOK, OUT, MAROON, INK

GRAY='F1F1F1'
GROUPS=['Share Price','2027E Metrics','2028E Metrics','Reserve Metrics¹,²']
SHARES=[[20,21,20],[20,18,15],[22,19,1],[32,28,20,19]]


def read(text):
    result=[]
    for i,group in enumerate(GROUPS):
        body=text.split(group.split('¹')[0],1)[1]
        if i<3:
            body=body.split(GROUPS[i+1].split('¹')[0])[0]
        else:
            body=body.split('80% 82%')[0]
        rows=[]
        for name,unit,a,b,total,share in re.findall(r'(.+?) (\$/sh|Mboe/d|\$MM|MMboe) (\$?[\d,.]+) (\$?[\d,.]+)(?: (\$?[\d,]+) (\d+%))?',body):
            if i:
                x,y,z=[int(v.strip('$').replace(',','')) for v in (a,b,total)]
                if z-x-y!=int(name.strip()=='Production') or abs(100*y/z-int(share[:-1]))>.5:
                    raise ValueError('Recheck contribution or printed production rounding')
            rows.append([name.strip(),unit,a,b,total,share])
        if len(rows)!=len(SHARES[i]):
            raise ValueError('Check row count')
        pairs=SHARES[i]
        if ' '.join(f'{x}%' for x in [100-y for y in pairs]+pairs) not in text:
            raise ValueError('Review ownership')
        result.append(rows)
    return result


def build():
    packet=json.loads((OUT/'packet.json').read_text())
    if prepare(BOOK/'exhibit.htm',[48])!=packet:
        raise ValueError('Source changed')
    page=packet['pages'][46]
    rows=read(page['text'])
    deck=Presentation()
    deck.slide_width,deck.slide_height=px(1300),px(975)
    s=deck.slides.add_slide(deck.slide_layouts[6])

    def text(x,y,w,h,copy,size=15,b=False,ctr=False,col=INK,italic=False):
        label(s,(x,y,w,h),copy,size,col,b,italic,ctr)

    def rect(x,y,w,h,c='202020'):
        sh=s.shapes.add_shape(MSO_SHAPE.RECTANGLE,*map(px,(x,y,w,h)))
        sh._element.xpath('./p:style/a:effectRef')[0].set('idx','0')
        paint(sh.fill,c)
        sh.line.fill.background()
        return sh

    text(33,40,1200,52,'VI. Transaction Analysis',44,True,col=MAROON)
    text(33,97,530,38,'Contribution Analysis – Management Forecast',23,True,col=MAROON)
    text(550,97,520,38,'(Evaluation Price Deck)',23,col=MAROON,italic=True)
    panel=rect(854,135,415,751,GRAY)
    panel.line.color.rgb=rgb('888888')
    panel.line.width=px(1)
    text(854,134,415,19,'Debt-Adjusted Ownership³',15,True,True)
    rect(857,152,409,1)
    for x,w,name in zip([251,370,489,608,727,857,1064],[116]*5+[203,203],
                        ['Units','Stallion','Grizzly','A + B','% Grizzly','Stallion','Grizzly']):
        text(x,154,w,20,name,15,True,True)
        rect(x,173,w,1.4)
    for i,(group,section,shares,top) in enumerate(zip(GROUPS,rows,SHARES,[207,375,543,710])):
        text(34,top-27,216,21,group,15,True)
        rect(34,top-7,212,1.5)
        widths=[219,119,119,119,119,119]
        table=s.shapes.add_table(len(section),6,*map(px,(31,top,814,44*len(section)))).table
        table.first_row=table.horz_banding=False
        for j,width in enumerate(widths):
            table.columns[j].width=px(width)
        for k,row in enumerate(section):
            for j,value in enumerate(row):
                cell=table.cell(k,j)
                cell.margin_top=cell.margin_bottom=0
                cell.margin_left=cell.margin_right=px(3)
                cell.vertical_anchor=MSO_ANCHOR.MIDDLE
                paint(cell.fill,GRAY if k%2==0 else 'FFFFFF')
                for edge in 'LRTB':
                    line=OxmlElement('a:ln'+edge)
                    line.append(OxmlElement('a:noFill'))
                    cell._tc.get_or_add_tcPr().insert(0,line)
                p=cell.text_frame.paragraphs[0]
                p.text=value
                p.alignment=PP_ALIGN.LEFT if j==0 else PP_ALIGN.CENTER
                font(p.font,15,'161616',False,j==1)
        data=CategoryChartData()
        data.categories=[row[0] for row in reversed(section)]
        data.add_series('Stallion',[(100-y)/100 for y in reversed(shares)],'0%')
        data.add_series('Grizzly',[y/100 for y in reversed(shares)],'0%')
        chart=s.shapes.add_chart(XL_CHART_TYPE.BAR_STACKED,*map(px,(850,top-3,423,44*len(section)+6)),data).chart
        chart.has_title=chart.has_legend=False
        chart.category_axis.visible=chart.value_axis.visible=chart.value_axis.has_major_gridlines=False
        chart.value_axis.minimum_scale,chart.value_axis.maximum_scale=0,1
        chart.plots[0].gap_width=16
        chart.plots[0].overlap=100
        for series,c in zip(chart.series,['003D37','0B736D']):
            paint(series.format.fill,c)
            series.format.line.fill.background()
        for k,v in enumerate(shares):
            x=859+405*(1-v/100)
            y=top+k*44
            text(859,y,x-859,44,f'{100-v}%',15,False,True,'FFFFFF')
            text(min(x,1222),y,max(42,1264-x),44,f'{v}%',15,False,True,'FFFFFF')
    s.shapes.add_picture(str(OUT/'cibc.png'),px(32),px(891),px(193)).name='CIBC'
    text(238,889,978,24,'Grizzly’s 2028E share falls from 21% of EBITDA to 6% of unlevered FCF and 1% on the debt-adjusted FCF measure.',15,True,col=MAROON)
    text(238,916,1000,50,'Source   Company disclosure. CIBC, Project Angus, November 8, 2026, p. 46. Firm Memory reconstruction. Printed production totals exceed rounded inputs by 1 Mboe/d.\n¹ Grizzly includes Connacher. Year-end 2025 reserves rolled forward to year-end 2026.   ² Evaluation Price Deck.\n³ Net debt adjustment uses a blended average multiple. The 1% label sits to the left of its narrow segment.',12)
    text(1235,921,50,31,'46',18,ctr=True)
    s.notes_slide.notes_text_frame.text=page['text']
    deck.save(OUT/'Second.pptx')
    subprocess.run(['soffice',f'-env:UserInstallation=file:///tmp/fmcon{os.getpid()}','--headless','--convert-to','pdf','--outdir',OUT,OUT/'Second.pptx'],check=True)
    pdf=OUT/'Second.pdf'
    result,=pdf_text(pdf)
    for section in rows:
        for row in section:
            if not all(v in result for v in row[2:]):
                raise ValueError(row)
    review=PdfWriter()
    review.add_page(sheet('Greenfire Resources','CIBC   /   November 8, 2026, p. 46','Contribution analysis',BOOK/page['image'],pdf,
        'The left table measures Grizzly’s contribution. The right bars show debt-adjusted ownership. The two measures have different denominators.'))
    review.write(OUT/'Second comparison.pdf')


if __name__=='__main__':
    build()
