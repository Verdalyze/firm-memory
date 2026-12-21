"""Exploratory book identity and wrong-book stress test on the scored R02 set."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from scripts.r02 import OUT, features, similarity, winner, digest


def sweep():
    plan=Path('docs/research/protocols/R02.md').read_text()
    entries=sorted(map(json.loads,(OUT/'accurate.jsonl').read_text().splitlines()))
    if ('Packets '+digest(OUT/'packets.json') not in plan
        or 'Sorted OCR '+sha256(json.dumps(entries).encode()).hexdigest() not in plan):
        raise ValueError('Check frozen inputs')
    ocr=dict(entries)
    packets=json.loads((OUT/'packets.json').read_text())
    totals=Counter()
    for group in packets.values():
        pool={p['path']:features(p['text']) for p in group['pool']}
        for target in group['chosen']:
            a,b=features(ocr[target])
            book=Path(target).parent
            candidates={'issuer':list(pool),
                        'accession':[k for k in pool if Path(k).parent.parent==book.parent],
                        'book':[k for k in pool if Path(k).parent==book]}
            alternatives=sorted({Path(k).parent for k in pool}-{book})
            if alternatives:
                # Worst competing book as judged by the highest unthresholded numeric match.
                wrong=max(alternatives,key=lambda d:max(similarity(a,c) for k,(c,_) in pool.items()
                                                        if Path(k).parent==d))
                candidates['wrong']=[k for k in pool if Path(k).parent==wrong]
            for combined in (False,True):
                values={k:(similarity(a,c)+similarity(b,d))/2 if combined else similarity(a,c)
                        for k,(c,d) in pool.items()}
                for mode,keys in candidates.items():
                    for remove in (False,True):
                        if mode=='wrong' and not remove:
                            continue
                        scores={k:values[k] for k in keys if not remove or k!=target}
                        choice=winner(scores,True)
                        outcome='correct' if choice==target else 'wrong' if choice else 'decline'
                        totals[combined,mode,remove,outcome]+=1
    for combined in (False,True):
        for mode in ('issuer','accession','book','wrong'):
            print(combined,mode,[[totals[combined,mode,rm,o] for o in ('correct','wrong','decline')]
                                 for rm in (False,True)])


if __name__=='__main__':
    sweep()
