# Which two-line failures can a layout change recover?

23 December 2026. Exploratory follow-up under the [recovery protocol](protocols/subtitle-recovery.md). The inputs are synthetic range charts and transaction tables. The five Soho House pages crossed with two canvases and four profiles stay in the [paired study](subtitle-endurance.md). One of those 40 cases raised the two-line fit flag and is excluded here.

## What actually failed

Only **313 of 3,029** initial fit errors named the subtitle. All 313 were in the Goldman Sachs profile on the 1,056-wide canvas. This post hoc attribution checks the renderer’s first error against the first 60 characters of the seeded subtitle. A second error may emerge after fixing the first.

| First failed element | Cases | Two lines plus layout | Third line alone | Both required | No clear XML |
|---|---:|---:|---:|---:|---:|
| Range chart subtitle | 185 | 0 | 97 | 70 | 18 |
| Other range chart element | 1,889 | 1,368 | 0 | 1 | 520 |
| Table subtitle | 128 | 0 | 98 | 7 | 23 |
| Other table element | 827 | 200 | 0 | 0 | 627 |

The test kept the original two-line limit and tried horizontal group labels on range charts or the existing column fallback on tables. This received first priority when multiple repairs passed the XML collision check. The next choices were a third line alone and both changes. The numbers are counts under that ordering. They cannot estimate the effect of trying a third line first. Of the 1,188 cases without a clear repair, 198 reached a collision in at least one alternative and 990 failed to fit in all three.

One widescreen exception shows why first errors alone cannot select a repair. In range-chart seed 62367, Goldman Sachs, a group label failed to fit. Changing the layout alone led to an XML collision. Only the combined intervention passed geometry.

## Reproduction

Run from the repository root where the original study is retained. Use a new output path on every invocation.

```sh
.venv/bin/python -m pytest -q tests/test_subtitle_recovery.py tests/test_subtitle_endurance.py
cd corpus/research/endurance-01/snapshot
PYTHONPATH=src:. ../../../../.venv/bin/python ../../../../scripts/subtitle_recovery.py .. ../repaired-2
```

The runner checks the frozen [original fingerprint](protocols/subtitle-recovery.md), all 8,232 original pairs, 8,192 synthetic geometry decisions and the 113 pilot keys. It repeats all four arms for the 3,029 synthetic two-line failures and requires the original failure reason and every recorded classification. Only selected clear repairs reach export. A single worker runs LibreOffice batches of up to 32 distinct one-slide files in a new profile. Each PDF must contain one page and nonempty Poppler text. The final recheck reads the original cohort again. Discard incomplete runs. Source checkpoints, generated files, raw readings and diagnostics stay separate.

## Export results

**1,617 of 3,029 failures cleared the original export checks (53.4%).** This denominator retains the 1,188 cases with no eligible layout. All four replayed classifications and baseline reasons matched the saved geometry and pair records. The run exported 1,841 one-page PDFs in 58 batches. All had nonempty text. Every pilot choice and pair of flag lists agreed with the earlier single-file export.

| Subset | Initial failures | Exported | Original checks clear | Tracking diagnostic clear |
|---|---:|---:|---:|---:|
| All | 3,029 | 1,841 | 1,617 | 1,841 |
| First 28 seeds | 196 | 113 | 98 | 113 |
| Later 484 seeds | 2,833 | 1,728 | 1,519 | 1,728 |
| Range charts | 2,074 | 1,536 | 1,344 | 1,536 |
| Tables | 955 | 305 | 273 | 305 |
| Morgan Stanley profile | 714 | 418 | 418 | 418 |
| Goldman Sachs profile | 951 | 627 | 627 | 627 |
| Citi profile | 805 | 419 | 419 | 419 |
| JP Morgan profile | 559 | 377 | 153 | 377 |
| 1,056 × 816 | 1,430 | 936 | 936 | 936 |
| 1,600 × 900 | 1,599 | 905 | 681 | 905 |
| Original subtitle | 719 | 424 | 362 | 424 |
| Short addition | 676 | 386 | 334 | 386 |
| Medium addition | 763 | 485 | 423 | 485 |
| Long addition | 871 | 546 | 498 | 546 |
| Selected layout change | 1,568 | 1,568 | 1,344 | 1,568 |
| Selected third line | 195 | 195 | 195 | 195 |
| Selected combination | 78 | 78 | 78 | 78 |
| No repair | 1,188 | 0 | 0 | 0 |

The subsets overlap. Subtitle additions follow the deterministic seed cycle. Different seeds carry different tables and ranges, so the length rows do not isolate the effect of adding words. Both repair arms involving a third line were selected only in the Goldman Sachs profile.

All 224 export flags were missing tokens on JP Morgan widescreen pages, comprising 192 charts and 32 tables. On every flagged reading a single exact line of tracked letters for CONFIDENTIAL accounted for the difference. No other extraction flag remained. Joining those letters in the diagnostic alone raised clearance to **60.8%**. The tests preserve single-letter omissions, extra words, interior phrases and other profiles. Removing the first complete word from a matched subtitle sequence introduced a new failure on 1,841 of 1,841 readings. Word counts do not establish sign, order, assignment to the correct cell or analytical validity.

## Visual review and next decision

The later sample used the first exported page in each of 21 occupied combinations of shape, selected repair, profile and width. It covered the four subtitle lengths. Two post hoc measurements illustrate why passing screens cannot establish design quality.

- A single range in seed 62038, Goldman Sachs on the smaller canvas, occupied 33.36% of the page height. Across 1,536 exported range charts, seven had a bar taller than one fifth of the page. All seven had one bar. Object height was measured from the native bar shape relative to slide height.
- In 33 exported cases with exactly two native tables aligned at the top and separated horizontally, eight pairs ended more than a fifth of a page apart. Seed 62259 had the largest gap, 35.13% of slide height. The shorter table held one data row. The stress generator also places economically incompatible values in some cells. These cases cannot validate deal analysis.

The one-fifth cutoff describes these examples only. A next test could compare a capped bar height with repacking the unused space into attached supporting detail. Keep the content fixed and measure label interference, lookup accuracy and reader preference separately. No live defaults changed.

Local evidence is under `corpus/research/endurance-01/repaired-1/`. The SHA-256 of this run’s `cases.jsonl` was `38c5862844fe9ce58b9cf0364933557d3c11c91ec3dac345482e9c2e80d86b52`. A separate check reconciled the eligible set, export names, individual PDF hashes and counts. PDF metadata can change across reruns. Compare by case, choice and flags.
