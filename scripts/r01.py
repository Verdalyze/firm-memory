"""R01. Only report positions and scores. No client content or model calls."""
import json
from importlib.metadata import version
import platform

import numpy as np
import pypdfium2 as pdfium
from PIL import Image

from scripts.r01_inputs import inputs, ROOT
from scripts.studio_recovery import describe, numbers, ranking, compare


def decide(layout, digits, candidates):
    joint=(layout+digits)/2
    best=candidates[np.argmax(joint[candidates])]
    agreed=all(np.count_nonzero(v[candidates]>=v[best])==1 for v in (layout,digits))
    return int(best), int(best) if agreed else None


def run():
    rows,queries,digest=inputs()
    plan=(ROOT/'docs/research/protocols/R01.md').read_text()
    if f'Input manifest SHA-256 `{digest}`' not in plan:
        raise ValueError('Inputs changed')
    print(platform.python_version(),{k:version(k) for k in ('numpy','Pillow','pypdfium2')},digest)
    pool=[]
    tokens=[]
    for image,page in rows:
        with Image.open(image) as im:
            pool.append(describe(im.convert('RGB')))
        tokens.append(numbers(page['text']))
    for name,path,idx in queries:
        with pdfium.PdfDocument(path) as pdf:
            if len(pdf)!=1:
                raise ValueError('Check export')
            page=pdf[0]
            w,h=page.get_size()
            image=page.render(scale=1200/w).to_pil().convert('RGB')
            nums=numbers(page.get_textpage().get_text_bounded(0,.15*h,w,.85*h))
        layout=compare(describe(image),pool)['layout']
        digits=np.array([len(t & nums)/max(1,len(t | nums)) for t in tokens])
        for absent in (False,True):
            available=np.array([i for i in range(len(pool)) if not absent or i!=idx])
            first,selected=decide(layout,digits,available)
            print(json.dumps(dict(query=name,target=idx+1,absent=absent,forced=first+1,
                screened=None if selected is None else selected+1,
                ranks=[ranking(v[available],np.flatnonzero(available==first)[0])
                       for v in (layout,digits,(layout+digits)/2)],
                target_ranks=None if absent else [ranking(v,idx) for v in (layout,digits,(layout+digits)/2)])))


if __name__=='__main__':
    run()
