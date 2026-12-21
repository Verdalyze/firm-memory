# Do the deal-book shape rules travel to investor presentations?

The original deal model proposed four time series and four plain bar charts across 648 investor pages at the cutoffs used for deal books. Only two of each matched the visual screen. Retain a separate, screened layer for these presentations. Its 287 labels cover 232 pages. A page can include multiple charts and some labels describe smaller secondary panels.

## Source and scope

Use the 12 public investor-day PDFs in the [atlas expansion](2026-12-21-atlas-expansion.md). I visually screened all pages at 186 × 108 pixels in page order, marking recognizable visual forms, then enlarged a subset to 350 × 197. These are model-assisted visual judgments and can miss finer details. Plain bars, stacked bars, paired bars and waterfalls have distinct labels. A doughnut-shaped sequence of business lines does not establish a quantitative share of total. Similarly, a sheet with columns may just be a branded list.

## Transfer ablation

Train on existing deal tags with the pixel study's features and parameters. The numbers are matched predictions divided by all proposals. A strict plain-bar prediction can disagree with a visually related stacked or grouped bar. The screen may miss legitimate matches. Treat these as agreement rates.

| Inputs | Form | 0.30 | 0.50 | 0.70 | Screened pages |
|---|---|---:|---:|---:|---:|
| Shapes and layout | Time series | 5/8 | 2/4 | 0 proposals | 25 |
| Shapes alone | Time series | 6/10 | 0/2 | 0 proposals | 25 |
| Shapes and layout | Plain bars | 52/94 | 22/30 | 3/4 | 108 |
| Shapes alone | Plain bars | 52/91 | 24/31 | 2/4 | 108 |

Lowering the shape-only threshold to 0.50 recovered 24 of 108 plain bar pages. Relaxing it further to 0.30 brought in 28 additional matches among 60 additional proposals. Even at that threshold the model missed half the screened pages. Use model scores to prioritize review and retain the screen as the source of the displayed labels.

## Enlarged-image audit

Sample up to four initial positives for each form without replacement, using NumPy default_rng(31) in screen order and the source manifest ordering within each form. The counts below describe the initial labels before corrections. They measure consistency on a second inspection, with the same reviewer and limited samples. They cannot establish out-of-sample precision.

| Initial label | Supported on enlargement |
|---|---:|
| Stacked bars | 4/4 |
| Plain bars | 3/4 |
| Waterfall | 4/4 |
| Time series | 4/4 |
| Scatter plot | 3/3 |
| Sensitivity analysis | 1/1 |
| Logo grid | 3/4 |
| Cohort table | 0/1 |
| Area chart | 4/4 |
| Share of total | 4/4 |
| Geographic map | 4/4 |
| Milestone timeline | 4/4 |
| Paired bars | 3/4 |
| Alternatives matrix | 2/2 |

Two corrections moved paired and plain bars between categories. A colored ranking grid had been mistaken for a logo grid and a cohort table. Both labels were removed. The review also excluded a projected scenario fan from time series and removed an ambiguous stack label from a capital return panel.

## Replay

Run `python3 -m scripts.atlas_transfer` to write the local index from the screened public page identifiers. Add `--audit` in the [pixel study environment](2026-12-21-atlas-pixels.md) after generating pixel-features.npz to reproduce the ablation. The edited screen supersedes the original sample. The enlarged-image audit above documents the original judgment pass.
