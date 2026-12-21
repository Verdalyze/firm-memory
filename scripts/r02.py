"""Fixed R02 paired rejection test. Detailed failure locations stay local."""
from hashlib import sha256
import json
from pathlib import Path
import re

import numpy as np

from scripts.r02_inputs import OUT, digest
from scripts.studio_recovery import numbers


def features(text):
    words=re.findall('[a-z]{2,}',text.lower())
    return numbers(text),set(zip(words,words[1:]))


def similarity(a,b):
    return len(a&b)/max(len(a|b),1)


def winner(scores,strict):
    if not scores:
        return None
    order=sorted(scores,key=scores.get,reverse=True)
    high=scores[order[0]]
    next_best=scores[order[1]] if len(order)>1 else 0
    if high<=next_best or (strict and (high<.40 or high-next_best<.10-1e-12)):
        return None
    return order[0]


def collect():
    plan=Path('docs/research/protocols/R02.md').read_text()
    entries=sorted(map(json.loads,(OUT/'accurate.jsonl').read_text().splitlines()))
    if ('Packets '+digest(OUT/'packets.json') not in plan
        or 'Sorted OCR '+sha256(json.dumps(entries).encode()).hexdigest() not in plan):
        raise ValueError('Check frozen inputs')
    ocr=dict(entries)
    packets=json.loads((OUT/'packets.json').read_text())
    rows=[]
    for issuer,group in sorted(packets.items()):
        for book in group['books']:
            if digest(Path(book['file']))!=book['sha256']:
                raise ValueError('Book changed')
        pool={}
        for record in group['pool']:
            if digest(Path(record['path']))!=record['sha256']:
                raise ValueError('Image changed')
            pool[record['path']]=features(record['text'])
        for target in group['chosen']:
            a,b=features(ocr.get(target,''))
            sims={k:(similarity(a,c),similarity(b,d)) for k,(c,d) in pool.items()}
            for absent in (False,True):
                for combined in (False,True):
                    scores={k:((u+v)/2 if combined else u) for k,(u,v) in sims.items() if not absent or k!=target}
                    for strict in (False,True):
                        picked=winner(scores,strict)
                        outcome='decline' if picked is None else 'correct' if picked==target else 'wrong'
                        rows.append(dict(issuer=issuer,target=target,absent=absent,combined=combined,
                                         strict=strict,picked=picked,outcome=outcome))
    return rows


def report(rows):
    issuers=sorted({r['issuer'] for r in rows})
    assert len(issuers)==22 and len(rows)==176*8
    for absent in (False,True):
        effects=[]
        for combined in (False,True):
            for strict in (False,True):
                subset=[r for r in rows if (r['absent'],r['combined'],r['strict'])==(absent,combined,strict)]
                by=np.array([[sum(r['issuer']==i and r['outcome']==o for r in subset)
                              for o in ('correct','wrong','decline')] for i in issuers])
                assert np.all(by.sum(1)==8)
                print('absent',absent,'combined',combined,'strict',strict,'correct wrong decline',by.sum(0))
                effects.append(by[:,int(absent)]/8)
        u,v,w,x=effects
        print('Interaction pp',round(float(100*(x-w-v+u).mean()),3))
        if absent:
            delta=x-v
            sample=np.random.default_rng(20261221).choice(delta,size=(10000,len(delta)),replace=True)
            print('Delta, interval, leave-one-out range pp',100*delta.mean(),
                  100*np.quantile(sample.mean(1),[.025,.975]),100*np.quantile((sum(delta)-delta)/21,[0,1]))
            print('Issuer deltas',delta)
    positive={(r['target'],r['combined']) for r in rows if not r['absent'] and r['strict'] and r['outcome']=='wrong'}
    print('New wrong links',sum(c and (t,False) not in positive for t,c in positive))


if __name__=='__main__':
    results=collect()
    report(results)
    (OUT/'outcomes.json').write_text(json.dumps(results,sort_keys=True))
