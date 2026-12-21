"""Separate thickness trial for small rings with labels inside the band."""
import json
from hashlib import sha256

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pypdf import PdfWriter

from scripts.studio_slim import OUT, export, px, paint
from scripts.studio_modern_review import STUDIO, ROOT, sheet


def build():
    folder=STUDIO/'composition'
    original=Presentation(folder/'Prism.pptx')
    slide=original.slides[0]
    charts=[obj for obj in slide.shapes if obj.has_chart]
    if len(charts)!=18:
        raise ValueError('Check matrix dimensions')
    for obj in charts:
        obj.chart._chartSpace.xpath('//c:holeSize')[0].set('val','60')
    for obj in slide.shapes:
        if obj.has_text_frame and obj.text.endswith('%'):
            p=obj.text_frame.paragraphs[0]
            if p.font.size==px(14):
                p.font.size=px(12.8)
    original.save(OUT/'Compact.pptx')
    for obj in charts:
        x,y=obj.left+obj.width//2,obj.top+obj.height//2
        r=px(47)
        disc=slide.shapes.add_shape(MSO_SHAPE.OVAL,x-r,y-r,2*r,2*r)
        disc.line.fill.background()
        paint(disc.fill,'F0F2F4' if abs(x-px(1006))<px(1) else 'FFFFFF')
        disc._element.xpath('p:style/a:effectRef')[0].set('idx','0')
        obj._element.addnext(disc._element)
    temp=OUT/'Compact export.pptx'
    original.save(temp)
    pdf=export(temp)
    doc=PdfWriter()
    record=json.loads((folder/'packet.json').read_text())['pages'][26]
    image=ROOT/'corpus/edgar/0001213900-26-114469/ea030984401ex99-c2'/record['image']
    if sha256(image.read_bytes()).hexdigest()!=record['sha256']:
        raise ValueError('Check source')
    for title,src in [('Filed exhibit   /   Image 27',image),('Previous exhibit',folder/'Prism.pdf')]:
        doc.add_page(sheet('Priority Technology Holdings',title,'Lighter bands',src,pdf,
            'The 18 centers include corporate allocations. Segment shares exclude them. Three percentages differ from the preceding schedule in the filing.'))
    doc.write(OUT/'Compact comparison.pdf')


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    build()
