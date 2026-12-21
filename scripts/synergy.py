"""Exploratory Greenfire study, CIBC image 48. Inputs and outputs stay local."""
import json
import os
import re
import subprocess

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_TICK_MARK
from pptx.enum.shapes import MSO_SHAPE
from pypdf import PdfWriter

from scripts.native_trends import ROOT, STUDIO, paint, label, px, rgb, font
from scripts.reference_book import prepare, pdf_text
from scripts.studio_modern_review import sheet

BOOK=ROOT/'corpus/edgar/0001213900-26-123393/ea031294901ex99-cv'
OUT=STUDIO/'synergy'
MAROON,TEAL,INK='861638','084E4A','343435'


def verify(page):
    amounts=[int(v.replace(',','')) for v in re.findall(r'\$([\d,]+)(?![.\d,])',page['text'])]
    base,tax,subtotal,other,end,uplift,pv,part,annual,opex,capex,ga,fin=amounts
    if end-base!=uplift or tax+other!=uplift or sum([opex,capex,ga,fin])!=annual:
        raise ValueError('Review NAV and annual run-rate amounts')
    if (subtotal-base-tax,end-subtotal-other)!=(-1,1):
        raise ValueError('Review subtotal discrepancy')
    return amounts


def build():
    OUT.mkdir(exist_ok=True)
    doc=prepare(BOOK/'exhibit.htm',[48])
    (OUT/'packet.json').write_text(json.dumps(doc,indent=2))
    page=doc['pages'][47]
    if len(doc['pages'])!=55 or page['sha256']!='88d7568d785edf92bd8f88e22736ec302f24e70c3fe32433c9243a6827310e10':
        raise ValueError('Recheck source')
    image=BOOK/page['image']
    with Image.open(image) as im:
        im.crop((38,1029,260,1093)).save(OUT/'cibc.png')
    values=verify(page)
    base,tax,subtotal,other,end,uplift,*_=values
    deck=Presentation()
    deck.slide_width,deck.slide_height=px(1300),px(975)
    slide=deck.slides.add_slide(deck.slide_layouts[6])

    def text(x,y,w,h,s,size,col=INK,b=False,center=False,italic=False):
        return label(slide,(x,y,w,h),s,size,col,b,italic,center)

    def box(x,y,w,h,c,oval=False):
        obj=slide.shapes.add_shape(MSO_SHAPE.OVAL if oval else MSO_SHAPE.RECTANGLE,*map(px,(x,y,w,h)))
        paint(obj.fill,c)
        obj.line.fill.background()
        obj._element.xpath('./p:style/a:effectRef')[0].set('idx','0')
        return obj

    text(33,40,1200,52,'VI. Transaction Analysis',44,MAROON,True)
    text(33,97,565,38,'Illustrative Synergy Value Analysis – 2P Forecast¹',23,MAROON,True)
    text(592,97,500,38,'(Evaluation Price Deck)',23,MAROON,italic=True)
    for y,copy in [(145,f'Operating and financing synergies account for ${other} MM ({other/uplift:.0%}) of the ${uplift} MM NAV uplift. Consolidating Grizzly’s tax pools adds ${tax} MM.'),
                   (182,'If taxable income covers the $2.1 B closing non-capital loss balance (~$2.0 B from Grizzly), the present value of tax savings is\n~$443 MM (~$416 MM from Grizzly), discounted one year at 9.00%. Only the incremental benefit enters the NAV bridge.')]:
        text(30,y,22,25,'•',18,MAROON)
        text(56,y,1210,25 if y==145 else 47,copy,18)
    box(33,251,1234,30,TEAL)
    text(372,251,349,30,'Illustrative Stallion Pro Forma NAV Analysis',16,'FFFFFF',True)
    text(721,251,400,30,'(9.00% Discount Rate, $MM)',16,'FFFFFF',italic=True)
    data=CategoryChartData()
    data.categories=['NAV (No Tax or Other Synergies)','Tax Synergies','NAV (Tax Synergies)','Operational and Financing Synergies','NAV (All Synergies)']
    data.add_series('Invisible offset',[0,base,0,subtotal,0])
    data.add_series('NAV or increase, $MM',values[:5])
    chart=slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED,*map(px,[19,286,1262,455]),data).chart
    chart.has_title=chart.has_legend=False
    axis=chart.value_axis
    axis.minimum_scale,axis.maximum_scale=13900,16100
    axis.visible=axis.has_major_gridlines=False
    x=chart.category_axis
    x.major_tick_mark=XL_TICK_MARK.OUTSIDE
    font(x.tick_labels.font,14,'111111',False)
    x.format.line.color.rgb=rgb(INK)
    x.format.line.width=px(1)
    chart.plots[0].gap_width=100
    chart.plots[0].overlap=100
    chart.series[0].format.fill.background()
    for point,c in zip(chart.series[1].points,['037D71','B5EDC9','BEBEBE','B5EDC9','003D37']):
        paint(point.format.fill,c)
        point.format.line.fill.background()
    for i,(v,y) in enumerate(zip(values[:5],[403,386,386,312,312])):
        text(103+242.5*i,y,124,21,f'${v:,}',14,'111111',center=True)
    for i,copy in enumerate([
        'Stallion and Grizzly retain separate tax pools.\nNo operating or financing savings are assumed.',
        'The merged entity consolidates tax pools,\nincluding $2.0 B of Grizzly losses at closing.\nNo other savings are assumed.',
        'Full annual savings of $75 MM comprise\n$15 MM each in operating and capital costs,\n$5 MM in G&A and $40 MM in financing.']):
        left=33+418*i
        obj=box(left,759,400,109,'F5FBFA')
        obj.line.color.rgb=rgb('93ABA8')
        obj.line.width=px(1)
        box(left-6,753,23,23,TEAL,True)
        text(left-6,753,23,23,'ABC'[i],14,'FFFFFF',True,True)
        text(left+21,770,375,88,copy,15)
    pic=slide.shapes.add_picture(str(OUT/'cibc.png'),px(32),px(891),px(193))
    pic.name='CIBC'
    text(238,883,1010,72,'Source   Company disclosure. CIBC, Project Angus, November 8, 2026, p. 47. Firm Memory reconstruction. Effective January 1, 2027.\n¹ Hangingstone, Great Divide and Stallion year-end 2025 reserves rolled forward to year-end 2026. Chart starts at $13,900 MM.\nThe tax subtotal is $1 MM below the first two bars combined. The next step adds $395 MM versus $394 MM shown. Both differences cancel.',13)
    text(1235,921,50,31,'47',18,center=True)
    slide.notes_slide.notes_text_frame.text=page['text']
    deck.save(OUT/'Study.pptx')
    subprocess.run(['soffice',f'-env:UserInstallation=file:///tmp/fmgreen{os.getpid()}','--headless','--convert-to','pdf','--outdir',OUT,OUT/'Study.pptx'],check=True)
    pdf=OUT/'Study.pdf'
    rendered=Presentation(OUT/'Study.pptx').slides[0]
    bars,=[obj.chart for obj in rendered.shapes if obj.has_chart]
    offset,amount=bars.series
    if offset.values!=(0,base,0,subtotal,0) or list(amount.values)!=values[:5]:
        raise ValueError('Check embedded bridge')
    share=amount.values[3]/(amount.values[-1]-amount.values[0])
    result,=pdf_text(pdf)
    if f'{share:.0%}' not in result:
        raise ValueError('Check share of increase')
    if not all(f'${v:,}' in result for v in values):
        raise ValueError('Review image labels')
    review=PdfWriter()
    review.add_page(sheet('Greenfire Resources','CIBC   /   November 8, 2026, p. 47','Synergy analysis',image,pdf,
        'Operating and financing savings drive 81% of the NAV uplift. The $443 MM tax savings estimate and the $92 MM incremental tax benefit measure different things.'))
    review.write(OUT/'Comparison.pdf')


if __name__=='__main__':
    build()
