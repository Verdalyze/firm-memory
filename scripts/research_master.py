"""Leave-one-page-out recovery of recurring page furniture in filed exhibits."""
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from research_visual_retrieval import records

OUT=Path('corpus/research/master')
METHODS=['paper','one','median3','median6','representative']


def features(path):
    with Image.open(path) as im:
        tiny=np.asarray(im.convert("L").resize((9,8)))
        im=im.convert("RGB").resize((512,384))
        return (tiny[:,1:]>tiny[:,:-1]).ravel(),np.asarray(im)[np.r_[0:58,346:384]]


def dilate(ink):
    return np.asarray(Image.fromarray(ink.astype('uint8')).filter(ImageFilter.MaxFilter(3)),bool)


def measure(target, candidates):
    gt=target.mean(axis=2)<200
    results=[]
    mask=dilate(gt)
    for candidate in candidates:
        pred=candidate.mean(axis=2)<200
        err=np.mean(np.abs(target.astype(float)-candidate))
        p=(pred&mask).sum()/max(pred.sum(),1)
        r=(gt&dilate(pred)).sum()/max(gt.sum(),1)
        results.append([float(err),float(2*p*r/max(p+r,1e-8)) if gt.any() else None])
    return results


def predict(refs):
    med=np.median(refs,axis=0).astype('uint8')
    nearest=np.argmin(np.abs(refs.astype(float)-med).mean(axis=(1,2,3)))
    return [np.full_like(med,255),refs[0],np.median(refs[:3],axis=0).astype('uint8'),med,refs[nearest]]


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    groups=defaultdict(list)
    for row in records():
        groups[(str(Path(row['file']).parent),row['bank'])].append(row)
    results=[]
    for (folder,bank),rows in groups.items():
        if len(rows)<7:
            continue
        rows.sort(key=lambda r:hashlib.sha256(r['file'].encode()).digest())
        hashes,parts=map(np.array,zip(*(features(row['file']) for row in rows)))
        for i,row in enumerate(rows):
            ids=np.flatnonzero(np.count_nonzero(hashes!=hashes[i],axis=1)>2)[:6]
            if len(ids)<6:
                continue
            candidates=predict(parts[ids])
            metrics=[measure(parts[i][s],[c[s] for c in candidates]) for s in (slice(0,58),slice(58,None))]
            results.append(dict(folder=folder,bank=bank,cik=row['cik'],query=row['file'],refs=[rows[j]['file'] for j in ids],metrics=metrics))
    (OUT/'metrics.json').write_text(json.dumps(results))
    print(len(results),len(set(r['folder'] for r in results)),len(set(r['bank'] for r in results)))
    summarize(results)


def summarize(results):
    issuers=defaultdict(lambda:defaultdict(list))
    for row in results:
        issuers[row['cik']][row['folder']].append(row['metrics'])
    means=np.array([np.nanmean([np.nanmean(np.array(rows,float),axis=0) for rows in decks.values()],axis=0)
                    for decks in issuers.values()])
    print(len(issuers), METHODS, means.mean(axis=0).round(4))
    delta=means[:,:,3,:]-means[:,:,1,:]
    sample=np.random.default_rng(0).choice(delta,size=(5000,len(delta))).mean(axis=1)
    print('median6 minus one',delta.mean(axis=0),np.percentile(sample,[2.5,97.5],axis=0))


if __name__=='__main__':
    main()
