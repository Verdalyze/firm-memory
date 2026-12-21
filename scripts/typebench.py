"""Cross-issuer heading prediction and separate in-book prefix calibration."""
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
import re
from statistics import median, mean
from typing import NamedTuple

from scripts.research_house_transfer import OUT, role


class Page(NamedTuple):
    cik: str
    bank: str
    book: str
    index: int
    title: str
    ratio: float
    height: float
    original: float
    topic: str


def tokens(text):
    return [x for x in re.findall('[a-z0-9]+', text.lower()) if len(x) > 1]


def band(profile):
    from itertools import groupby
    cutoff = .05 * max(profile)
    runs = [list(g) for on, g in groupby(profile, lambda n: n > cutoff) if on]
    return len(max(runs, key=sum, default=[]))


def ink_height(image, box):
    import numpy as np
    x, y, w, h = box
    gray = np.asarray(image.crop((x, y, x+w, y+h)).convert("L"))
    cutoff = (np.percentile(gray, 10) + np.percentile(gray, 90)) / 2
    return band((gray < cutoff).sum(axis=1)) or h


def adjusted(word, height):
    return height / 1.25 if re.search("[gjpqy]", word) else height


def matched_height(title, lines, image=None, caps=False):
    words = tokens(title)
    if len(set(words)) < 2:
        return None
    groups = defaultdict(list)
    for line in lines:
        c = line.split('\t')
        if len(c) == 12 and c[0] == '5' and float(c[10]) >= 65 and int(c[9]) >= 10:
            for w in re.findall('[A-Za-z0-9]{2,}', c[11]):
                groups[tuple(c[1:5])].append((w, tuple(map(int, c[6:10]))))
    matches = []
    for line in groups.values():
        heights = []
        for word, (observed, box) in zip(words, line):
            if observed.lower() != word:
                break
            h = box[3] if image is None else ink_height(image, box)
            heights.append(adjusted(observed, h) if caps else h)
        if len(set(words[:len(heights)])) >= 2 and len(heights) >= .5 * len(words):
            matches.append((len(heights), median(heights)))
    if matches:
        return max(matches)[1]


@lru_cache(None)
def order(book):
    html = (book / "exhibit.htm").read_bytes().decode("latin1")
    paths = re.findall(r'''(?i)<img\b[^>]*?\bsrc\s*=\s*['"]?([^'" >]+)''', html)
    return {Path(p).name: i for i, p in enumerate(paths, 1) if paths.count(p) == 1}


def pages(ink=True, caps=False):
    from scripts.research_visual_retrieval import records
    from PIL import Image
    eligible = {m['file']: m['vector'][2] for m in json.loads((OUT/'measured.json').read_text())}
    for r in records():
        if r['file'] not in eligible:
            continue
        path = Path(r['file'])
        book = path.parent
        index = order(book).get(path.name)
        if not index:
            continue
        title = json.loads(path.with_suffix('.json').read_text())['title']
        cache = OUT / book.parent.name / book.name / (path.stem+'.tsv')
        with Image.open(path) as image:
            w, h = image.size
            height = matched_height(title, cache.read_text().splitlines(), image if ink else None, caps)
        if height:
            yield Page(r['cik'], r['bank'], str(book), index, ' '.join(tokens(title)),
                       w/h, 100*height/h, eligible[r['file']], role(r['kind']))


def center(rows, power=0):
    groups = defaultdict(list)
    for p in rows:
        groups[p.cik].append(p.height / p.ratio ** power)
    return median(median(v) for v in groups.values())


def estimate(pages, t):
    refs = [p for p in pages if p.cik != t.cik]
    bank = [p for p in refs if p.bank == t.bank]
    shape = [p for p in refs if abs(p.ratio / t.ratio - 1) < .025]
    both = [p for p in shape if p.bank == t.bank]
    base = center(refs)
    result = dict(width=center(refs, 1)*t.ratio, area=center(refs,.5)*t.ratio**.5,
                  bank=center(bank or refs), aspect=center(shape or refs), joint=center(both or shape or refs))
    result['global'] = base
    prior = sorted((p for p in pages if p.cik == t.cik and p.book == t.book and p.bank == t.bank and p.index < t.index),
                   key=lambda p:p.index)
    distinct = [p for p in prior if p.title != t.title]
    if prior:
        result.update(first=prior[0].height, previous=prior[-1].height, prefix=median(p.height for p in prior),
                      three=median(p.height for p in prior[:3]))
    if distinct:
        result['distinct'] = median(p.height for p in distinct)
    result['hybrid'] = result.get('three', result['area'])
    siblings = [p for p in pages if p.cik == t.cik and p.bank == t.bank and p.book != t.book]
    if siblings:
        by_book = defaultdict(list)
        for p in siblings:
            by_book[p.book].append(p.height)
        result['sibling'] = median(median(v) for v in by_book.values())
    return result


def evaluate(rows):
    import numpy as np
    samples = [(p,estimate(rows,p)) for p in rows if p.topic]
    print("pages",len(rows),"targets",len(samples),"changed",sum(abs(p.height-p.original)>.01 for p,_ in samples))
    for group in ['global','first','distinct','sibling']:
        chosen = [(p,d) for p,d in samples if group in d]
        ids = sorted({p.cik for p,d in chosen})
        print(group, len(chosen), len(ids), len(set(p.book for p,d in chosen)))
        draws = np.random.default_rng(57).integers(len(ids),size=(10000,len(ids)))
        base = None
        for k in ['global','width','area','bank','aspect','joint','first','previous','three','prefix','distinct','sibling','hybrid']:
            if not all(k in d for p,d in chosen):
                continue
            errors = np.array([mean(abs(p.height-d[k]) for p,d in chosen if p.cik==i) for i in ids])
            if base is None:
                base = errors
            ci = np.quantile((errors-base)[draws].mean(axis=1), [.025,.975])
            print(k, round(errors.mean(),3), (errors<base-1e-8).sum(), ci.round(3))
    print("Largest prefix errors")
    for e,p,v in sorted([(abs(p.height-d['prefix']),p,d['prefix']) for p,d in samples if 'prefix' in d], reverse=True)[:5]:
        print(p.book,p.index,p.title,round(p.height,2),round(v,2))
    (OUT/'typebench.json').write_text(json.dumps([(p._asdict(),d) for p,d in samples]))


if __name__ == '__main__':
    import sys
    evaluate(list(pages(ink='--raw' not in sys.argv, caps='--caps' in sys.argv)))
