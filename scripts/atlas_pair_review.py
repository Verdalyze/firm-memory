"""Generate blind contact sheets from the public atlas. Keep ratings local."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random

from scripts import business_examples, discovery_examples, investor_examples, valuation_examples

ROOT = Path('corpus/research/atlas')
OUT = ROOT/'pair-review'
GROUPS = [valuation_examples, business_examples, discovery_examples, investor_examples]


def sample(challenger=False, holdout=False):
    rng = random.Random(20261222)
    index = json.loads((ROOT/'neighbors.json').read_text())
    rows = []
    for group in GROUPS:
        for note in rng.sample(group.EXAMPLES, 8):
            src = note['image']
            order = rng.sample(['layout', 'related'], 2)
            rows.append(dict(group=group.__name__.split('.')[-1], source=src,
                             order=order, candidates=[index[src][k][0] for k in order]))
    rng.shuffle(rows)
    if holdout:
        previous = {row['source'] for row in rows}
        rng = random.Random(20261224)
        rows = []
        for group in GROUPS:
            pool = [note['image'] for note in group.EXAMPLES if note['image'] not in previous]
            for src in rng.sample(pool, min(8, len(pool))):
                order = rng.sample(['challenger', 'related'], 2)
                rows.append(dict(group=group.__name__.split('.')[-1], source=src,
                                 order=order, candidates=[index[src][k][0] for k in order]))
        rng.shuffle(rows)
    elif challenger:
        # Preserve the original query set while masking the previous position of related.
        rng = random.Random(20261223)
        for row in rows:
            row['order'] = rng.sample(['challenger', 'related'], 2)
            row['candidates'] = [index[row['source']][k][0] for k in row['order']]
        rng.shuffle(rows)
    return rows


def render(rows, out):
    from PIL import Image, ImageDraw
    out.mkdir(parents=True, exist_ok=False)
    for offset in range(0, len(rows), 4):
        sheet = Image.new('RGB', (1440, 4*358), '#dedede')
        draw = ImageDraw.Draw(sheet)
        for i, row in enumerate(rows[offset:offset+4]):
            for j, path in enumerate([row['source'], *row['candidates']]):
                with Image.open(path) as img:
                    img.thumbnail((476, 334))
                    left, top = 480*j, 358*i
                    draw.text((left+5, top+2), f"{offset+i+1} {['Source','A','B'][j]}", fill='black')
                    sheet.paste(img, (left+240-img.width//2, top+18))
        sheet.save(out/f'{offset//4+1}.jpg', quality=94)
    (out/'key.json').write_text(json.dumps(rows, indent=2))
    print('Sample digest', hashlib.sha256((out/'key.json').read_bytes()).hexdigest())


def summarize(ratings, out):
    rows = json.loads((out/'key.json').read_text())
    votes = ratings.read_text().split()
    if len(votes) != len(rows) or any(len(v)!=2 or set(v)-set('ABTX') for v in votes):
        raise ValueError('Expected one two-letter vote per row with codes A, B, T or X')
    for axis in (0, 1):
        counts = Counter()
        for row, vote in zip(rows, votes):
            v = vote[axis]
            result = row['order']['AB'.index(v)] if v in 'AB' else v
            counts[row['group'], result] += 1
        print(('Composition', 'Analysis')[axis], counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ratings', type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--challenger', action='store_true')
    modes.add_argument('--holdout', action='store_true', help='Compare challenger on fresh queries')
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    if args.ratings:
        summarize(args.ratings, args.out)
    else:
        render(sample(args.challenger, args.holdout), args.out)
