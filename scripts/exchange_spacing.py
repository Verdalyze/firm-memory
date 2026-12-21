"""Replay archived HTML geometry offline. Historical files are read only."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from PIL import Image

from scripts.layout_audit import ROOT, audit, inspect, warning


def summary(rows):
    measured = [r for r in rows if r['lines']]
    flagged = [r for r in measured if warning(r)]
    print(len(rows), 'inputs', len(measured), 'measured', len(flagged), 'warnings',
          [sum(i in r['pass'] for r in flagged) for i in range(1, 6)], 'cleared by mode',
          sum(5 in r['pass'] and not set(r['pass']) & {1, 4} for r in flagged), 'need both')


def legacy():
    inventory = Counter()
    seen = set()
    for path in sorted((ROOT/'runs').glob('*/run.json')):
        folder = path.parent
        if not re.fullmatch(r'sonnet-(nopack|xbank-v3b?|xbank-v4)-202612(19|20)\d{6}', folder.name):
            continue
        if folder.name.endswith(('20261220200130', '20261220200956')):
            continue
        meta = json.loads(path.read_text())
        if meta.get('source') or meta.get('perturbation') or meta.get('route', 'html') != 'html':
            continue
        for tid in meta['tasks']:
            source, image = folder/f'{tid}.html', folder/f'{tid}.png'
            if not source.exists() or not image.exists():
                inventory['missing'] += 1
                continue
            with Image.open(image) as im:
                size = im.size
            key = (sha256(source.read_bytes()).hexdigest(), size)
            if key in seen:
                inventory['duplicate'] += 1
                continue
            seen.add(key)
            inventory['included'] += 1
            yield (folder.name, tid), (source.read_text(), *size)
    print(inventory)


def reviews(folder, rows):
    for kind in ('ai', 'flaws'):
        votes = Counter()
        for name in (folder.name, folder.name+'-rejudge'):
            for rec in map(json.loads, (folder.parent/name/'judgements.jsonl').read_text().splitlines()):
                if rec['kind'] != kind or rec['subject'] != 'candidate':
                    continue
                result = rec['result']
                if kind == 'ai':
                    flag = re.search('overlap|occlu|clip|overflow', str(result['tells']), re.I)
                else:
                    flag = any(z['category'] in {'Occluded Content', 'Content Overflow/Cut-off'}
                               for z in result['flaws'])
                votes[rec['task']] += int(bool(flag))
        print(kind, Counter((warning(rows[t]), count) for t, count in votes.items()))


if __name__ == '__main__':
    blocks = []
    for i in (0, 2):
        directory = ROOT/'h25-chatgpt'
        folder = directory/'bench/runs'/(directory/f'{i}-html/run.txt').read_text().strip()
        rows = audit(folder)
        blocks.append(rows)
        summary(rows.values())
        reviews(folder, rows)
    print(Counter((warning(a), warning(blocks[1][k])) for k, a in blocks[0].items()))
    slides = list(legacy())
    measured = []
    for start in range(0, len(slides), 20):
        ids, batch = zip(*slides[start:start+20])
        measured.extend(zip(ids, inspect(batch), strict=True))
    summary([r for _, r in measured])
    out = Path('corpus/research/exchange')
    out.mkdir(exist_ok=True, parents=True)
    (out/'spacing.json').write_text(json.dumps(blocks))
    (out/'legacy.json').write_text(json.dumps(measured))
