"""Offline evidence suggestions. Offsets refer to the whitespace-normalized proxy."""
import json
import re
from collections import defaultdict
from datetime import datetime
from hashlib import sha256
from pathlib import Path

OUT = Path('corpus/research/exchange/market')
SOHO = '0001140361-25-035726'
DATE = re.compile(r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, 20\d\d\b', re.I)
PRICE = re.compile(r'\$\s*(\d{1,4}\.\d{2})(?!\d|\s*(?:million|billion|%))', re.I)
CLOSE = re.compile(r'\bclos(?:ing (?:stock |market |share |trading |sale |sales )?price|e of trading|ed (?:at|on)|e price)\b', re.I)
LITERAL = re.compile(r'\bunaffected\b', re.I)
CONTEXT = re.compile(r'(?:last|final) (?:full )?trading day (?:prior to|before|preceding).{0,100}?(?:media|report|article|rumor|speculation|announcement of the initial)', re.I)


def retrieve(document, mode):
    text = ' '.join(document.split())
    cues, closes, direct = defaultdict(list), defaultdict(list), defaultdict(list)
    for chunk in re.finditer(r'.+?(?:[.?!](?= )|[;•○]|, and on (?=[A-Z])|$)', text):
        sentence = chunk.group()
        literal = list(LITERAL.finditer(sentence))
        markers = literal + (list(CONTEXT.finditer(sentence)) if mode else [])
        quotes = list(CLOSE.finditer(sentence))
        if not (markers or quotes):
            continue
        dates = list(DATE.finditer(sentence))
        if not dates:
            continue
        def nearest(position):
            match = min(dates, key=lambda d: abs(d.start()-position))
            if abs(match.start()-position) <= 115:
                try:
                    return datetime.strptime(match.group(), '%B %d, %Y').date().isoformat()
                except ValueError:
                    return None
        local = set()
        for marker in markers:
            day = nearest(marker.start())
            if day:
                cues[day].append(chunk.start()+marker.start())
                local.add(day)
        for amount in PRICE.finditer(sentence):
            if not quotes:
                break
            price = amount.group(1)
            pos = amount.start()
            q = min(quotes, key=lambda m: abs(m.start()-pos))
            if q.end() <= pos:
                between = sentence[q.end():pos]
                if len(between) > 76 or re.search(r'\$|%|premium|offer|consideration|discount|compared', between, re.I):
                    continue
            elif not re.fullmatch(r' (?:per share )?(?:unaffected )?', sentence[amount.end():q.start()], re.I):
                continue
            day = nearest(pos)
            if not day:
                continue
            key = (day, price)
            closes[key].append(chunk.start()+pos)
            if day in local and any(abs(m.start()-pos) < 140 for m in markers):
                direct[key].append(chunk.start()+pos)
    evidence = direct if direct or mode < 2 else {k: v for k, v in closes.items() if k[0] in cues}
    pair = next(iter(evidence)) if len(evidence) == 1 else None
    return dict(pair=pair, evidence=[dict(date=d, price=v, offsets=positions, markers=cues[d])
                                     for (d, v), positions in sorted(evidence.items())])


def run():
    ids = sorted({t[:20] for split in ('a', 'r') for t in Path(f'corpus/bench/set-{split}.txt').read_text().splitlines()} - {SOHO})
    raw = {i: Path('corpus/edgar', i, 'proxy.txt').read_bytes() for i in ids}
    fingerprint = sha256(''.join(i+sha256(data).hexdigest() for i, data in raw.items()).encode()).hexdigest()
    if fingerprint not in Path('docs/research/protocols/Exchange-market.md').read_text():
        raise ValueError('Archive changed')
    OUT.mkdir(exist_ok=True, parents=True)
    results = {i: [retrieve(data.decode(), mode) for mode in range(3)] for i, data in raw.items()}
    (OUT/'predictions.json').write_text(json.dumps(results, indent=2))


if __name__ == '__main__':
    run()
