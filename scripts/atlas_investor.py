"""Build a separate investor-day collection from public corporate PDFs."""
import json
from pathlib import Path
import subprocess

import pypdfium2 as pdfium

SOURCES = {
    'JPMorganChase': ('2025', 'https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/events/2025/jpmc-2025-investor-day/{}.pdf', ['full-presentation']),
    'Bank of America': ('2025', 'https://d1io3yog0oux5.cloudfront.net/_9cde0a79a65378ba93c7a0cde8e1e791/bankofamerica/db/968/10447/file_upload/{}.pdf', ['BofAInvestorDay_FullPresentation_ADA']),
    'Citi': ('2026', 'https://www.citigroup.com/rcs/citigpa/storage/public/investor-day/citi-ID26-{}-presentation.pdf',
             ['ceo', 'services', 'markets', 'banking', 'wealth', 'us-consumer-cards', 'financial-overview']),
    'Goldman Sachs': ('2023', 'https://www.goldmansachs.com/investor-relations/investor-day-2023/multimedia/presentations/pdfs/{}.pdf',
                      ['asset-and-wealth-management-js', 'global-banking-and-markets', 'platform-solutions']),
}


def build(folder):
    folder.mkdir(exist_ok=True, parents=True)
    rows = []
    for company, (year, template, sections) in SOURCES.items():
        for section in sections:
            url = template.format(section)
            path = folder / (section + '.pdf')
            if not path.exists():
                data = subprocess.run(['curl', '-fsSL', '--proto', '=https', '--max-time', '100', url],
                                      stdout=subprocess.PIPE, check=True).stdout
                if not data.startswith(b'%PDF'):
                    raise ValueError(url)
                path.write_bytes(data)
            doc = pdfium.PdfDocument(path)
            for i, page in enumerate(doc, 1):
                image = folder / f'{section}-{i}.jpg'
                if not image.exists():
                    page.render(scale=1500/page.get_width()).to_pil().convert('RGB').save(image,quality=91)
                text = page.get_textpage().get_text_bounded()
                rows.append(dict(company=company, date=year, page=i, url=f'{url}#page={i}',
                                 image=image.name, text=text))
                page.close()
            print(company, section, len(doc), flush=True)
            doc.close()
    (folder/'pages.json').write_text(json.dumps(rows))


if __name__ == '__main__':
    build(Path('corpus/research/investor'))
