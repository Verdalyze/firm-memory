# Shared filing holdout check

Exploratory audit, 22 December 2026. A single SEC accession in the local manifest belongs to both ReNew Energy Global plc (1848763) and Canada Pension Plan Investment Board (1283718). The previous lookup retained whichever row appeared last. Giving accession 0001193125-26-398221 to the fixed lookup as the sole task in memory excluded both issuers. This accession is outside the current task set.

The lookup now follows every issuer on a held accession, every accession for those issuers and their co-filers until no additional issuer is found. This deliberately excludes even unrelated filings of a co-filer. Common institutional filers may therefore cost coverage. Missing task accessions still raise an error. Two synthetic row-order cases failed before the change and passed afterwards, including a second link, repeated rows and an independent control.

## Current corpus

Manifest SHA-256 `8d8ed09be8fc0f90baad57d9ba7edeadeeb3d0fafa7632550c81428df4e0c78f`. Both implementations excluded the same 20 CIKs for 65 tasks across 20 accessions. The curated pool retained 682 annotated pages with 673 unique image hashes. All annotated pages for held issuers gave 1,418 pages with 1,396 unique image hashes. There was no shared task accession or exact image hash between the pools. Reformatted copies and other aliases can evade this check. No archived result, task, split file or provider protocol changed.

Run `PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/test_pack.py tests/test_library.py tests/test_reference_firms.py`. To replay the local counts from the checkout, run this with the same Python path.

```python
from hashlib import sha256
from pathlib import Path
import json
from firm_memory import pack, tasks

r = Path("corpus")
rows = map(json.loads, (r / "edgar/manifest.jsonl").read_text().splitlines())
old = {row["accession"]: row["cik"] for row in rows}
task_rows = tasks.load_tasks(r)
accessions = {t["accession"] for t in task_rows}
held = pack.excluded_ciks(r)
print(len(task_rows), len(accessions), len(held), held == {old[a] for a in accessions})
a = pack.design_slides(r, held)
b = [(p, d) for p, d in pack.train_slides(r, set()) if d["cik"] in held]
def images(rows):
    return {sha256(i.read_bytes()).digest() for p, _ in rows if (i := pack._image(p))}
x, y = images(a), images(b)
print(len(a), len(b), len(x), len(y), len(x & y), len(accessions & {d["accession"] for _, d in a}))
```

## External references

Separately scanned nine publisher PDFs in the three local coverage folders (198 text-bearing pages). Files were db, jp, jp2, lincoln, piper, stifel, william, ec-highlights and ec-pca. All nine file digests differed. Used pdftotext, split at form feeds, collapsed whitespace and searched case-insensitive whole phrases for shortened held issuer names plus Cool Company and IHS Towers. No match. The four-page Select Medical revised control matched on all four pages. This screen cannot certify absence of an undisclosed deal, a chart-only image or a different company name.

For external references, require separate review of transaction families, issue date, exact PDF digest and page. Keep the supplement separate from blind runs and count its documents independently of SEC books. Restrict what reaches the model to approved design fields. A publisher URL is insufficient evidence of independence.
