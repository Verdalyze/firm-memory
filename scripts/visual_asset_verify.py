"""Verify the native workbook, bar geometry, printed labels and asset counts after export."""
from io import BytesIO
from math import isclose
from statistics import median
from zipfile import ZipFile

from scripts.visual_asset_fleet import OUT, entries, evidence


def signed_bars(bars, values):
    if len(bars) != len(values):
        raise ValueError('Unexpected bar count')
    baseline = median([r['bottom'] if v>0 else r['top'] for r,v in zip(bars,values)])
    scale = median([(r['bottom']-r['top'])/abs(v) for r,v in zip(bars,values)])
    for bar,value in zip(bars,values):
        top, bottom = sorted([baseline,baseline-scale*value])
        if max(abs(top-bar['top']),abs(bottom-bar['bottom']))>.1:
            raise ValueError('Bar direction or magnitude differs from workbook')


def verify():
    from openpyxl import load_workbook
    import pdfplumber
    from pptx import Presentation
    source, text=evidence()
    rows=entries(text[18:22])
    values=[v for _,a,b in rows for v in (a,b)]
    pptx=OUT/'Fleet.pptx'
    with ZipFile(pptx) as z:
        book, = [n for n in z.namelist() if n.endswith('.xlsx')]
        actual=list(load_workbook(BytesIO(z.read(book))).active.values)
        assert actual[0][1:] == tuple(text[22].split(': ')[1].split('; '))
        for a,b in zip(actual[1:],rows,strict=True):
            assert a[0]==b[0] and all(isclose(x,y) for x,y in zip(a[1:],b[1:]))
    slide, = Presentation(pptx).slides
    for field in text[3:5]:
        count,name=field.split(' ',1)
        assert sum(s.name.startswith(name+' ') for s in slide.shapes)==int(count[:-1])
    with pdfplumber.open(OUT/'Fleet.pdf') as doc:
        page, = doc.pages
        bars=sorted([r for r in page.rects if 380<r['top']<480 and 42<r['width']<45],key=lambda r:r['x0'])
        signed_bars(bars,values)
        labels=sorted([r for r in page.extract_words() if r['top']>380 and '%' in r['text']],key=lambda r:r['x0'])
        for r,v,b in zip(labels,values,bars,strict=True):
            assert r['text']==(f'({-v:.1%})' if v<0 else f'{v:.1%}')
            assert b['x0']<(r['x0']+r['x1'])/2<b['x1']
        raw=''.join(''.join(c['text'] for c in page.chars).split())
        for field in text[1:18]+[text[23],text[27]]:
            assert ''.join(field.split()) in raw,field
    print('Fleet and metrics checked. Workbook matches all eight amounts, bars and labels.')


def compare():
    from reportlab.pdfgen.canvas import Canvas
    from pypdf import PdfReader, PdfWriter, Transformation
    source,_=evidence()
    buf=BytesIO()
    c=Canvas(buf,pagesize=(1644,690))
    c.setFont('Helvetica-Bold',16)
    c.drawString(20,658,'Evercore    /    Filed exhibit, printed page 3')
    c.drawString(832,658,'Editable reconstruction    /    PowerPoint exported through LibreOffice')
    c.drawImage(str(source),20,38,792,612)
    c.setFont('Helvetica',12)
    c.drawString(20,16,'Original source image. This study preserves the adviser’s views as of the book date.')
    c.drawString(832,16,'The 13 ship images are individually movable. The legend and pictograms need manual updates after data changes.')
    c.save()
    page=PdfReader(buf).pages[0]
    page.merge_transformed_page(PdfReader(OUT/'Fleet.pdf').pages[0],Transformation().translate(832,38))
    writer=PdfWriter()
    writer.add_page(page)
    writer.write(OUT/'Fleet-comparison.pdf')


if __name__=='__main__':
    verify()
    compare()
