"""Recover sheet order by exact thumbnail matching and test held-out structure retrieval."""
import json,re
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image
from research_visual_retrieval import features, scores

OUT=Path('corpus/research/structure')
source=json.loads(Path('corpus/research/visual-retrieval/full.json').read_text())
rows=[source['rows'][r['i']] for r in source['results'] if 'typed1' in r and source['rows'][r['i']]['kind'] not in {'cover','section divider','disclaimer','agenda'}]


def tokens(seq):
    docs=[Counter(re.findall('[a-z]{3,}',str(s).lower())) for s in seq]
    vocab=sorted(set().union(*docs))
    tf=np.array([[d[t] for t in vocab] for d in docs],float)
    return tf*np.log((1+len(rows))/(1+(tf>0).sum(axis=0)))


def cosine(x):
    y=x/np.maximum(1e-9,np.linalg.norm(x,axis=1,keepdims=True))
    return y@y.T


def data():
    thumbs,images,profiles,hashes,meta=[],[],[],[],[]
    for row in rows:
        p=Path(row['file'])
        meta.append(json.loads(p.with_suffix('.json').read_text()))
        im=Image.open(p).convert('RGB')
        images.append(features(im))
        tiny=np.array(im.convert('L').resize((9,8)))
        hashes.append((tiny[:,1:]>tiny[:,:-1]).ravel())
        crop=255.-np.array(im.convert('L').resize((128,128)))[19:109,6:122]
        profiles.append(np.r_[crop.mean(0),crop.mean(1)])
        im=Image.open(p)
        im.thumbnail((146,118))
        thumbs.append(im)
    lookup={im.tobytes():i for i,im in enumerate(thumbs)}
    labels=json.loads((OUT/'reviewer2.json').read_text())
    targets={}
    sheets=[Image.open(OUT/f'{i}.png').convert('RGB') for i in range(0,410,90)]
    for i,label in enumerate(labels):
        x,y=i%10*150,i%90//10*122
        sheet=sheets[i//90]
        for width,height in set(im.size for im in thumbs):
            ref=sheet.crop((x,y,x+width,y+height)).tobytes()
            if ref in lookup:
                targets[lookup[ref]]=label
                break
    print('exact matches',len(targets),len(lookup),Counter(im.size for im in thumbs).most_common(4))
    assert len(targets)==410
    image=np.mean(list(scores(images)),axis=0)
    profile=cosine(np.array(profiles))
    chart,layout=[cosine(tokens([m[k] for m in meta])) for k in ('chart_types','layout')]
    matrices=[image,profile,chart,layout,(image+profile+chart+layout)/4]
    return np.array([targets[i] for i in range(len(rows))]),np.array(hashes),matrices


def main():
    labels,hashes,matrices=data()
    result=[]
    for i,r in enumerate(rows):
        valid=[j for j,t in enumerate(rows) if r['bank']==t['bank'] and r['kind']==t['kind'] and r['cik']!=t['cik'] and r['company']!=t['company'] and np.count_nonzero(hashes[i]!=hashes[j])>2]
        if not valid:continue
        correct=(labels[valid]==labels[i])
        result.append((r['company'],[correct.mean(),*[float(correct[np.argmax(m[i,valid])]) for m in matrices],float(correct.any())]))
    for selected in [result,[(k,x) for k,x in result if 0<x[0]<1]]:
        arr=np.array([np.mean([x for k,x in selected if k==name],axis=0) for name in sorted(set(k for k,_ in selected))])
        delta=arr[:,5]-arr[:,1]
        print(len(selected),len(arr),arr.mean(axis=0).round(4),np.percentile(np.random.default_rng(0).choice(delta,(5000,len(delta))).mean(axis=1),[2.5,97.5]))
    (OUT/'review2-results.json').write_text(json.dumps(result))


if __name__=='__main__':
    main()
