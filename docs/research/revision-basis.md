# One observation date, two published values

Exploratory source audit, 22 December 2026. No new slides or changes to production. The [existing Utz comparison](utz-transfer.md) reproduces the July book faithfully. It needs a warning if used to reconstruct June's original opinion materials.

## What the books show

Citi's [March 31 book, image 9](https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxx.htm), [June 19 book, images 11 and 12](https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxxiii.htm) and [July 19 book, images 11 and 12](https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxxv.htm) cover observations on March 30, June 18 and July 17. I read the five original page images beside their filed text. The three full packets contain 62 images. The code pins exhibit hashes and uses manually reviewed extraction positions. The seven date panels contain seven ranges each, giving 98 endpoint readings across 42 distinct date, method and side combinations. These are repeated observations within one deal.

For the June 18 public-company range based on 2027E EBITDA, both June pages show **$5.20–$8.55**. July p. 12 prints **$4.50–$8.55** for June. Both books describe the earlier multiple range as 6.3x to 8.3x. No explicit reconciliation of the low endpoint appeared on the reviewed pages. The July low for July itself is $5.70. A reader using the July comparison sees a $1.20 rise from June. A reader comparing contemporaneous summaries sees a $0.50 rise. The difference in that conclusion is $0.70 per share.

### Check against the plotted evidence

I withheld both endpoints of the disputed row and fitted a linear horizontal scale using the 12 remaining endpoints from the same June panel in July's book. The [existing bar detector](mark-geometry.md) used its reviewed row locations. At native width, the low edge was x204, compared with predicted positions 203.42 for $4.50 and 209.82 for $5.20. Maximum residual among the calibration endpoints was 0.59 pixel. At half resolution mapped back to source pixels, the edge was still x204, predictions 203.46 and 209.83, largest calibration residual 1.00. July's bar supports the July label. The bar and label may share the same underlying error. Neither establishes the correct economic input.

A second inconsistency occurs within June p. 12. The header says $7.05 and the premiums commentary says $7.14. At 30% and 50% premiums, $7.05 produces $9.165 and $10.575. Both fit the printed $9.15 and $10.55 within half a five-cent rounding increment, allowing either side of a tie. The $7.14 reference gives $9.282 and $10.71. Neither fits. The June summary also shows $7.05. Preserve the source wording separately from any recomputation.

## Storage and retrieval experiment

Hold date, method and endpoint side fixed. Compare each of the 98 readings with a single value picked for its key across the full archive. Last occurrence matches 96, earliest and majority each match 97. Grouping by source book as well matches all 98. This is a replay of observed records, with the requested source known. It measures preservation, not truth or generalization. A majority gives two votes to the same June book. In a date-only query the unresolved key should return both sources. An as-of query must exclude later editions before ranking.

Store both the observation date and edition, plus page, method, side, unit, basis, source hash and review state. Return a scoped example for a specific edition. A later book can qualify a previous observation without overwriting its original record. A change in figure or assumption should invalidate dependent summaries, including the inferred $1.20 change.

## Header control

The [price swap experiment](utz-swap-probe.md) checks positions against the July chart. To test the remaining gap, I read date headers and visible method words from the existing PDF with Poppler. Using the same extracted coordinates and values, I exchanged the date headers once and each possible pair of method labels, 21 cases. Binding the 28 endpoints to the displayed date and method caught all 22 changes. Reordering both dates together with their complete panels passed. No files were altered. These tests mutate parsed observations. The method vocabulary and coordinate windows are specific to this rendering. They do not assess OCR failure or infer a heading on another template.

## Reproduction

Use the public SEC archive, the local Utz-ranges-v2 PDF and Poppler. Run from the project root.

```sh
PYTHONPATH=src:. uv run --offline --no-project --with pillow python -m scripts.revision_basis
PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/test_revision_basis.py tests/test_utz_swap_probe.py
```

For the storage replay, flatten the ordered source panels returned by `read()`. For each observed key, select the last, first or most frequent value over all panels, then the first value within its source exhibit. Count equality with the original entry. The five manually mapped pages are the full sample. A missing local source fails the check.

A targeted search on 22 December for “chart fact checking numerical visual evidence ChartCheck ACL 2024” located [ChartCheck](https://aclanthology.org/2024.findings-acl.828/). It studies explanations of claims about chart images. Here the diagnostic is narrower, using a measured edge and arithmetic to explain which displayed claim is supported. No model scores or benchmark thresholds are transferred.
