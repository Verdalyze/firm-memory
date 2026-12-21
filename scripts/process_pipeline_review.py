"""Compare the preliminary filing page and the editable revenue coverage experiment."""
from io import BytesIO
import json
from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.pdfgen.canvas import Canvas

from process_pipeline import OUT,SOURCE,packet,analysis
from reference_book import review


def compare():
    data = packet()
    rendered = OUT/'Coverage.pdf'
    flags = review(json.loads((OUT/'packet.json').read_text()),data,rendered)[9]
    print(flags)
    if flags['check_omissions']:
        raise ValueError('Check coverage values against reviewed page')
    for original,bad in [('$8.5 ','$85 '),('$5.0 ','$4.9 '),(' 4 $0.7',' 0 $0.7')]:
        changed = packet()
        page = changed['pages'][8]
        page['text'] = page['text'].replace(original,bad)
        try:
            analysis(changed)
        except ValueError:
            continue
        raise ValueError('Failed to flag altered ledger')
    buf = BytesIO()
    c = Canvas(buf,pagesize=(1552,662))
    c.setFont('Helvetica-Bold',15)
    c.drawString(24,630,'Forian    /    Houlihan Lokey, December 18, 2025    /    Page 9')
    c.drawString(788,630,'Revenue coverage    /    Editable alternative')
    c.linkURL('https://www.sec.gov/Archives/edgar/data/1829280/000114036126018703/ny20069883x4_exc2.htm',(24,620,530,650))
    c.drawImage(str(SOURCE/data['pages'][8]['image']),24,76,740,540)
    c.setFont('Helvetica',13)
    c.drawString(24,46,'The funnel emphasizes total contract value across periods. The target applies only to estimated 2026 revenue.')
    c.drawString(24,25,'The footnote confirms the target. The two components sum to $8.5m, correcting an OCR reading of $85m.')
    c.drawString(788,46,'Weighted opportunities cover 59% of the target. The $3.5m gap equals 28% of the gross 2026 pipeline.')
    c.drawString(788,25,'Figures use the printed total. The stage amounts add to $4.9m, consistent with rounding to tenths.')
    c.save()
    sheet = PdfReader(buf).pages[0]
    slide = PdfReader(rendered).pages[0]
    sheet.merge_transformed_page(slide,Transformation().scale(740/float(slide.mediabox.width)).translate(788,138))
    writer = PdfWriter()
    writer.add_page(sheet)
    writer.write(OUT/'Comparison.pdf')


if __name__ == '__main__':
    compare()
