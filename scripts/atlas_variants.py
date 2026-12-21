"""Find same-issuer exhibits with similar structure and different numerical content."""
import json
import re
from collections import defaultdict
from pathlib import Path


def amounts(text, normalize=True):
    if normalize:
        text = re.sub(r'(?<=\d)\s+(?=[%xX])|(?<=\$)\s+(?=\d)', '', text)
    # Ignore standalone integers, which often reflect dates, page numbers or notes.
    return set(re.findall(r'(?<![\d.])(?:\$[\d,]+(?:\.\d+)?|\d+\.\d+[%x]?|\d+[%x])(?![\d.])', text.lower()))


def materially_different(a,b):
    """Screen for reciprocal changes. OCR and alternative cases still require review."""
    return min(len(a),len(b)) >= 6 and min(len(a-b),len(b-a)) >= 3


def study(normalize=True):
    import numpy as np
    from scripts.visual_atlas import index
    from scripts.atlas_neighbors import OUT, words, normalized
    rows=index(Path('corpus'))
    paths=[r['image'] for r in rows]
    cache=np.load(OUT/'layout.npz')
    if not np.array_equal(cache['paths'],paths):
        raise ValueError('Rebuild the layout index first')
    x=cache['features']
    geometry=normalized(x-x.mean(axis=0))
    text=words(rows)
    nums=[amounts(r.get('body',''), normalize) for r in rows]
    issuers=defaultdict(list)
    for i,row in enumerate(rows):
        if row['collection']=='Deal books' and len(nums[i])>=6:
            issuers[row['cik']].append(i)
    results=defaultdict(list)
    for group in issuers.values():
        a=geometry[group]@geometry[group].T
        b=text[group]@text[group].T
        for u,v in zip(*np.where(np.triu((a>.82)|(b>.82),1))):
            i,j=group[u],group[v]
            if rows[i]['url']==rows[j]['url'] or not materially_different(nums[i],nums[j]):
                continue
            for name,accept in [('geometry',a[u,v]>.82),('words',b[u,v]>.82),('both',min(a[u,v],b[u,v])>.82)]:
                if accept:
                    results[name].append((i,j,float(a[u,v]),float(b[u,v])))
    variants=defaultdict(list)
    for name,pairs in results.items():
        known=[(rows[i]['kind'],rows[j]['kind']) for i,j,*_ in pairs if rows[i]['kind'] and rows[j]['kind']]
        print(name,len(pairs),len(known),sum(a==b for a,b in known))
    for i,j,a,b in sorted(results['both'],key=lambda p:-sum(p[2:])):
        for u,v in ((i,j),(j,i)):
            if len(variants[paths[u]])<6:
                variants[paths[u]].append(paths[v])
    print(len(variants),'pages',len({row['cik'] for row in rows if row['image'] in variants}),'issuers')
    if normalize:
        (OUT/'variants.json').write_text(json.dumps(variants))
    name='variant-clean.json' if normalize else 'variant-study.json'
    (OUT/name).write_text(json.dumps(results))


if __name__=='__main__':
    study(False)
    study()
