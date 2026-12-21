# Dense matrices and composition labels

Open-reference trial on [Priority Technology Holdings, Barclays, January 2026](https://www.sec.gov/Archives/edgar/data/1653558/000121390026114469/ea030984401ex99-c2.htm), Project Prism. The generator saw the 33-page local packet and original images 26 and 27, printed pages 20 and 21. It checked the issuer in the later definitive proxy. The financial data comes from the bank exhibit. The two pages contain different Payables shares for three observations. The slide retains the ring values and names both figures in each discrepancy. We cannot resolve the difference from rounded amounts. Source annotations distinguish percentages excluding corporate allocations from dollar totals net of those allocations.

The matrix retains the six reporting columns, shaded pro forma series, compact color-keyed margin and growth boxes, period labels, central totals and eighteen editable rings. We omitted the adviser logo and replaced the original footer with attribution and source caveats. The PDF contains the 136 expected numeric annotations apart from the additional discrepancy text, checked by amount and occurrence count. This check cannot detect swaps. We visually compared the matrix with the original separately. All eighteen chart caches matched their embedded workbooks.

## What failed

The final three-category slice can be as small as one percent. An interior label would fall across the boundary. The compact renderer moves a narrow final slice label outside the ring. Initially several of these labels touched the margin boxes in the adjusted EBITDA row. Moving that row's margin boxes up resolved the collision. The first two slices must be at least twelve percent each.

The general renderer assigns labels and approved marks to left and right columns. Initial attempts with many one-percent shares fanned out from nearly coincident lines near twelve o'clock. We now test 180 orientations and maximize the narrowest vertical separation of neighboring leader origins on each side. We then preserve angular order and enforce at least 32 pixels between label centers on a 420-pixel-high panel. The orientation varies by composition. Prefer the fixed compact arrangement for repeated aligned comparisons.

We ran 1,800 deterministic layout tests at four through twelve segments, including eleven adjacent one-percent slices. Nine intentionally artificial charts rendered to PDF using marks from the reviewed [IHS case](native_ihs.md). Those diagnostic pages are fictional. The tests check ordering, count and vertical clearance. They do not certify font fit or future PowerPoint rendering. The twelve-mark export showed distinct leaders after rotation. All nine diagnostic workbook comparisons passed. Label shapes remain independent of the workbook and require regeneration after changes.

## Reproduction

Use the local ignored research folder for the reviewed data. The test and panel module work without the deal assets. For the case study, use the full packet plus visually checked prism.json with periods, segments and three rows. Each row has name, dollar totals and segment shares by period in legend order. Growth and margin arrays follow the bank's box order, reversed from the legend. Use a null period for missing data and a two-entry pf array for additional pro forma growth. The diagnostic requires the local IHS packet and reviewed marks. No source data or graphics are redistributed with the scripts.

```sh
d=corpus/research/studio/composition
b=corpus/edgar/0001213900-26-114469/ea030984401ex99-c2
python scripts/reference_book.py "$b/exhibit.htm" 26 27 > "$d/packet.json"
python scripts/composition_test.py
python scripts/composition_study.py
soffice --headless --convert-to pdf --outdir "$d" "$d/Prism.pptx" "$d/Routing.pptx"
python scripts/native_consistency.py "$d/Prism.pptx"
python scripts/native_consistency.py "$d/Routing.pptx"
```
