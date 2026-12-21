"""Compare the bank exhibit with the proxy excerpt on controlled label swaps."""
import json
from collections import Counter
from pathlib import Path

from scripts.research_binding import evaluate, reference, parse, tokens
from scripts.research_claims import ROOT, study


def reconcile(page, proxy):
    outcomes = {page, proxy} & {'flag', 'support'}
    if not outcomes:
        return 'unknown'
    return outcomes.pop() if len(outcomes) == 1 else 'conflict'


def guarded(excerpt, text):
    (a, _), (b, _) = parse(text)
    if not (a ^ b).issubset(set(tokens(excerpt))):
        return 'absent_label'
    return evaluate(excerpt, text, 'combined')


def main():
    records = Path('corpus/edgar/manifest.jsonl').read_text().splitlines()
    manifest = {(r['accession'], Path(r['exhibit']).stem): r for r in map(json.loads, records)}
    counts = Counter()
    sources = {}
    for case in study():
        tid = case['task']
        if tid not in sources:
            task = json.loads((ROOT/'tasks'/f'{tid}.json').read_text())
            sources[tid] = (reference(task, manifest)[1], task['facts'])
        filing, excerpt = sources[tid]
        page = evaluate(filing, case['text'], 'first')
        proxy = evaluate(excerpt, case['text'], 'combined')
        both = reconcile(page, proxy)
        for method, result in [('page', page), ('proxy', proxy), ('combined', both),
                               ('guarded', reconcile(page, guarded(excerpt, case['text'])))]:
            counts[method, case['valid'], result] += 1
        if (case['valid'] and both == 'flag') or (not case['valid'] and both == 'support'):
            print('Review', tid, case['variant'], page, proxy)
    for k, v in sorted(counts.items()):
        print(*k, v)


if __name__ == '__main__':
    main()
