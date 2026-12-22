"""Offline H26-strip anchor challenge. Deliberately simple presence baselines."""
from hashlib import sha256
import json
from pathlib import Path
import re

from scripts.strip_screen import OUT

TERMS = re.compile(r'\b(offer|merger consideration|acquisition price|purchase price|proposal|per share|in cash|cash consideration)\b', re.I)


def signals(document, amount):
    text = ' '.join(document.split()).replace(',', '')
    value = amount.replace(',', '')
    token = re.compile(r'\$\s*' + re.escape(value) + r'(?!\d|\.\d)')
    hits = list(token.finditer(text))
    nearby = any(TERMS.search(text[max(0, m.start()-80):m.end()+80]) for m in hits)
    return value in text, bool(hits), nearby


def challenge(controls):
    pool = (OUT/'shortlist.json').read_bytes()
    if sha256(pool).hexdigest() != '1ddbd8b59d3b55e2869777336b507af011f3071550d692a2ab1c046394c5d727':
        raise ValueError('Recheck shortlist')
    selected = {r['index']: r for r in json.loads(pool)}
    if sorted(r['index'] for r in controls) != sorted(selected):
        raise ValueError('Each case requires a control or an exclusion')
    for row in controls:
        i = row['index']
        if not row.get('decoy'):
            print(i, 'excluded', row.get('issue'))
            continue
        target = selected[i]
        document = Path(target['document']).read_bytes()
        if sha256(document).hexdigest() != target['document_sha256']:
            raise ValueError('Source changed')
        amount = target['printed_amount']
        decoy = str(row['decoy'])
        if amount == decoy or not signals(document.decode(), decoy)[1]:
            raise ValueError(f'Recheck distractor for {i}')
        yield dict(index=i, original=signals(document.decode(), amount),
                   decoy=signals(document.decode(), decoy),
                   percent=signals(f'Offer {amount}%', amount),
                   appended=signals(f'Offer ${amount}1', amount))


if __name__ == '__main__':
    controls = [r for k in 'abc' for r in json.loads((OUT/f'check-{k}.json').read_text())]
    results = list(challenge(controls))
    (OUT/'anchor-results.json').write_text(json.dumps(results, indent=2))
    print('Reviewed pairs', len(results))
    for key in ['original', 'decoy', 'percent', 'appended']:
        print(key, [sum(r[key][i] for r in results) for i in range(3)])
    for i in range(3):
        print('Both correct', [r['index'] for r in results if r['original'][i] and not r['decoy'][i]])
