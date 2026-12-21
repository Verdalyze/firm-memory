"""Decode independent two-axis votes only after reviewers have finished."""
from collections import Counter
import json
from pathlib import Path


def vote(codes):
    if len(codes)!=3 or any(c not in ('A','B','T','X') for c in codes):
        raise ValueError('Expected three votes')
    best, count=Counter(codes).most_common(1)[0]
    return best if count>=2 else 'split'


def evaluate(folder):
    key=json.loads((folder/'key.json').read_text())
    panels=[(folder/f).read_text().split() for f in ('votes.txt','second.txt','third.txt')]
    if any(len(panel)!=len(key) or any(len(x)!=2 for x in panel) for panel in panels):
        raise ValueError('Every pair needs both axes')
    for axis in (0,1):
        totals,groups=Counter(),Counter()
        for row,*ratings in zip(key,*panels):
            codes=[r[axis] for r in ratings]
            if len(set(codes))==1:
                totals['unanimous']+=1
            decision=vote(codes)
            if decision in ('A','B'):
                decision=row['order']['AB'.index(decision)]
            if row['candidates'][0]==row['candidates'][1]:
                totals['same']+=1
                if decision not in ('X','T','split'):
                    decision='identical'
            totals[decision]+=1
            groups[row['group'].split('_')[0],decision]+=1
        print(('Composition','Analysis')[axis],totals,groups)


if __name__=='__main__':
    evaluate(Path('corpus/research/atlas/holdout32'))
