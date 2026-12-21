"""Build private comparison books from the verified public-page packets and local PDF exports."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader

ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT/'corpus/research/studio'
CASES = [
    ('Forian','pipeline',9,'0001140361-26-018703/ny20069883x4_exc2','pipeline/Coverage',
     'Revenue coverage and the remaining gap share one scale. The weighted rows differ from the printed total by $0.1m.'),
    ('IHS Towers','ihs',3,'0001104659-26-063825/tm2611054d2_ex99-c3','ihs/IHS-Alt',
     'Two feasible allocations show the range of possible overlap. The filing provides no customer-by-country split here.'),
    ('Penske Automotive','cross',10,'0001140361-26-045394/ny20083135x2_exc4','native/Modern',
     'The five-peer median excludes Penske. Annual growth uses 2023 and 2025. Margin bars start at zero.'),
    ('AvidXchange','process',9,'0001140361-25-022856/ny20049415x2_exc23','process/Modern',
     'Three lead bidders narrowed to one proposal. The consortium includes two parties. The footnote identifies Corpay.'),
    ('Personalis','',21,'0001193125-26-377066/d81410dex99c6','modern/Personalis',
     'The comparison restores the financing components, the Toucan reference row and ten business development marks.'),
]


def sheet(title,first,second,left,right,caption,right_page=0):
    buf=BytesIO()
    h=850
    c=Canvas(buf,pagesize=(2060,h))
    c.setFillColorRGB(.08,.15,.2)
    c.setFont('Helvetica-Bold',23)
    c.drawString(25,h-39,title)
    c.setFont('Helvetica',16)
    for x,t in [(25,first),(1040,second)]:
        c.drawString(x,h-69,t)
        c.setStrokeColorRGB(.68,.73,.75)
        c.line(x,h-82,x+990,h-82)
    c.drawString(25,24,caption)
    slots=[]
    for x,src in [(25,left),(1040,right)]:
        if src.suffix=='.pdf':
            page=PdfReader(src).pages[right_page if x==1040 else 0]
            w,ht=float(page.mediabox.width),float(page.mediabox.height)
            scale=min(990/w,701/ht)
            slots.append((page,Transformation().scale(scale).translate(x+(990-w*scale)/2,58+(701-ht*scale)/2)))
        else:
            c.drawImage(ImageReader(str(src)),x,58,990,701,preserveAspectRatio=True,anchor='c')
    c.showPage()
    c.save()
    page=PdfReader(buf).pages[0]
    for art,transform in slots:
        page.merge_transformed_page(art,transform)
    return page


def build():
    paired,book,variants=PdfWriter(),PdfWriter(),PdfWriter()
    for name,sub,number,folder,filename,caption in CASES:
        ref=json.loads((STUDIO/sub/'packet.json').read_text())['pages'][number-1]
        image=ROOT/'corpus/edgar'/folder/ref['image']
        if ref['number']!=number or sha256(image.read_bytes()).hexdigest()!=ref['sha256']:
            raise ValueError(name)
        result=STUDIO/(filename+'.pdf')
        paired.add_page(sheet(name,'Filed exhibit   /   Image '+str(number),'Editorial study',image,result,caption))
        book.append(result,outline_item=name)
    for name,a,b,caption in [
        ('Penske Automotive','native/Penske','native/Modern','Compare a native chart reconstruction with a wider page that isolates the peer comparison.'),
        ('AvidXchange','process/Process','process/Modern','Check whether stripping the funnel preserves enough detail to understand the final bid.'),
        ('Personalis','modern/Personalis','modern/Personalis-Alt','Identical evidence and asset placement. Compare dense numerical columns and the readability of annotations.'),
        ('IHS Towers','ihs/IHS','ihs/IHS-Alt','The two pages use the same endpoint scenarios. Compare title hierarchy, emphasis and label clarity.')]:
        variants.add_page(sheet(name,'Version A','Version B',STUDIO/(a+'.pdf'),STUDIO/(b+'.pdf'),caption))
    for writer,file,count in [(paired,'Against the originals',5),(book,'Five operating exhibits',5),(variants,'Design alternatives',4)]:
        dest=STUDIO/'modern'/(file+'.pdf')
        writer.write(dest)
        assert len(PdfReader(dest).pages)==count
        print(dest)


if __name__=='__main__':
    build()
