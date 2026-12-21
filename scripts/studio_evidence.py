"""Check the actual filed JPEG embedded by the reviewed two-up PDF workflow."""
from hashlib import sha256
import json
from zipfile import ZipFile, ZIP_DEFLATED

from pypdf import PdfReader, PdfWriter

from scripts.studio_modern_review import STUDIO, ROOT
from scripts.reference_book import digest

OUT=STUDIO/'evidence'
BOOKS={
    'operating':'0001193125-26-142359/d847314dex99c4',
    'alternatives':'0001193125-26-495326/d123773dex99cxvii',
    'synergy':'0001213900-26-123393/ea031294901ex99-cv',
}
CASES=[
    ('Bumble process','alternatives',2,'alternatives/Study','alternatives/Comparison'),
    ('Greenfire contribution','synergy',47,'synergy/Second','synergy/Second comparison'),
    ('Greenfire synergies','synergy',48,'synergy/Study','synergy/Comparison'),
    ('Mister Car Wash history','operating',5,'operating/final/History','operating/Comparison'),
    ('Mister Car Wash forecast','operating',6,'crosscheck/Plan','crosscheck/Comparison'),
]


def expected(folder,n):
    directory=ROOT/'corpus/edgar'/BOOKS[folder]
    packet=json.loads((STUDIO/folder/'packet.json').read_text())
    row=packet['pages'][n-1]
    if (row['number']!=n or row['sha256']!=digest(directory/row['image'])
            or digest(directory/'exhibit.htm')!=packet['sha256']):
        raise ValueError('Reference changed')
    return dict(book=packet['sha256'],page=n,image=row['sha256'])


def check_image(page,reference):
    # The ReportLab wrapper draws the reference as the first image. Read its
    # JPEG stream directly because exporting a PIL image may recompress it.
    ops=page.get_contents().operations
    key=next(args[0] for args,op in ops if op==b'Do')
    first=page['/Resources']['/XObject'][key]
    if first['/Subtype']!='/Image' or sha256(first.get_data()).hexdigest()!=reference['image']:
        raise ValueError('Embedded source differs from mapped image')


def build():
    OUT.mkdir(exist_ok=True)
    book,pairs=PdfWriter(),PdfWriter()
    manifest=[]
    with ZipFile(OUT/'PowerPoints.zip','w',ZIP_DEFLATED) as archive:
        for title,folder,n,stem,review in CASES:
            pdf=STUDIO/(stem+'.pdf')
            pptx=pdf.with_suffix('.pptx')
            item=expected(folder,n)
            page,=PdfReader(STUDIO/(review+'.pdf')).pages
            check_image(page,item)
            candidate,=PdfReader(pdf).pages
            if not candidate.extract_text().strip():
                raise ValueError('Missing editable text')
            item['text']=sha256(''.join(candidate.extract_text().split()).encode()).hexdigest()
            book.append(pdf,outline_item=title)
            pairs.add_page(page)
            pairs.add_outline_item(title,len(manifest))
            archive.write(pptx,title+'.pptx')
            manifest.append(dict(**item,title=title,pdf=digest(pdf),pptx=digest(pptx)))
    book.write(OUT/'Exhibits.pdf')
    pairs.write(OUT/'Against originals.pdf')
    pages=PdfReader(OUT/'Against originals.pdf').pages
    rendered=PdfReader(OUT/'Exhibits.pdf').pages
    for i,(page,ref) in enumerate(zip(pages,manifest,strict=True)):
        text=''.join(rendered[i].extract_text().split())
        if sha256(text.encode()).hexdigest()!=ref['text'] or not ''.join(page.extract_text().split()).endswith(text):
            raise ValueError('Candidate text differs from the selected export')
        check_image(page,ref)
        for j,wrong in enumerate(manifest):
            if i!=j:
                try:
                    check_image(page,wrong)
                except ValueError:
                    continue
                raise ValueError('Accepted wrong source')
    with ZipFile(OUT/'PowerPoints.zip') as archive:
        for item in manifest:
            if sha256(archive.read(item['title']+'.pptx')).hexdigest()!=item['pptx']:
                raise ValueError('PowerPoint differs from manifest')
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
    print(len(pages),'matched originals and',len(pages)*(len(pages)-1),'rejected swaps')


if __name__=='__main__':
    build()
