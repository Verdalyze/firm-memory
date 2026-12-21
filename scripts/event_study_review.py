"""Comparison preserving timestamps and output resolution."""
from io import BytesIO
import json
from pypdf import PdfReader,PdfWriter,Transformation
from reportlab.pdfgen.canvas import Canvas
from event_study import OUT,BOOK,check,prepare
from reference_book import review


def compare():
    check()
    packet=json.loads((OUT/'packet.json').read_text())
    pdf=OUT/'Events.pdf'
    flags=review(packet,prepare(BOOK/'exhibit.htm',[28]),pdf)[28]
    if flags!={'check_omissions':['$12.042'],'check_additions':['$12.04']}:
        raise ValueError(flags)
    buf=BytesIO()
    c=Canvas(buf,pagesize=(2048,842))
    c.setFont('Helvetica-Bold',17)
    c.drawString(16,808,'Accelerant Holdings    /    Houlihan Lokey, August 13, 2026    /    Page 28')
    c.linkURL('https://www.sec.gov/Archives/edgar/data/1997350/000110465926120740/tm2628180d1_ex99-ciii.htm',(16,803,640,827))
    c.drawString(1032,808,'Reconstruction with editable event captions and dated earnings releases')
    c.drawImage(str(BOOK/packet['pages'][27]['image']),16,43,999,750)
    c.setFont('Helvetica',15)
    c.drawString(16,18,'The $21.00 marker is the IPO offering price. The August 10 close is $12.04. The superscript 2 is a footnote.')
    c.drawString(1032,18,'The price and volume plot is a source crop. Event timing alone cannot establish why the stock moved.')
    c.save()
    sheet=PdfReader(buf).pages[0]
    candidate=PdfReader(pdf).pages[0]
    sheet.merge_transformed_page(candidate,Transformation().translate(1032,43))
    writer=PdfWriter()
    writer.add_page(sheet)
    writer.write(OUT/'Comparison.pdf')


if __name__=='__main__':
    compare()
