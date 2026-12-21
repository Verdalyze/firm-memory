"""Compare local PowerPoint render to filing and probe geometry outside the note."""
from io import BytesIO
import json
import subprocess
from PIL import Image, ImageChops, ImageStat
from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.pdfgen.canvas import Canvas
from milestone_signing import BOOK, OUT, verify
from reference_book import prepare, review


def compare():
    pdf = OUT/'Signing.pdf'
    subprocess.run(['pdftoppm','-scale-to','1258','-singlefile','-png',str(pdf),str(OUT/'Signing')],check=True)
    groups, page = verify()
    verify(OUT/'Signing.png')
    if sum(d for _,tasks in groups for _,_,_,d in tasks)!=10:
        raise ValueError('Expected ten milestones')
    report = review(json.loads((OUT/'packet.json').read_text()),prepare(BOOK/'exhibit.htm',[4]),pdf)
    if any(report[4].values()):
        raise ValueError(report)
    src = BOOK/page['image']
    with Image.open(src) as a, Image.open(OUT/'Signing.png') as b:
        print('Full-page mean absolute RGB error',ImageStat.Stat(ImageChops.difference(a,b)).mean)
    buf = BytesIO()
    c = Canvas(buf,pagesize=(1648,720))
    c.setFont('Helvetica-Bold',15)
    c.drawString(22,690,'Utz Brands    /    BofA Securities, June 15, 2026    /    Printed page 2')
    c.linkURL('https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxiii.htm',(22,680,580,710))
    c.drawString(834,690,'Editable PowerPoint reconstruction')
    c.drawImage(str(src),22,64,792,612)
    c.setFont('Helvetica',13)
    c.drawString(22,35,'The proposed schedule puts financing commitment on July 15, signing on July 16 and announcement on July 17.')
    c.drawString(834,35,'The JV agreement would be agreed at signing and executed at closing. Dates are illustrative.')
    c.save()
    sheet = PdfReader(buf).pages[0]
    candidate = PdfReader(pdf).pages[0]
    sheet.merge_transformed_page(candidate,Transformation().scale(792/float(candidate.mediabox.width)).translate(834,64))
    writer = PdfWriter()
    writer.add_page(sheet)
    writer.write(OUT/'Comparison.pdf')


if __name__ == '__main__':
    compare()


def schedule_comparison():
    book = prepare(BOOK/'exhibit.htm',[4,5])
    pdf = OUT/'Schedule.pdf'
    flags = review(json.loads((OUT/'both.json').read_text()),book,pdf)
    if any(any(row.values()) for row in flags.values()):
        raise ValueError(flags)
    buf = BytesIO()
    c = Canvas(buf,pagesize=(1648,720))
    c.setFont('Helvetica-Bold',15)
    c.drawString(22,690,'Utz Brands    /    BofA Securities, June 15, 2026    /    Printed page 3')
    c.linkURL('https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxiii.htm',(22,680,580,710))
    c.drawString(834,690,'Editable PowerPoint reconstruction')
    c.drawImage(str(BOOK/book['pages'][4]['image']),22,64,792,612)
    c.setFont('Helvetica',12)
    c.drawString(22,40,'The bank used July 17 as the announcement date. Utz later reported signing on July 20 and announced on July 21.')
    c.drawString(22,21,'Both actual dates were four days later than planned. The reconstructed pages retain the original schedule.')
    c.linkURL('https://www.sec.gov/Archives/edgar/data/1739566/000119312526467096/d196051d8k.htm',(270,32,470,52))
    c.linkURL('https://investors.utzsnacks.com/news/news-details/2026/Utz-Brands-Inc--and-Intersnack-Group-GmbH--Co--KG-Announce-Agreement-to-Take-Utz-Private-and-Partnership-with-Founding-Family/default.aspx',(470,32,680,52))
    c.drawString(834,40,'The HSR and SEC comment windows overlap on September 15–20. The bank allows at least 30 days for SEC responses.')
    c.drawString(834,21,'Comments received on September 30 would leave October 30 as the earliest clearance date under this assumption.')
    c.save()
    sheet = PdfReader(buf).pages[0]
    candidate = PdfReader(pdf).pages[1]
    sheet.merge_transformed_page(candidate,Transformation().scale(792/float(candidate.mediabox.width)).translate(834,64))
    writer = PdfWriter()
    writer.add_page(PdfReader(OUT/'Comparison.pdf').pages[0])
    writer.add_page(sheet)
    writer.write(OUT/'Schedule comparison.pdf')
