"""Prepare three isolated reading tasks and shuffle their responses for blinded review."""
from pathlib import Path
import argparse
from collections import Counter
import json
import random
from scripts.visual_atlas import index
from scripts.atlas_cases import comparisons

FOLDER = Path('corpus/research/atlas/evidence-test')
ARMS = ('image','text','both')


def prepare():
    FOLDER.mkdir(parents=True,exist_ok=True)
    rows=index(Path('corpus'))
    questions=[]
    for number,c in enumerate(comparisons(rows),1):
        pair=[rows[c[k]] for k in ('left','right')]
        text='\n\n'.join(k+' '+r.get('body','') for k,r in zip(('Left','Right'),pair))
        (FOLDER/f'{number}.txt').write_text(c['question']+'\n\n'+text)
        questions.append([number,c['question'],pair[0]['image'],pair[1]['image']])
    (FOLDER/'questions.json').write_text(json.dumps(questions))


def responses(path):
    result={}
    for line in path.read_text().splitlines():
        n,answer=line.split(' ',1)
        if not answer.strip() or int(n) in result:
            raise ValueError(path)
        result[int(n)]=answer
    return result


def blind(arms=ARMS, prefix=''):
    rows=index(Path('corpus'))
    rng=random.Random(7723)
    answers={arm:responses(FOLDER/(arm+'.out')) for arm in arms}
    key=[]
    review=[]
    for n,c in enumerate(comparisons(rows),1):
        order=rng.sample(arms,3)
        key.append(order)
        review.append([n,c['question'],c['answer'],*[answers[k][n] for k in order]])
    (FOLDER/(prefix+'blind.json')).write_text(json.dumps(review,ensure_ascii=False,indent=1))
    (FOLDER/(prefix+'decode.json')).write_text(json.dumps(key))


def score(path, arms=ARMS, prefix=''):
    codes=path.read_text().split()
    key=json.loads((FOLDER/(prefix+'decode.json')).read_text())
    if len(codes)!=len(key) or any(len(c)!=3 or set(c)-set('FPW') for c in codes):
        raise ValueError('Expected three grades per question')
    for arm in arms:
        grades=[code[order.index(arm)] for order,code in zip(key,codes)]
        print(arm,Counter(grades),[i for i,g in enumerate(grades,1) if g!='F'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=('prepare','blind','score'))
    parser.add_argument('--grades',type=Path)
    parser.add_argument('--followup',action='store_true')
    args=parser.parse_args()
    opts=(('repeat','footnotes','check'),'followup-') if args.followup else (ARMS,'')
    if args.stage=='score':
        score(args.grades or FOLDER/(opts[1]+'grades.txt'),*opts)
    elif args.stage=='prepare':
        prepare()
    else:
        blind(*opts)
