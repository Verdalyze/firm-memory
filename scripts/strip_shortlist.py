"""Create a review queue only. Pin indices to the exact exploratory pool."""
from scripts.strip_screen import OUT, CORPUS, Path, sha256, json

POOL = '121e373cbc428dce440bde1f716ba29d4ba966feb410d2f935ddb19f0bcbab98'
CASES = [
    (0, '212.00', 'proposal', 'Verify proposal date against the preceding $210 version.'),
    (16, '49.00', 'proposal', 'Use this vintage only. Later annual proxies are ineligible.'),
    (25, '10.90', 'offer', 'Separate unaffected value from consortium price.'),
    (33, '16.25', 'conditional stock', 'Check exchange ratio, floor and cash election.'),
    (37, '11.45', 'cash component', 'Contingent value is a separate component.'),
    (42, '8.05', 'offer', 'Earlier bids differ from September offer.'),
    (55, '5.20', 'offer', 'Earlier revisions are not additional deals.'),
    (68, '4.50', 'cash equivalent', 'Preserve consideration election and share basis.'),
    (73, '16.50', 'proposal', 'Check May 8 date.'),
    (81, '10.00', 'offer', 'Separate unaffected and current prices.'),
    (99, '11.00', 'cash alternative', 'Alternative to 0.25 shares. Distinguish controller.'),
    (121, '20.25', 'base price', 'Check whether additional ticking amount applies.'),
    (131, '43.50', 'offer', 'Earlier draft has different range endpoints.'),
    (162, '2.17', 'tender', 'Use original tender materials. OCR quality requires visual review.'),
    (165, '7.02', 'offer', 'Subject is ReNew. Check underlying statement before using amendment.'),
]


def build():
    pool = (OUT/'pool.json').read_bytes()
    if sha256(pool).hexdigest() != POOL:
        raise ValueError('Pool has changed. Re-screen pages before assigning indices.')
    rows = json.loads(pool)
    trained = json.loads((CORPUS/'packs/xbank-v3.json').read_text())['train_accessions']
    manifest = list(map(json.loads, (CORPUS/'edgar/manifest.jsonl').read_text().splitlines()))
    trained_ciks = {r['cik'] for r in manifest if r['accession'] in trained}
    result = []
    for i, amount, role, issue in CASES:
        row = rows[i]
        (cik, name), = row['companies']
        image = Path(row['path'])
        if sha256(image.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError('Changed image')
        proxy = OUT/'proxy'/f'{cik}.txt'
        if not proxy.exists():
            proxy = image.parent.parent/'proxy.txt'
        if i == 162:
            proxy = CORPUS/'edgar/0001140361-26-015029/proxy.txt'
        meta = json.loads(proxy.with_suffix('.json').read_text())
        result.append(dict(index=i, company=name, cik=cik, accession=row['accession'],
                           image=str(image), image_sha256=row['sha256'], source=row['source'],
                           pack_exposure=cik in trained_ciks, document=str(proxy), url=meta['url'],
                           document_sha256=sha256(proxy.read_bytes()).hexdigest(),
                           literal_usages=proxy.read_text().count('$'+amount),
                           printed_amount=amount, role=role, check=issue, status='review'))
    if len({r['cik'] for r in result}) != len(result):
        raise ValueError('Repeated issuer')
    return result


if __name__ == '__main__':
    rows = build()
    path = OUT/'shortlist.json'
    path.write_text(json.dumps(rows, indent=2))
    print(len(rows), 'candidates,', sum(r['pack_exposure'] for r in rows), 'pack-exposed')
    print(sha256(path.read_bytes()).hexdigest())
