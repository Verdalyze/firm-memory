"""Exploratory stress test on R02 output. Never infer equivalence from token overlap."""
from collections import Counter
from pathlib import Path
import json
import re

from scripts.r02_inputs import OUT


def anchors(text):
    # Deliberately narrow. OCR strings such as a year or a bare page number do not count.
    return set(re.findall(r'(?<![\w.])(?:\$\d+(?:,\d{3})*\.\d{2}|\d+\.\d{1,2}x)(?![\w.])',
                          text.lower().replace('×','x')))


def region(text):
    return set(re.findall(r'\b(?:india|north america)\b',' '.join(text.lower().split())))


def audit():
    queries=dict(map(json.loads,(OUT/'accurate.jsonl').read_text().splitlines()))
    texts={r['path']:r['text'] for g in json.loads((OUT/'packets.json').read_text()).values() for r in g['pool']}
    results=Counter()
    for row in json.loads((OUT/'outcomes.json').read_text()):
        if not (row['strict'] and row['combined'] and row['picked']):
            continue
        a,b=queries[row['target']],texts[row['picked']]
        place=bool(region(a) and region(b) and region(a).isdisjoint(region(b)))
        diff=anchors(a)-anchors(b)
        if row['target'].endswith('g136127dsp111.jpg'):
            print(row['absent'],place,sorted(diff))
        for name,flag in {'region':place,'two missing':len(diff)>=2,'either':place or len(diff)>=2}.items():
            results[name,row['outcome'],flag]+=1
    print(results)


if __name__=='__main__':
    audit()
