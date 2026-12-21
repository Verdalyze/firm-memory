"""Bundle the new studies separately from the original 15-page control."""
from hashlib import sha256
import json
from zipfile import ZipFile, ZIP_DEFLATED

from pypdf import PdfWriter, PdfReader

from scripts.studio_alignment import OUT
from scripts.studio_recovery import STUDIO, ROOT, books, study
from scripts.studio_modern_review import sheet

REVISED = {
    ('Forian',9): (OUT/'Scenario.pdf','Even with all proposed and committed revenue, the first two stages must deliver twice their weighted amount.'),
    ('Penske Automotive',10): (STUDIO/'spread/Penske.pdf','Gross profit per new vehicle declined, but the premium over the five-peer median rose by $345 from 2023 to 2025.'),
    ('Personalis',21): (OUT/'Personalis.pdf','The Caris and Abbott wordmarks come from other exhibits in the same filing. The operating and financing comparisons retain their original rows.'),
    ('IHS Towers',3): (OUT/'IHS.pdf','The possible revenue overlap uses the reported customer and geographic shares. The bank does not disclose the joint share on this page.'),
    ('Golden Entertainment',5): (OUT/'Footprint.pdf','The 26-state count removes six overlapping states. The rent split measures concentration separately from geographic reach.'),
}


def bundle():
    book, review = PdfWriter(), PdfWriter()
    def append(name, pdf, pair):
        if len(PdfReader(pdf).pages)!=1:
            raise ValueError(pdf)
        book.append(pdf,outline_item=name)
        review.add_page(pair)
        archive.write(pdf.with_suffix('.pptx'),name+'.pptx')

    with ZipFile(OUT/'PowerPoints.zip','w',ZIP_DEFLATED) as archive:
        for name,folder,stem,comparison in [
            ('Mister Car Wash','operating','final/History','Comparison'),
            ('Janus Henderson December 4','mechanics','Bridge','BridgeComparison'),
            ('Janus Henderson December 15','mechanics','Jewel','Comparison')]:
            directory=STUDIO/folder
            append(name,directory/(stem+'.pdf'),PdfReader(directory/(comparison+'.pdf')).pages[0])
        for (name,n),(pdf,caption) in REVISED.items():
            _,sub,src,packet,_,_=next(b for b in books() if b[0]==name)
            record=json.loads((STUDIO/sub/(packet+'.json')).read_text())['pages'][n-1]
            image=ROOT/'corpus/edgar'/src/record['image']
            if record['number']!=n or sha256(image.read_bytes()).hexdigest()!=record['sha256']:
                raise ValueError(image)
            append(name,pdf,sheet(name,f'Filed exhibit   /   Image {n}','Revised exhibit',image,pdf,caption))
            if name=='Forian':
                control=PdfWriter()
                control.add_page(sheet(name,'Offline CSV generator','Reference-based study',OUT/'Reusable2.pdf',pdf,
                    'The same scenario is calculated from an export on the left and from the reviewed filing on the right.'))
                control.write(OUT/'Generator check.pdf')
                archive.write(OUT/'Reusable2.pptx','Forian CSV.pptx')
    book.write(OUT/'Studies.pdf')
    review.write(OUT/'Against originals.pdf')
    if len(PdfReader(OUT/'Studies.pdf').pages)!=8 or len(PdfReader(OUT/'Against originals.pdf').pages)!=8:
        raise ValueError('Incomplete comparison')


if __name__=='__main__':
    study({key: value[0] for key,value in REVISED.items()},OUT/'recovery.json')
    bundle()
