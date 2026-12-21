"""Open-reference operating study. The SEC layer omits the final page."""
import json
from scripts.reference_book import PrintExhibit, digest, changes, pdf_text
from scripts.studio_modern_review import ROOT, STUDIO, PdfWriter, sheet

folder = ROOT/'corpus/edgar/0001193125-26-142359/d847314dex99c4'
out = STUDIO/'operating'
url = 'https://www.sec.gov/Archives/edgar/data/1853513/000119312526142359/d847314dex99c4.htm'


def prepare():
    source = folder/'exhibit.htm'
    parser = PrintExhibit(folder)
    parser.feed(source.read_text())
    if (len(parser.pages) != 18 or parser.pages[-1]['image'] != 'g847314g00a32.jpg'
            or parser.parts or parser.pages[4]['image'] != 'g847314g00g19.jpg'):
        raise ValueError('Recheck mapping and missing last page')
    transcript = (out/'p18.txt').read_text().strip()
    if not transcript:
        raise ValueError('Review and transcribe image 18')
    parser.parts.append(transcript)
    parser.close()
    pages = [dict(number=i, **p) for i,p in enumerate(parser.pages,1)]
    pages[-1]['manual'] = True
    packet = dict(source=url,sha256=digest(source),targets=[5,6],pages=pages)
    (out/'packet.json').write_text(json.dumps(packet, indent=2))


def workbooks():
    """Set readable workbook fonts and provenance outside linked chart ranges."""
    from io import BytesIO
    from zipfile import ZipFile, ZIP_DEFLATED
    import openpyxl
    from openpyxl.styles import Font
    with ZipFile(out/'build/raw.pptx') as src, ZipFile(out/'build/candidate.pptx','w',ZIP_DEFLATED) as dst:
        for f in src.namelist():
            data=src.read(f)
            if f.endswith('.xlsx'):
                book=openpyxl.load_workbook(BytesIO(data))
                ws=book.active
                assert ws.max_row in (6,11)
                ws['A1']='Fiscal year'
                for col in range(3,ws.max_column+1,2):
                    ws.cell(1,col,'Fiscal year')
                number=5 if ws.max_row==6 else 4
                ws['A13']=f'Source: Centerview Partners, Project Boson, January 16, 2026, p. {number}.'
                for row in ws.rows:
                    for cell in row:
                        cell.font=Font(name='Arial',size=11)
                        if cell.row==1:
                            ws.column_dimensions[cell.column_letter].width=30
                        if ws['B1'].value=='Same store sales growth' and cell.column==2 and 2<=cell.row<=11:
                            cell.number_format='0.0%;(0.0%)'
                buf=BytesIO()
                book.save(buf)
                data=buf.getvalue()
            dst.writestr(f,data)


def compare(projections=False):
    packet=json.loads((out/'packet.json').read_text())
    page=packet['pages'][5 if projections else 4]
    src=folder/page['image']
    assert page['number']==(6 if projections else 5) and digest(src)==page['sha256']
    assert packet['sha256']==digest(folder/'exhibit.htm')
    result=out/'final'/('Plan.pdf' if projections else 'History.pdf')
    text,=pdf_text(result)
    print(changes(page['text'],text))
    writer=PdfWriter()
    if projections:
        writer.add_page(sheet('Mister Car Wash','Centerview Partners, January 16, 2026, p. 5',
                              'Operating plan study',src,result,
                              'The 2026E site plan implies 544 starting sites, four fewer than the preliminary 2025 figure. The 2026E and 2027E revenue splits reconcile to page 6.'))
        writer.write(out/'Plan comparison.pdf')
        return
    writer.add_page(sheet('Mister Car Wash','Centerview Partners, January 16, 2026, p. 4',
                          'Operating history study',src,result,
                          'The same store sales chart uses a continuous scale. Greenfields contributed 103 of 112 net site additions between 2022 and 2025E.'))
    writer.write(out/'Comparison.pdf')
