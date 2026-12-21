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
