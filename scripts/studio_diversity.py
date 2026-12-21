"""Compare matched body layouts separately from the cross-deal visual distance."""
from itertools import combinations
import json
from hashlib import sha256

import numpy as np
import pypdfium2 as pdfium
from PIL import Image

from scripts.research_visual_retrieval import features, scores
from scripts.studio_depth_review import ROOT, STUDIO, TRIALS, CASES


def render(path):
    with pdfium.PdfDocument(path) as doc:
        page=doc[0]
        return page.render(scale=1200/page.get_width()).to_pil().convert("RGB")


def descriptors(im):
    w,h=im.size
    return features(im.crop((round(.05*w),round(.15*h),round(.95*w),round(.85*h))))


def study():
    groups=[[],[],[],[]]
    names=[]
    for idx,revised,_ in TRIALS:
        name,sub,page,source,before,_=CASES[idx]
        record=json.loads((STUDIO/sub/'packet.json').read_text())['pages'][page-1]
        image=ROOT/'corpus/edgar'/source/record['image']
        assert sha256(image.read_bytes()).hexdigest()==record['sha256']
        names.append(name)
        with Image.open(image) as raw:
            groups[0].append(descriptors(raw.convert("RGB")))
        for g,design in enumerate([before,revised,"palette/"+name],1):
            groups[g].append(descriptors(render(STUDIO/(design+'.pdf'))))
    n=len(names)
    pairs=list(combinations(range(n),2))
    for metric,m in zip(['palette','ink','edges'],scores(sum(groups,[])),strict=True):
        matched=np.array([[m[i,j*n+i] for i in range(n)] for j in [1,2,3]])
        distinct=np.array([[1-m[k*n+i,k*n+j] for i,j in pairs] for k in range(4)])
        print(metric,'source match',matched.mean(axis=1).round(3),'cross-deal distance',distinct.mean(axis=1).round(3))
        print('excluding one deal at a time, distance gain',
              [round(float((distinct[2]-distinct[1])[[k not in p for p in pairs]].mean()),3) for k in range(n)])
        for name,(a,b,c) in zip(names,matched.T):
            print(f'  {name:<20} {a:.3f} {b:.3f} {c:.3f}')


if __name__=='__main__':
    study()
