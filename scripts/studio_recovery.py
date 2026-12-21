"""Can a revised slide be linked to its filing page without reading the heading?"""
from hashlib import sha256
import json
import re

import numpy as np
import pypdfium2 as pdfium
from PIL import Image

from scripts.studio_depth_review import CASES, ROOT, STUDIO, TRIALS, additional_books
from scripts.research_visual_retrieval import features


def books():
    for i, _, _ in TRIALS:
        name, sub, start, src, *_ = CASES[i]
        yield name, sub, src, 'packet', start, 1
    for name, sub, src, _, packet, start, notes in additional_books(True):
        yield name, sub, src, packet, start, len(notes)


def describe(image):
    w, h = image.size
    body = image.crop((round(.05*w), round(.15*h), round(.95*w), round(.85*h)))
    color, ink, edges = features(body)
    gray = np.array(body.convert('L').resize((256, 192)), dtype=float)
    profiles = np.concatenate([abs(x).mean(axis=1-i) for i,x in enumerate(np.gradient(gray))])
    return dict(color=color, ink=ink, edge=edges, profile=profiles)


def numbers(text):
    return set(re.findall(r'\d+(?:\.\d+)?%?', text.replace(',', '')))


def compare(query, pool):
    result = {}
    for key, vector in query.items():
        candidates = np.stack([p[key] for p in pool])
        denom = np.linalg.norm(vector)*np.linalg.norm(candidates, axis=1)
        result[key] = (candidates @ vector)/np.maximum(denom, 1e-9)
    result['layout'] = (result['ink']+result['edge'])/2
    result['visual'] = (2*result['layout']+result['color'])/3
    return result


def ranking(values, target):
    # Count ties against the method so that empty transcriptions cannot win.
    return int(np.count_nonzero(values >= values[target]))


def study(overrides=None, output=STUDIO/"finish/recovery.json"):
    pool, tokens, targets, queries = [], [], [], []
    with pdfium.PdfDocument(STUDIO/'finish/Revised exhibits.pdf') as deck:
        for name, sub, src, packet, start, count in books():
            directory = ROOT/'corpus/edgar'/src
            data = json.loads((STUDIO/sub/(packet+'.json')).read_text())
            if 'sha256' in data and sha256((directory/'exhibit.htm').read_bytes()).hexdigest()!=data['sha256']:
                raise ValueError(src)
            offset = len(pool)
            for i, record in enumerate(data['pages'], 1):
                path = directory/record['image']
                if record['number']!=i or sha256(path.read_bytes()).hexdigest()!=record['sha256']:
                    raise ValueError(path)
                with Image.open(path) as image:
                    pool.append(describe(image.convert('RGB')))
                tokens.append(numbers(record['text']))
            for number in range(start, start+count):
                targets.append((name, number, offset+number-1, offset, len(pool)))
                page = deck[len(queries)]
                replacement = (overrides or {}).get((name,number))
                if replacement:
                    alternate = pdfium.PdfDocument(replacement)
                    page = alternate[0]
                image = page.render(scale=1200/page.get_width()).to_pil().convert('RGB')
                w,h = page.get_size()
                text = page.get_textpage().get_text_bounded(0,.15*h,w,.85*h)
                queries.append((describe(image),numbers(text)))
        if len(deck)!=len(queries):
            raise ValueError('Review mapping changed')
    print(len(pool),'reference pages')
    results = []
    for (name, number, idx, lo, hi), (query, nums) in zip(targets, queries, strict=True):
        values = compare(query, pool)
        values['digits'] = np.array([len(t & nums)/max(1,len(t | nums)) for t in tokens])
        values['joint'] = (values['layout']+values['digits'])/2
        ranks = {k: [ranking(v[lo:hi], idx-lo),ranking(v, idx)] for k,v in values.items()}
        results.append(dict(name=name, page=number, size=hi-lo, ranks=ranks))
        print(name,number,*(f'{k}={a}/{b}' for k,(a,b) in ranks.items()))
    for key in results[0]['ranks']:
        r = np.array([row['ranks'][key] for row in results])
        print(key, 'first', (r==1).sum(0), 'top5', (r<=5).sum(0), 'median', np.median(r,axis=0))
    output.write_text(json.dumps(results, indent=2))


if __name__=='__main__':
    study()
