"""Exploratory coverage screening on complete SEC books and the earlier type sample."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path

from body_scale_probe import read, sources
from reference_book import filing
from reference_density import coverage, tsv_words


@cache
def packet(folder):
    try:
        return {x['image']:x['text'] for x in filing(folder/'exhibit.htm')}
    except (ValueError, OSError):
        return {}


def check(item):
    group,issuer,path = item
    layer = packet(path.parent).get(path.name)
    if not layer:
        return group,issuer,path.name,'no_packet',0,0
    tsv = read(item)[-1].read_text()
    hit = coverage(layer,tsv_words(tsv))
    return group,issuer,path.name,hit['status'],hit['source_distinct'],hit['ocr_distinct']


if __name__=='__main__':
    folder = Path('corpus/edgar/0001140361-25-040576/ny20057455x1_exc8')
    rows = [r for r in sources() if r[0]!='seam']
    rows.extend(('book','1944057',folder/name) for name in packet(folder))
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(check,rows))
    for group in ('financial','context','book'):
        sample = [r for r in results if r[0]==group]
        flags = [r for r in sample if r[3]=='check_image']
        print(group,len(sample),Counter(r[3] for r in sample),len({r[1] for r in flags}))
        print(*(r[2] for r in flags))
