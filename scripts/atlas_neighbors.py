"""Compare cross-company retrieval by page geometry, source words and combinations."""
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scripts.visual_atlas import index, classify

OUT = Path('corpus/research/atlas')


def layout(path):
    with Image.open(path) as img:
        img.draft('RGB', (320,180))
        img.thumbnail((360,270))
        img = img.convert('RGB')
        img.save(OUT/'thumbs'/Path(path).parent.name/Path(path).name, quality=81)
        a = np.asarray(img.resize((96,64)), dtype='f')/255
    ink = 1-a.mean(axis=2)
    color = a.max(axis=2)-a.min(axis=2)
    return np.hstack([piece.ravel() for layer in (ink,color) for piece in (
        layer.reshape(8,8,12,8).mean(axis=(1,3)), layer.mean(axis=1),layer.mean(axis=0))])


def normalized(x):
    return x/np.maximum(np.linalg.norm(x, axis=1,keepdims=True),1e-8)


def words(rows):
    counts = [Counter(re.findall('[a-z]{3,}',r.get('body','').lower())) for r in rows]
    df = Counter(w for c in counts for w in c)
    vocab = {w:i for i,(w,_) in enumerate(df.most_common(1800))}
    mat = np.zeros((len(rows), len(vocab)), dtype='f')
    for i, c in enumerate(counts):
        for w, n in c.items():
            if w in vocab:
                mat[i,vocab[w]] = 1+np.log(n)
    return normalized(mat*np.log(len(rows)/np.array([df[w] for w in vocab],dtype='f')))


def top(scores, k):
    j=np.argpartition(-scores,k,axis=1)[:,:k]
    return np.take_along_axis(j, np.argsort(-np.take_along_axis(scores,j,axis=1)),axis=1)


def diversify(js, ids, limit):
    seen = Counter()
    picks = []
    for j in js:
        if seen[ids[j]] < 2:
            picks.append(j)
            seen[ids[j]] += 1
        if len(picks) == limit:
            break
    return picks


def run():
    rows=index(Path('corpus'))
    paths=[r['image'] for r in rows]
    for folder in {Path(p).parent.name for p in paths}:
        (OUT/'thumbs'/folder).mkdir(exist_ok=True, parents=True)
    cache=OUT/'layout.npz'
    if cache.exists() and np.array_equal(np.load(cache)['paths'],paths) and all(
            (OUT/'thumbs'/Path(p).parent.name/Path(p).name).exists() for p in paths):
        x=np.load(cache)['features']
    else:
        with ThreadPoolExecutor(6) as pool:
            x=np.stack(list(pool.map(layout,paths)))
        np.savez(cache,paths=paths,features=x)
    x=normalized(x-x.mean(axis=0))
    t=words(rows)
    ids=np.array([r['cik'] for r in rows])
    labels=[set(classify(r['tags'])) for r in rows]
    eligible=np.array([bool(l) for l in labels])
    qs=np.flatnonzero(eligible)
    holdout=np.isin(ids[qs],np.unique(ids[qs])[::4])
    print("Tuning and check queries", (~holdout).sum(),holdout.sum())
    for weight in (0,.25,.5,.75,.85,1):
        scores=(1-weight)*(x[qs]@x[qs].T)+weight*(t[qs]@t[qs].T)
        scores[ids[qs,None]==ids[qs]]= -10
        result=qs[top(scores,5)]
        hits=np.array([[bool(labels[i]&labels[j]) for j in js] for i,js in zip(qs,result)])
        print(weight, *[(round(m[:,0].mean(),4),round(m.mean(),4),round(m.any(axis=1).mean(),4))
                         for m in (hits[~holdout],hits[holdout],hits)], flush=True)
        if weight == .85:
            capped = [diversify(js, ids, 5) for js in qs[top(scores,40)]]
            print("Capped top five overlap", np.mean([any(labels[i]&labels[j] for j in js)
                                                      for i,js in zip(qs,capped)]))
            for group in [result,capped]:
                print("Mean distinct issuers", np.mean([len(set(ids[js])) for js in group]))
    # Keep the label-assisted challenger out of the label-overlap benchmark.
    forms=sorted({f for row in rows for f in row['forms']})
    feature=normalized(np.array([[f in row['forms'] for f in forms] for row in rows],dtype='f'))
    subject=np.array([r['subject'] or '' for r in rows])
    investor=np.array([r['collection']=='Investor days' for r in rows])
    table=np.array([r['table'] for r in rows])
    neighbors={}
    for i in range(0,len(rows),200):
        block=slice(i,i+200)
        geometry=x[block]@x.T
        combined=.15*geometry+.85*(t[block]@t.T)
        challenger=(.56*combined + .18*geometry + .28*(feature[block]@feature.T)
                    +.16*((subject[block,None]==subject)&(subject!=''))
                    +.13*(investor[block,None]&investor) + .08*(table[block,None]==table))
        for key,scores in [('layout',geometry),('related',combined),('challenger',challenger)]:
            scores[ids[block,None]==ids]=-10
            for p,js in zip(paths[block],top(scores,40)):
                # Limit repeat issuers while preserving the strongest match.
                picks=diversify(js,ids,9)
                neighbors.setdefault(p,{})[key]=[paths[j] for j in picks]
    (OUT/'neighbors.json').write_text(json.dumps(neighbors))


if __name__=='__main__':
    run()
