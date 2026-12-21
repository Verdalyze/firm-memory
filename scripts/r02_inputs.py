"""Assemble R02 public filing packets and deterministic OCR samples before scoring."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

from scripts.reference_book import filing, digest

ROOT=Path("corpus/edgar")
OUT=Path("corpus/research/r02")
EXCLUDE=("bumble","greenfire","surgery partners","avidxchange","utz brands","personalis",
         "janus henderson","select medical","penske","cool co","priority technology",
         "forian","accelerant","golden entertainment","mister car wash","soho house",
         "ihs holding","guess inc","canada pension plan")


def assemble():
    paths=set()
    groups=defaultdict(list)
    counts=Counter()
    for entry in map(json.loads,(ROOT/'manifest.jsonl').read_text().splitlines()):
        file=ROOT/entry['accession']/Path(entry['exhibit']).stem/'exhibit.htm'
        if file in paths:
            continue
        paths.add(file)
        if entry['company'].lower().startswith(EXCLUDE):
            counts['excluded']+=1
            continue
        try:
            pages=filing(file)
        except (ValueError,OSError):
            counts['incomplete']+=1
            continue
        counts['complete']+=1
        groups[entry['cik']].append(dict(file=str(file),url=entry['url'],sha256=digest(file),pages=pages))
    packets={}
    seen=set()
    queries=[]
    for cik,books in sorted(groups.items()):
        pool=[]
        for book in books:
            for i,page in enumerate(book['pages'],1):
                if page['sha256'] in seen:
                    counts['duplicate']+=1
                    continue
                seen.add(page['sha256'])
                path=Path(book['file']).parent/page['image']
                pool.append(dict(path=str(path),number=i,**page))
        eligible=[p for p in pool if p['number']>1 and len(p['text'].split())>=40
                  and len(set(re.findall(r'\d+(?:\.\d+)?',p['text'])))>=8]
        if len(eligible)<4:
            counts['small_groups']+=1
            continue
        chosen=sorted(eligible,key=lambda p:sha256(('R02'+p['sha256']).encode()).digest())[:8]
        queries.extend(p['path'] for p in chosen)
        packets[cik]=dict(books=books,pool=pool,chosen=[p['path'] for p in chosen])
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'packets.json').write_text(json.dumps(packets,sort_keys=True))
    (OUT/'query.json').write_text(json.dumps(queries))
    print(counts,len(packets),len(queries),sum(len(p['pool']) for p in packets.values()),
          sum(len(p['books']) for p in packets.values()))
    print(digest(OUT/'packets.json'))


if __name__=='__main__':
    assemble()
