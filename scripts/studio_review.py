"""Build a local viewer from verified public exhibit paths and reviewed crops."""
import html
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT/'corpus/research/studio'


def build():
    archive = ROOT/'corpus/edgar'
    pages = {}
    for line in (archive/'manifest.jsonl').read_text().splitlines():
        doc = json.loads(line)
        if not doc['url'].startswith('https://www.sec.gov/Archives/edgar/data/'):
            continue
        directory = archive/doc['accession']/Path(doc['exhibit']).stem
        for number, name in enumerate(doc['images'], 1):
            path = directory/name
            if path.is_relative_to(ROOT):
                pages[str(path.relative_to(ROOT))] = dict(company=html.unescape(doc['company']),
                    date=doc['date'], number=number, exhibit=doc['exhibit'], url=doc['url'])

    def local(key, base):
        path = (ROOT/key).resolve(strict=True)
        if not path.is_relative_to(base) or path.suffix.lower() not in {'.jpg','.png'}:
            raise ValueError(key)
        return os.path.relpath(path,STUDIO)

    cases = json.loads((STUDIO/'analysis.json').read_text())
    assets = json.loads((STUDIO/'assets.json').read_text())
    for item in cases+assets:
        key = item.get('source',item['image'])
        item.update(pages[key])
        item['source'] = local(key, archive)
        item['image'] = local(item['image'], STUDIO/'assets' if 'kind' in item else archive)
    template = Path(__file__).with_suffix('.html').read_text()
    payload = json.dumps(dict(cases=cases,assets=assets),ensure_ascii=False).replace('<',r'\u003c')
    out = STUDIO/'Nonvaluation.html'
    out.write_text(template.replace('__DATA__',payload))
    print(out,len(cases),len(assets))


if __name__ == '__main__':
    build()
