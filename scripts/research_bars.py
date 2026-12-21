"""Compare three color and geometry heuristics on range charts."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from research_visual_retrieval import records

OUT=Path('corpus/research/bars')


def spans(mask):
    changes=np.diff(np.r_[0,mask,0])
    return zip(np.flatnonzero(changes==1),np.flatnonzero(changes==-1))


def regions(mask):
    # A printed reference line can split a single filled range.
    flat=mask.copy()
    for gap in (1,2,3):
        closed=mask[:,:-gap-1]&mask[:,gap+1:]
        for j in range(1,gap+1):
            flat[:,j:j+closed.shape[1]]|=closed
    good=np.zeros_like(flat)
    for i,row in enumerate(flat):
        if row.sum()<43:
            continue
        for l,r in spans(row):
            if 43<=r-l<=585:
                good[i,l:r]=True
    return [(int(top+96),int(bottom+96)) for top,bottom in spans(good.any(axis=1)) if 6<=bottom-top<=70]


def predict(path):
    with Image.open(path) as im:
        im.draft('RGB',(960,720))
        pixels=np.asarray(im.convert('RGB').resize((960,720)),dtype='int16')[96:635,185:908]
    flat=np.max(abs(np.diff(pixels,axis=1,prepend=pixels[:,0:1])),axis=2)<18
    bright=pixels.mean(axis=2)
    colored=np.ptp(pixels,axis=2)>=48
    vivid=regions(flat&colored)
    all_ink=regions(flat&(bright<220))
    candidates=vivid+all_ink
    def similar(a,b):
        return abs(a-b)<=max(3,b*.25)
    def support(h):
        return sum(similar(b-a,h) for a,b in candidates)
    size=max((b-a for a,b in candidates),key=support,default=0)
    consensus=[]
    for a,b in candidates:
        if similar(b-a,size) and all(abs((a+b)-(c+d))>size for c,d in consensus):
            consensus.append((a,b))
    return [vivid,all_ink,sorted(consensus)]


def report(data,labels):
    for keys in [[k for k in labels if labels[k]!=None],[k for k in labels if labels[k]!=None and '0001140361-25-035726' not in k]]:
        errors=np.array([[abs(len(row)-labels[k]) for row in data[k]] for k in keys])
        print(len(keys),'exact',(errors==0).sum(axis=0),'within one',(errors<=1).sum(axis=0),'MAE',errors.mean(axis=0).round(3))


if __name__=='__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    path=OUT/'predictions.json'
    data={r['file']:predict(r['file']) for r in records() if 'football' in r['kind']}
    path.write_text(json.dumps(data))
    labels=OUT/'labels.json'
    if labels.exists():
        report(data,json.loads(labels.read_text()))
