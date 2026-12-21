"""Offline open-reference replay. Run python -m scripts.research_binding from repo root."""
import html
import json
import re
from collections import Counter
from pathlib import Path

from scripts.reference_book import digest
from scripts.research_claims import ROOT, normalize, study

OUT = Path("corpus/research/binding")


def pages(raw):
    """These SEC books delimit pages with CSS. Some put text before the image."""
    boundary = r'<[^>]*page-break-(?:after|before)\s*:\s*always[^>]*>'
    result = []
    for section in re.split(boundary, raw, flags=re.I):
        names = re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', section, re.I)
        if names:
            name, = names
            text = html.unescape(re.sub('<[^>]*>', ' ', section))
            result.append((name, ' '.join(text.split())))
    return result


def reference(task, manifest):
    image = Path('corpus') / task['slide']
    source = image.parent / 'exhibit.htm'
    record = manifest[task['accession'], image.parent.name]
    book = pages(source.read_text())
    assert [name for name, _ in book] == record['images'], image
    index = record['images'].index(image.name)
    packet = dict(url=record['url'], filed=record['date'], bank=task['bank'],
                  sha256=digest(source), page=index + 1, image=str(image), image_hash=digest(image))
    return packet, book[index][1]


def tokens(text):
    return re.findall(r'\d+(?:\.\d+)?|[a-z]+', normalize(text).replace(',', ''))


def parse(text):
    text = normalize(text)
    if text.endswith(', respectively'):
        left, right = text.removesuffix(', respectively').split(' imply ')
        pairs = zip(left.split(' and '), right.split(' and '), strict=True)
    else:
        def split(line):
            if line.startswith('$') or re.match(r'\d+\.\d+x|august ', line):
                value, label = line.split(' for ')
                return label, value
            match = re.search(r'\$|\d+\.\d+x|august ', line)
            return line[:match.start()], line[match.start():]
        pairs = map(split, text.splitlines())
    for label, value in pairs:
        values = re.sub(r'august (\d+), (\d+)', r'8/\1/\2', value).split(' to ')
        yield set(tokens(label)), [tuple(t for t in tokens(v) if t[0].isdigit()) for v in values]


def evaluate(source, text, method='combined'):
    """Compare two candidate assignments without seeing the answer key."""
    words = tokens(source)
    (a, x), (b, y) = parse(text)
    if method != 'distance' and any(len(v) == 2 and float(v[0][0]) > float(v[1][0]) for v in (x, y)):
        return 'flag'
    if method == 'order':
        return 'tie'
    positions = {v: [i for i in range(len(words)) if tuple(words[i:i+len(v)]) == v]
                 for v in x + y}
    if not all(positions.values()):
        return 'absent_value'
    anchors = [[i for i, word in enumerate(words) if word in unique] for unique in (a-b, b-a)]
    if not all(anchors):
        return 'absent_label'

    if method == 'unique' and any(len(indices) > 1 for indices in anchors):
        return 'repeat'

    def distance(label, value):
        return min(abs(i-j) for i in label for j in positions[value])

    left, right = [group[:1] for group in anchors] if method == 'first' else anchors
    margins = [distance(left, v) + distance(right, u) - distance(left, u) - distance(right, v)
               for u, v in zip(x, y, strict=True)]
    if min(margins) < 0:
        return 'flag'
    return 'support' if min(margins) > 0 else 'tie'


def run():
    records = Path('corpus/edgar/manifest.jsonl').read_text().splitlines()
    manifest = {(r['accession'], Path(r['exhibit']).stem): r for r in map(json.loads, records)}
    methods = ('order', 'distance', 'combined', 'unique', 'first')
    books, rows = {}, []
    for case in study():
        tid = case['task']
        if tid not in books:
            task = json.loads((ROOT / 'tasks' / f'{tid}.json').read_text())
            books[tid] = reference(task, manifest)
        source = books[tid][1]
        text = case['text']
        rows.append(dict(task=tid, split=case['split'], variant=case['variant'], valid=case['valid'],
                         **{m: evaluate(source, text, m) for m in methods}))
    OUT.mkdir(parents=True, exist_ok=True)
    report = dict(sources={k:v[0] for k,v in books.items()}, rows=rows)
    (OUT/'results.json').write_text(json.dumps(report, indent=2))
    for method in methods:
        for split in ('r', 'a', 'all'):
            for valid in (True, False):
                print(method, split, valid, Counter(r[method] for r in rows
                      if r['valid'] == valid and split in ('all', r['split'])))


if __name__ == '__main__':
    run()
