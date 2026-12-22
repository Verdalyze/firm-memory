"""Assemble the four local reference studies after their separate render checks."""
from zipfile import ZIP_DEFLATED, ZipFile
from pypdf import PdfWriter
from scripts.studio_modern_review import ROOT, sheet

OUT = ROOT/'corpus/research/axis-v2'
CASES = [
    ('Select Medical', OUT/'select', 'Goldman Sachs, printed page 4',
     'The comments explain all six ranges. The second row follows the printed endpoints, also shown on page 6.'),
    ('Golden Entertainment', OUT/'golden', 'Macquarie, printed page 7',
     'The table keeps assumptions beside the implied values. A single range chart obscured those relationships.'),
    ('Surgery Partners', OUT/'surgery', 'Centerview, printed page 5',
     'The vertical offer marker breaks at its labels. Each interval retains its own fill and endpoint labels.'),
    ('IHS Towers', OUT.parent/'exchange/business', 'Operating projections, printed page 3',
     'Each chart has its own scale. Rate tables are editable separately and require an update if the underlying forecasts change.'),
]


def build():
    with ZipFile(OUT/'Editable.zip','w',compression=ZIP_DEFLATED) as archive:
        for name,folder,_,_ in CASES:
            archive.write(folder/'Revised.pptx',name+'.pptx')
    for stem,left in [('Against originals','Source'),('Before and after','Earlier'),('Exhibits',None)]:
        book=PdfWriter()
        for name,folder,ref,caption in CASES:
            revised=folder/'Revised.pdf'
            if left:
                label=ref if left=='Source' else 'Earlier reconstruction'
                book.add_page(sheet(name,label,'Revised reconstruction',folder/(left+'.pdf'),revised,caption))
            else:
                book.append(revised,pages=[0])
            book.add_outline_item(name,len(book.pages)-1)
        book.write(OUT/(stem+'.pdf'))


if __name__=='__main__':
    build()
