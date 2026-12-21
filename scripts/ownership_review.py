"""Check arrow direction independently of the usual numeric token comparison."""
from io import BytesIO
import json
from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.pdfgen.canvas import Canvas

from ownership_guess import BOOK, OUT, Presentation, prepare
from reference_book import review

# Start and end positions visually read from the two filed pages. A five-point
# tolerance accommodates arrowheads that meet the perimeter of a symbol.
FLOWS = [
    {'Cash to Guess':(585,305,677,305),'Cash to Public':(734,277,665,211),
     'Cash to Debt':(734,277,803,211),'Legal rights to ABG-Gold UK':(635,424,544,333),
     'Economic rights to ABG-Gold UK':(803,452,513,333)},
    {'License to Gold OpCo':(533,510,747,527),'Royalties to Gold IPCo':(747,542,510,510)}]


def verify(deck):
    for slide,expected in zip(deck.slides,FLOWS,strict=True):
        lines={}
        for obj in slide.shapes:
            if obj.name in expected:
                lines.setdefault(obj.name,[]).append(obj)
        if lines.keys()!=expected.keys():
            raise ValueError('Missing transaction path')
        for name,segments in lines.items():
            tip = [bool(o._element.xpath('.//a:tailEnd[@type="triangle"]')) for o in segments]
            if tip!=[False]*(len(tip)-1)+[True]:
                raise ValueError('Incorrect arrow direction')
            for a,b in zip(segments,segments[1:]):
                if (a.end_x,a.end_y)!=(b.begin_x,b.begin_y):
                    raise ValueError('Disconnected path')
            first,last=segments[0],segments[-1]
            coords=(first.begin_x,first.begin_y,last.end_x,last.end_y)
            if any(abs(v.pt-e)>5 for v,e in zip(coords,expected[name])):
                raise ValueError('Wrong entity at path boundary')


def build_comparison():
    deck=Presentation(OUT/'Structure.pptx')
    verify(deck)
    book=prepare(BOOK/'exhibit.htm',[7,8])
    pdf=OUT/'Structure.pdf'
    diff=review(json.loads((OUT/'packet.json').read_text()),book,pdf)
    if any(any(row.values()) for row in diff.values()):
        raise ValueError(diff)
    writer=PdfWriter()
    notes=[
        ('The insider group held 51% of public Guess. The proposed 51% interests concern two different IP entities.',
         'ABG contributes cash. Separate transfers cover legal rights and economic interests in the intellectual property.'),
        ('ABG would own 51% of each IP vehicle. Paul and Carlos would own 100% of the operating company parent.',
         'Gold IPCo grants the license to the operating group. Royalties travel in the reverse direction.')]
    for n,candidate in enumerate(PdfReader(pdf).pages,7):
        buf=BytesIO()
        c=Canvas(buf,pagesize=(1820,764))
        c.setFont('Helvetica-Bold',16)
        c.drawString(20,732,f'Guess    /    Solomon Partners, August 19, 2025    /    Page {n}')
        c.linkURL('https://www.sec.gov/Archives/edgar/data/912463/000119312525230454/d10665dex99c2.htm',(20,726,480,752))
        c.drawString(920,732,'Editable PowerPoint reconstruction')
        c.drawImage(str(BOOK/book['pages'][n-1]['image']),20,53,880,660)
        c.setFont('Helvetica',15)
        for x,note in zip((20,920),notes[n-7]):
            c.drawString(x,23,note)
        c.save()
        sheet=PdfReader(buf).pages[0]
        sheet.merge_transformed_page(candidate,Transformation().translate(920,53))
        writer.add_page(sheet)
    writer.write(OUT/'Comparison.pdf')


if __name__=='__main__':
    build_comparison()
