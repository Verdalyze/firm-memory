"""Audit native cells and visible contract states before producing a local comparison."""
from io import BytesIO
import subprocess
from PIL import Image
from pptx import Presentation
from reportlab.pdfgen.canvas import Canvas
from pypdf import PdfReader, PdfWriter, Transformation
from scripts.coverage_transfer import OUT, packet, bands, table


def verify():
    source,t=packet()
    deck=Presentation(OUT/'Coverage.pptx')
    slide,=deck.slides
    grid,=[s.table for s in slide.shapes if s.has_table]
    redactions=0
    for expected,row in zip(table(t),grid.rows,strict=True):
        for value,cell in zip(expected,row.cells,strict=True):
            if value=='[redacted]':
                redactions+=1
                assert not cell.text
            else:
                assert value==cell.text
    assert redactions==sum(s.name=='Redacted' for s in slide.shapes)
    subprocess.run(['pdftoppm','-singlefile','-scale-to','1584','-png',OUT/'Coverage.pdf',OUT/'export'],check=True)
    original=list(bands(Image.open(source)))
    output=list(bands(Image.open(OUT/'export.png')))
    if original!=output:
        raise ValueError('Inspect the rendered duration bands')
    print('Matched',len(original),'rows,',sum(map(len,output)),'runs and',redactions,'blank redactions')
    return source


def comparison(source):
    buf=BytesIO()
    c=Canvas(buf,pagesize=(1644,690))
    c.setFont('Helvetica-Bold',16)
    c.drawString(20,658,'Evercore    /    Charter schedule, exhibit 99(c)(3), page 1')
    c.drawString(832,658,'Editable reconstruction    /    PowerPoint exported through LibreOffice')
    c.drawImage(str(source),20,38,792,612)
    c.setFont('Helvetica',12)
    c.drawString(20,16,'The firm period ends before the optional extension. The source marks 2.5 years firm and 4.7 years including options.')
    c.drawString(832,16,'The bars follow the visible boundaries. Read the original contract for precise dates. Source redactions remain blank.')
    c.save()
    page=PdfReader(buf).pages[0]
    page.merge_transformed_page(PdfReader(OUT/'Coverage.pdf').pages[0],Transformation().translate(832,38))
    writer=PdfWriter()
    writer.add_page(page)
    writer.write(OUT/'Coverage-comparison.pdf')


if __name__=='__main__':
    comparison(verify())
