"""Keep native doughnut settings in PowerPoint and check the actual exported aperture."""
import os
import subprocess
from zipfile import ZipFile

import numpy as np
import pypdfium2 as pdfium
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pypdf import PdfReader, PdfWriter
from zipfile import ZIP_DEFLATED
from hashlib import sha256
import json

from scripts.native_trends import paint, px
from scripts.studio_alignment import OUT as BASE
from scripts.studio_modern_review import STUDIO, ROOT, CASES, sheet

OUT=STUDIO/'slim'
CENTERS=(295,800,1305)
CY=519


def radii(path):
    with pdfium.PdfDocument(path) as pdf:
        page=pdf[0]
        rgb=np.array(page.render(scale=3200/page.get_width()).to_pil().convert('RGB'))
    result=[]
    for x in CENTERS:
        line=rgb[2*CY,2*(x+50):2*(x+152)]
        colored=np.flatnonzero(np.max(np.abs(line.astype(int)-[27,124,150]),axis=1)<10)
        if not len(colored) or np.diff(colored).max()>1:
            raise ValueError('Check chart center and palette')
        result.append((50+colored[0]/2,50+(colored[-1]+1)/2))
    return np.asarray(result)


def export(path):
    subprocess.run(['soffice',f'-env:UserInstallation=file:///tmp/fm-rings-{os.getpid()}',
                    '--headless','--convert-to','pdf','--outdir',OUT,path],check=True)
    return path.with_suffix('.pdf')


def build():
    OUT.mkdir(exist_ok=True)
    source=BASE/'IHS.pptx'
    deck=Presentation(source)
    slide=deck.slides[0]
    shapes=list(slide.shapes)
    charts=[obj for obj in shapes if obj.has_chart]
    for obj,x in zip(charts,CENTERS,strict=True):
        obj.chart._chartSpace.xpath('//c:holeSize')[0].set('val','76')
        obj.left,obj.top=px(x-136),px(CY-136)
        obj.width=obj.height=px(272)
    # Move each outside label group inward without shrinking type or artwork.
    for low,high,dx,dy in [(23,25,13,-6),(25,27,8,7),(27,51,0,14),(51,53,4,13),(53,54,12,-5),
                           (54,55,12,5),(55,57,-12,-6),(57,66,0,-14)]:
        for obj in shapes[low:high]:
            obj.left+=px(dx)
            obj.top+=px(dy)
    dest=OUT/'IHS.pptx'
    deck.save(dest)
    with ZipFile(source) as before,ZipFile(dest) as after:
        for path in before.namelist():
            if path.startswith('ppt/embeddings/'):
                assert before.read(path)==after.read(path)
    pdf=export(dest)
    old=radii(BASE/'IHS.pdf')
    direct=radii(pdf)
    print('Original and native export',old,direct)
    if np.all(direct[:,0]/direct[:,1]<.70):
        # LibreOffice can ignore holeSize. Use the measured outer radius in a PDF-only copy.
        for obj,x,(_,outer) in zip(charts,CENTERS,direct,strict=True):
            r=outer*.76
            disc=slide.shapes.add_shape(MSO_SHAPE.OVAL,*map(px,[x-r,CY-r,2*r,2*r]))
            disc.line.fill.background()
            paint(disc.fill,'FFFFFF')
            disc._element.xpath('p:style/a:effectRef')[0].set('idx','0')
            obj._element.addnext(disc._element)
        temp=OUT/'Export.pptx'
        deck.save(temp)
        pdf=export(temp)
    final=radii(pdf)
    print('Final',final)
    if not np.all((abs(final[:,0]/final[:,1]-.76)<.02)&(abs(final[:,1]/old[:,1]-.90)<.02)):
        raise ValueError('Recheck rendered ring thickness and footprint')
    (OUT/'Slim.pdf').write_bytes(pdf.read_bytes())
    comparison=PdfWriter()
    comparison.add_page(sheet('IHS Towers','Previous exhibit','Slimmer rings',BASE/'IHS.pdf',pdf,
        'The center figures and all 18 underlying percentages are unchanged. The ring diameter is about 11% smaller.'))
    comparison.write(OUT/'Ring comparison.pdf')
    name,sub,n,src,*_=CASES[1]
    ref=json.loads((STUDIO/sub/'packet.json').read_text())['pages'][n-1]
    original=ROOT/'corpus/edgar'/src/ref['image']
    if sha256(original.read_bytes()).hexdigest()!=ref['sha256']:
        raise ValueError('Check source image')
    pair=sheet(name,'Filed exhibit   /   Image 3','Revised exhibit',original,pdf,
               'The customer and regional shares constrain the possible overlap. The filing does not disclose the actual split.')
    for filename,page in [('Studies.pdf',PdfReader(pdf).pages[0]),('Against originals.pdf',pair)]:
        writer=PdfWriter()
        for i,current in enumerate(PdfReader(BASE/filename).pages):
            writer.add_page(page if i==6 else current)
        writer.write(OUT/filename)
    with ZipFile(BASE/'PowerPoints.zip') as src,ZipFile(OUT/'PowerPoints.zip','w',ZIP_DEFLATED) as archive:
        for entry in src.namelist():
            archive.writestr(entry,dest.read_bytes() if entry==name+'.pptx' else src.read(entry))


if __name__=='__main__':
    build()
