"""Build side-by-side pages from approved R03 revisions. No reviewer or network calls."""
import json
from zipfile import ZipFile, ZIP_DEFLATED
from pypdf import PdfReader, PdfWriter

from scripts.studio_evidence import STUDIO, ROOT, BOOKS, CASES, check_image, expected
from scripts.studio_modern_review import sheet

OUT=STUDIO/'r03/revised'
EDITS=[
    ('Oak','Page 3 identifies the $6.05 bidder. The bars use all 40 contacts. The advancement rates use the population at each step.'),
    ('Contribution','The reserve assumption applies to Grizzly reserves. The debt-adjusted ownership calculation uses a separate denominator.'),
    ('Synergies','Case C includes both consolidated tax pools and annual savings. The source gives no bridge from total tax savings to incremental tax synergy.'),
    ('History','The 2025 preliminary figures belong to the historical series. Greenfields account for 103 of 112 net site additions since 2022.'),
    ('Plan','The August plan and the later preliminary results use different bases. The additional growth calculation uses the later revenue figure.'),
]


def bundle():
    paired,edits,book=PdfWriter(),PdfWriter(),PdfWriter()
    with ZipFile(OUT/'PowerPoints.zip','w',ZIP_DEFLATED) as archive:
        for (title,folder,n,stem,_),(key,caption) in zip(CASES,EDITS,strict=True):
            row=json.loads((STUDIO/folder/'packet.json').read_text())['pages'][n-1]
            image=ROOT/'corpus/edgar'/BOOKS[folder]/row['image']
            after=OUT/(key+'.pdf')
            before=STUDIO/(stem+'.pdf')
            if len(PdfReader(after).pages)!=1:
                raise ValueError(title)
            with ZipFile(before.with_suffix('.pptx')) as src,ZipFile(after.with_suffix('.pptx')) as dst:
                for name in src.namelist():
                    if name.startswith('ppt/embeddings/') and src.read(name)!=dst.read(name):
                        raise ValueError('Recheck financial inputs')
            for writer,path,label in [(paired,image,f'Filed exhibit   /   Image {n}'),(edits,before,'Earlier draft')]:
                writer.add_page(sheet(title,label,'Revised exhibit',path,after,caption))
                writer.add_outline_item(title,len(writer.pages)-1)
            book.append(after,outline_item=title)
            archive.write(after.with_suffix('.pptx'),title+'.pptx')
    for writer,name in [(paired,'Against originals'),(edits,'Before and after'),(book,'Exhibits')]:
        writer.write(OUT/(name+'.pdf'))
    for (_,folder,n,_,_),page,rendered in zip(CASES,PdfReader(OUT/'Against originals.pdf').pages,
                                            PdfReader(OUT/'Exhibits.pdf').pages,strict=True):
        check_image(page,expected(folder,n))
        if not ''.join(page.extract_text().split()).endswith(''.join(rendered.extract_text().split())):
            raise ValueError('Incorrect candidate in review')


if __name__=='__main__':
    bundle()
