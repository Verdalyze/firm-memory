"""Side-by-side review and heading position diagnostic for the two Kestrel exports."""
from io import BytesIO
from pathlib import Path
import subprocess
from statistics import median

from PIL import Image
from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader

ROOT = Path(__file__).resolve().parents[1] / 'corpus/research'
OUT = ROOT/'kestrel-v2/final'
BANK = ROOT.parent/'edgar/0001140361-25-035726/ny20055352x2_ex16-cii'
BOOKS = (ROOT/'kestrel/final/Kestrel.pdf', OUT/'Kestrel-Board.pdf')


def title_band(image):
    # Exclude logo and badges. Count dark ink in the first title line only.
    im = image.convert('RGB').resize((1200, round(image.height*1200/image.width)))
    ys = [y for y in range(58,155)
          if sum(max(im.getpixel((x,y))) < 110 for x in range(65,1135)) >= 28]
    blocks = []
    for y in ys:
        if not blocks or y > blocks[-1][-1]+1:
            blocks.append([])
        blocks[-1].append(y)
    band = max(blocks, key=len)
    return band[0],len(band)


def review():
    books = [PdfReader(pdf) for pdf in BOOKS]
    assert all(len(b.pages)==20 for b in books)
    writer = PdfWriter()
    for i in range(20):
        buf = BytesIO()
        c = Canvas(buf, pagesize=(2470,1015))
        c.setFont('Helvetica',18)
        for x,heading in [(25,'Original'),(1245,'Revision')]:
            c.drawString(x,975,heading)
        c.setStrokeColorRGB(.7,.7,.7)
        c.line(1235,20,1235,985)
        c.showPage()
        c.save()
        page = PdfReader(buf).pages[0]
        for book,x in zip(books,[25,1245]):
            source = book.pages[i]
            scale = 1200/float(source.mediabox.width)
            page.merge_transformed_page(source,Transformation().scale(scale).translate(x,950-scale*float(source.mediabox.height)))
        writer.add_page(page)
    writer.write(OUT/'Before-and-after.pdf')
    # The pairings match exhibit purpose only. No reference content enters the fictional case.
    bank_review = PdfWriter()
    cherry = ROOT.parent/'edgar/0001104659-26-120740/tm2628180d1_ex99-cvii'
    for project, number, target in [('Bruce',1,1),('Bruce',2,2),('Bruce',6,10),
                                    ('Cherry Tree',17,13),('Bruce',9,16),('Bruce',14,17),
                                    ('Cherry Tree',7,19),('Bruce',7,20)]:
        image = next(BANK.glob(f'*slide{number}.jpg') if project=='Bruce' else cherry.glob(f'*img{number:03d}.jpg'))
        buf = BytesIO()
        c = Canvas(buf, pagesize=(2470,1015))
        c.setFont('Helvetica',18)
        c.drawString(25,975,f'Morgan Stanley     /     Project {project}     /     {number}')
        c.drawString(1245,975,f'Linden & Rowe     /     Project Kestrel     /     {target}')
        c.drawImage(ImageReader(str(image)),25,23,1200,927,preserveAspectRatio=True)
        c.setStrokeColorRGB(.7,.7,.7)
        c.line(1235,20,1235,985)
        c.showPage()
        c.save()
        page = PdfReader(buf).pages[0]
        art = books[1].pages[target-1]
        page.merge_transformed_page(art,Transformation().scale(1200/float(art.mediabox.width)).translate(1245,23))
        bank_review.add_page(page)
    bank_review.write(OUT/'Morgan-Stanley-comparison.pdf')
    data = [[title_band(Image.open(next(BANK.glob(f'*slide{n}.jpg')))) for n in (2,6,7,9,12,13,14,18,19)]]
    for book in BOOKS:
        data.append([title_band(Image.open(BytesIO(subprocess.check_output([
            'pdftoppm','-f',str(i),'-singlefile','-scale-to','1200','-png',book])))) for i in range(2,21)])
    for name,rows in zip(('Bruce','Original','Revision'),data):
        print(name, 'median top and height',*[median(col) for col in zip(*rows)],rows)


if __name__=='__main__':
    review()
