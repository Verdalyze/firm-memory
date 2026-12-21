"""Exploratory source-to-render control for a growth rate spanning two vintages."""
from hashlib import sha256
from io import BytesIO
import json
import os
import re
import subprocess
from zipfile import ZipFile


def growth_interval(prior, current):
    return tuple(100*((current+delta)/(prior-delta)-1) for delta in (-.5,.5))


def compatible(prior, current, printed):
    low,high=growth_interval(prior,current)
    return low<=printed+.05 and high>=printed-.05


def revenue(slide):
    import openpyxl
    chart,=[o.chart for o in slide.shapes if o.has_chart and 'revenue' in o.chart.series[0].name]
    data=chart.part.chart_workbook.xlsx_part.blob
    sheet=openpyxl.load_workbook(BytesIO(data),data_only=True).active
    for i,series in enumerate(chart.series):
        values=[sheet.cell(row+2,2*i+2).value for row in range(len(series.values))]
        assert sheet.cell(1,2*i+2).value==series.name and values==list(series.values)
    return [sum(col) for col in zip(*(s.values for s in chart.series),strict=True)]


def pdf_row(page, left, right, top, bottom, regex):
    cells=[w for w in page.extract_words() if left<w['x0']<right and top<w['top']<bottom and re.fullmatch(regex,w['text'])]
    return [w['text'] for w in sorted(cells,key=lambda w:w['x0'])]


def check(page, forecast, growth):
    assert pdf_row(page,355,636,204,476,r'\$[\d,]+')==[f'${x:,}' for x in forecast]
    if pdf_row(page,355,636,550,577,r'\d+\.\d%')!=growth:
        raise ValueError('Growth row differs in value or order')


def run():
    import pdfplumber
    from pptx import Presentation
    from pptx.util import Pt
    from pypdf import PdfWriter
    from scripts.operating import folder,out,sheet
    slim=out.parent/'slim'
    target=out.parent/'crosscheck'
    target.mkdir(exist_ok=True)
    doc=json.loads((out/'packet.json').read_text())
    assert len(doc['pages'])==18 and sha256((folder/'exhibit.htm').read_bytes()).hexdigest()==doc['sha256']
    for page in doc['pages']:
        assert sha256((folder/page['image']).read_bytes()).hexdigest()==page['sha256']
    history,plan,dcf=[doc['pages'][i]['text'] for i in (4,5,16)]
    assert 'preliminary' in history and 'August 2025' in plan
    amounts=re.findall(r'\$[\d,]+',dcf.split('Growth (%)')[0])[:5]
    rates=re.findall(r'\d+\.\d%',dcf.split('Growth (%)')[1])[:5]
    assert ' '.join(amounts) in ' '.join(plan.split()) and ' '.join(rates) in plan
    forecast=[int(s[1:].replace(',','')) for s in amounts]
    prior=int(re.search(r'\$([\d,]+)\s+‘16A',history.split('‘25E',1)[1])[1].replace(',',''))
    with ZipFile(slim/'PowerPoints.zip') as archive:
        slide=Presentation(BytesIO(archive.read('Mister Car Wash.pptx'))).slides[0]
        assert revenue(slide)[-1]==prior
    with pdfplumber.open(slim/'Studies.pdf') as book:
        assert pdf_row(book.pages[0],60,500,350,600,r'\$[\d,]+')[-1]==f'${prior:,}'
    deck=Presentation(out/'final/Plan.pptx')
    page=deck.slides[0]
    assert [v-t for v,t in zip(revenue(page),forecast,strict=True)]==[0,0,1,0,0]
    with pdfplumber.open(out/'final/Plan.pdf') as pdf:
        check(pdf.pages[0],forecast,rates)
    flags=[compatible(prev,cur,float(r[:-1])) for prev,cur,r in zip([prior]+forecast[:-1],forecast,rates,strict=True)]
    print('Annual rounding intervals compatible',flags,'2026E growth bounds',growth_interval(prior,forecast[0]))
    assert flags==[False,True,True,True,True]

    def export(path):
        deck.save(path)
        subprocess.run(['soffice',f'-env:UserInstallation=file:///tmp/fm-growth-{os.getpid()}',
                        '--headless','--convert-to','pdf','--outdir',target,path],check=True)
        return path.with_suffix('.pdf')

    note,=[o for o in page.shapes if o.name=='Bridge']
    note.height=Pt(39)
    note.text_frame.paragraphs[0].runs[0].text='The August plan implies 544 sites at year-end 2025. From the preliminary count of 548, the 584-site target requires 36 net additions.'
    p=note.text_frame.add_paragraph()
    rebased=100*(forecast[0]/prior-1)
    p.text=(f'The plan shows {rates[0]} revenue growth in 2026. From preliminary 2025 revenue of ${prior:,}m, '
            f'the ${forecast[0]:,}m target implies {rebased:.1f}%.')
    p.font.name='Arial'
    p.font.size=Pt(13)
    result=export(target/'Plan.pptx')
    with ZipFile(result.with_suffix('.pptx')) as revised,ZipFile(out/'final/Plan.pptx') as original:
        for name in original.namelist():
            if name.endswith('.xlsx'):
                assert revised.read(name)==original.read(name)
    with pdfplumber.open(result) as rendered:
        check(rendered.pages[0],forecast,rates)
        assert 'implies 6.8%' in rendered.pages[0].extract_text()
    comparison=PdfWriter()
    comparison.add_page(sheet('Mister Car Wash','Centerview Partners, printed page 5','Revenue growth and site additions',
        folder/doc['pages'][5]['image'],result,
        'The August plan and preliminary 2025 revenue use different bases. Rounding the two annual totals cannot explain the growth difference.'))
    comparison.write(target/'Comparison.pdf')

    cells=sorted([o for o in page.shapes if o.name=='Annual value' and 355<o.left.pt<636 and 550<o.top.pt<577],key=lambda o:o.left)
    assert [o.text for o in cells]==rates
    a,b=[o.text_frame.paragraphs[0].runs[0] for o in cells[:2]]
    a.text,b.text=b.text,a.text
    damaged=export(target/'Negative-control-only.pptx')
    with pdfplumber.open(damaged) as pdf:
        assert sorted(pdf_row(pdf.pages[0],355,636,550,577,r'\d+\.\d%'))==sorted(rates)
        try:
            check(pdf.pages[0],forecast,rates)
        except ValueError as exc:
            print('Negative control rejected',exc)
        else:
            raise AssertionError('Swapped rates passed')


if __name__=='__main__':
    run()
