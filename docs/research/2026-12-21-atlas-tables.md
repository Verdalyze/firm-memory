# Finding tables without guessing their subject

The detector proposes 1,343 previously unannotated deal pages for ordinary table search. The training target follows the census rule for tables or matrices, excluding sensitivity-only displays. Charts can share a page with tables. The detector cannot determine whether the rows describe peers, forecasts or transactions.

Among 2,277 byte-deduplicated, annotated EDGAR pages, 1,108 had an ordinary table tag. I held out issuer identifiers across six folds using the same forest settings for each feature family. Each cell counts matches to existing tags divided by proposals at a common score cutoff.

| Features | 0.70 | 0.85 | 0.90 |
|---|---:|---:|---:|
| Number and word counts | 755/879 | 534/582 | 442/458 |
| Text rows and aligned edges | 783/859 | 632/652 | 535/550 |
| Existing pixel features | 743/856 | 365/376 | 223/229 |
| All three | 800/871 | 571/585 | 462/465 |

The alignment features join neighboring glyphs and look for repeated row baselines sharing vertical guides. Alignment alone recovered more tables at 0.85. Combining all evidence yielded higher precision. Adding back alignment-only proposals at that cutoff would have introduced 13 mismatches among 130 additional predictions. The selected combined cutoff is exploratory because the same folds informed selection.

## Image check

I shuffled 36 random unannotated pages above the chosen cutoff with 12 below it before inspecting the images. I counted at least two populated rows sharing columns, including comparison matrices and small tables inset in charts. Sensitivity grids alone and single-row callouts were excluded. All 36 proposed pages showed a table. Four rejected examples also qualified, including a qualitative alternatives matrix and a small historical returns table. This small stratified sample cannot establish population recall. Similar designs within an issuer can recur despite byte deduplication.

To replay, use the environment and pixel cache from [the pixel study](2026-12-21-atlas-pixels.md) with accurate OCR, then run `python -m scripts.atlas_tables`. The script exports the path list, scores and three contact sheets under the local atlas directory. With seed 20261221 and row-major numbering across sheets, positions 12, 18, 23, 29, 37, 38, 40 and 42 were judged negative before revealing predictions. Recheck before interpreting an attachment as a specific table type.
