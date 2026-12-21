"""Review the editable funnel after local export with LibreOffice."""
from io import BytesIO
import json
from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.pdfgen.canvas import Canvas

from process_study import OUT, SOURCE, packet, reconcile
from reference_book import review


def compare(name='Process'):
    data = packet()
    rendered = OUT/(name+'.pdf')
    flags = review(json.loads((OUT/'packet.json').read_text()), data, rendered)[9]
    if any(flags.values()):
        raise ValueError(flags)
    pairs = [(14,4),(8,2),(5,1),(3,0),(1,1)]
    totals = [18,10,6,3,1]
    reconcile(totals,pairs,1)
    for wrong in (totals[:-1]+[2], totals[:3]+[6,1], [18,9,6,3,1]):
        try:
            reconcile(wrong,pairs,1)
        except ValueError:
            continue
        raise ValueError('Missed bidder or participation count error')
    buf = BytesIO()
    c = Canvas(buf, pagesize=(1472,522))
    c.setFont('Helvetica-Bold',15)
    c.drawString(24,492,'AvidXchange    /    Process overview, 5 May 2025    /    Page 9')
    c.drawString(748,492,'Editable PowerPoint reconstruction' if name=='Process' else 'Alternative design    /    Participation and outcome')
    c.linkURL('https://www.sec.gov/Archives/edgar/data/1858257/000114036125022856/ny20049415x2_exc23.htm',
              (24,486,470,510))
    c.drawImage(str(SOURCE/data['pages'][8]['image']),24,80,700,394)
    c.setFont('Helvetica',13)
    c.drawString(24,50,'The last row names TPG twice. Pages 3 and 8 and note (a) identify Corpay as the minority investor.')
    c.drawString(24,29,'The strategic participant joined the sponsor bid. Adding the last two columns would overstate competition.')
    c.drawString(748,50,'Four TPG indications count as one lead bidder. Three leads across the process yielded one active proposal.')
    c.drawString(748,29,'Nine parties showed enough interest for data room access. The exhibit separately counts ten under NDA.')
    c.save()
    sheet = PdfReader(buf).pages[0]
    candidate = PdfReader(rendered).pages[0]
    sheet.merge_transformed_page(candidate,Transformation().scale(700/float(candidate.mediabox.width)).translate(748,80))
    writer = PdfWriter()
    writer.add_page(sheet)
    writer.write(OUT/('Comparison.pdf' if name=='Process' else name+' comparison.pdf'))


if __name__ == '__main__':
    compare()
    compare("Modern2")
