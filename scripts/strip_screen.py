"""Offline source inventory for the valuation strip feasibility check."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

CORPUS = Path('corpus')
ATLAS = CORPUS/'research/atlas'
OUT = CORPUS/'research/exchange/strip'
METHODS = [
    r'\bdcf\b|discounted cash|discounted dividend|dividend discount',
    r'public (companies|peers)|trading comp|comparable compan|selected compan|peer (group|multiple)',
    r'precedent|selected transaction|transaction comp|comparable transaction',
    r'analyst|research (price|target)|broker target',
    r'52.week|historical trading|week high|historical share price',
    r'premiums? (paid|analysis)|premia paid',
    r'leveraged buyout|\blbo\b|sponsor returns',
]


def score(text, tags=''):
    clean = ' '.join(text.lower().split())
    label = bool(re.search(r'football[ -]?field|valuation summary|summary of valuation', tags.lower()))
    heading = bool(re.search(r'valuation (summary|overview|ranges)|summary of (financial analy|valuation)|overview of (financial analy|valuation)|football[ -]?field', clean[:300]))
    methods = sum(bool(re.search(m, clean)) for m in METHODS)
    price = bool(re.search(r'implied (?:share price|valuation|value per share|price per share)|offer price|merger consideration|transaction price', clean))
    return 5*label + 4*heading + methods + int(price)


def supplemental(text):
    return bool(re.search(r'(?:financial|valuation) analys[ie]s summary|summary of (?:selected )?(?:financial|valuation)'
                          r'|summary of (?:implied|preliminary)|valuation (?:references|results|conclusion)'
                          r'|football[ -]?field|implied per share value reference|valuation summary'
                          r'|analyses overview|range of (?:estimated|implied)', text, re.I))


def candidates():
    issuers = defaultdict(set)
    for row in map(json.loads, (CORPUS/'edgar/manifest.jsonl').read_text().splitlines()):
        issuers[row['accession']].add((row['cik'], row['company']))
    old = {t[:20] for a in ('a', 'r') for t in (CORPUS/'bench'/f'set-{a}.txt').read_text().splitlines()}
    excluded = {c for a in old for c, _ in issuers[a]}
    texts = json.loads((ATLAS/'text.json').read_text())
    sources = json.loads((ATLAS/'sources.json').read_text())
    inventory = Counter()
    result = []
    for path, text in sorted(texts.items()):
        p = Path(path)
        accession = p.parent.parent.name
        companies = sorted(issuers[accession])
        if not companies or any(c in excluded for c, _ in companies):
            continue
        inventory['eligible_text_rows'] += 1
        info = p.with_suffix('.json')
        data = json.loads(info.read_text()) if info.exists() else {}
        rank = score(text, data.get('slide_type', '')+' '+str(data.get('chart_types', [])))
        if rank < 4 and not supplemental(text):
            continue
        proxy = p.parent.parent/'proxy.json'
        result.append(dict(companies=companies, path=path, accession=accession, rank=rank,
                           source=sources.get(path), proxy=json.loads(proxy.read_text())['form'] if proxy.exists() else None,
                           sha256=sha256(p.read_bytes()).hexdigest()))
    print(inventory)
    return sorted(result, key=lambda row: (row['rank'] < 4, row['companies'], -row['rank'], row['path']))


def contact(rows):
    from PIL import Image, ImageDraw
    for i in range(0, len(rows), 20):
        sheet = Image.new('RGB', (1200, 1200), '#dddddd')
        canvas = ImageDraw.Draw(sheet)
        for j, row in enumerate(rows[i:i+20]):
            x, y = j%4*300, j//4*240
            with Image.open(row['path']) as frame:
                frame.thumbnail((296, 215))
                sheet.paste(frame, (x, y+20))
            canvas.text((x+4,y+2), f"{i+j:03}  {row['companies'][0][1][:19]}  {row['rank']}", fill='black')
        sheet.save(OUT/f'grid-{i//20}.jpg', quality=91)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    rows = candidates()
    print(len(rows), 'pages', len(set(row['sha256'] for row in rows)), 'distinct')
    print(Counter(r['companies'][0][1] for r in rows))
    (OUT/'pool.json').write_text(json.dumps(rows, indent=2))
    contact(rows)
