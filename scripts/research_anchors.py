"""Measure stable visual anchors from cross-page agreement."""
from collections import defaultdict
from functools import lru_cache

import numpy as np

import json

from research_master import OUT, features, dilate


@lru_cache(maxsize=48)
def dark(path):
    return features(path)[1].mean(axis=2)<200


def main():
    rows=json.loads((OUT/'metrics.json').read_text())
    groups=defaultdict(list)
    for row in rows:
        votes=np.sum([dark(p) for p in row['refs']],axis=0)
        target=dark(row['query'])
        stats=[]
        for region in (slice(0,58),slice(58,None)):
            gt=target[region]
            mask=dilate(gt)
            stats.append([])
            for level in [3,4,5,6]:
                predicted=votes[region]>=level
                stats[-1].append([np.sum(predicted&mask),predicted.sum(),gt.sum(),
                                  (gt&dilate(predicted)).sum(),predicted.sum()<10])
        groups[row['cik']].append(np.array(stats))
    by_issuer=[]
    for group in groups.values():
        n,p,t,r,skip=np.sum(group,axis=0).transpose(2,0,1)
        by_issuer.append(np.stack([np.divide(n,p,out=np.full(p.shape,np.nan),where=p>0),r/np.maximum(1,t),skip/len(group)],axis=-1))
    print('precision, recall, fewer than 10 anchor pixels')
    print(np.nanmean(by_issuer,axis=0).round(3))
    print('omitted for precision',np.isnan(np.array(by_issuer)[:,:,:,0]).sum(axis=0))
    np.save(OUT/'anchors.npy',by_issuer)


if __name__=='__main__':
    main()
