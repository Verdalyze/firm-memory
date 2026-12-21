"""Open-reference stress test on two reviewed local landscape exports."""
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from firm_memory.growth import compare
from firm_memory.landscape import _read
from firm_memory.office import read_pptx


def run(folder, deck, source, page, reference, columns):
    packet = json.loads((folder/'packet.json').read_text())
    item = packet['pages'][page-1]
    original = Path('corpus/edgar')/reference/item['image']
    assert item['number']==page and sha256(original.read_bytes()).hexdigest()==item['sha256']
    fields,rows,_ = _read(folder/(source+'.csv'))
    table, = read_pptx(folder/(deck+'.pptx'))['slides'][0]['tables']
    assert table==[fields]+[[r[f] for f in fields] for r in rows]
    data = [[row[c] for c in columns] for row in table[1:]]
    def assess(rows):
        return [compare(*r,2) for r in rows]
    baseline = assess(data)
    print(deck, Counter(baseline))
    for cols in [(0,),(1,),(2,),(0,1,2)]:
        result = Counter()
        for i,j in combinations(range(len(data)),2):
            trial = [r[:] for r in data]
            for col in cols:
                trial[i][col],trial[j][col] = trial[j][col],trial[i][col]
            assert trial!=data
            assert Counter(v for r in trial for v in r)==Counter(v for r in data for v in r)
            errors = assess(trial)
            result["conflict" if 'conflict' in errors else 'review' if errors!=baseline else 'unchanged']+=1
        print(cols,result)


if __name__=='__main__':
    d = Path('corpus/research/studio')
    run(d,'Personalis','personalis',21,'0001193125-26-377066/d81410dex99c6',(1,2,3))
    run(d/'cross','Penske-context','penske-context',10,'0001140361-26-045394/ny20083135x2_exc4',(0,2,4))
