# A choice of page layouts can still leave only one chart

Exploratory continuation of [visual choice](visual-choice.md), 22 December 2026. Prior work found [129 frames offering different page forms](2026-12-23-wave5-ag-integrate.md). I tested a narrower question. Can the user choose between two different kinds of quantitative graphic without changing the content set or the frame?

## Audit

Use the historical opt-in sweeps. A frame pairs a specific content version with its style and size. A signature is the set of quantitative chart kinds in the picked spec, including side and below panels. It ignores position, number of copies, labels, tables, grid matrices, cards and text. A football field counts as a range chart. This measure ignores meaningful changes within the same chart family, including changes in which series are emphasized. It measures possible choices before a banker sees a page. Unknown panel kinds fail explicitly.

| Archive | Frames | No valid result | Valid, no chart | First pick chart | Chart only below first | Different nonempty chart signatures |
|---|---:|---:|---:|---:|---:|---:|
| ktoday | 478 | 281 | 63 | 120 | 14 | 0 |
| best-wide (wider forms off) | 478 | 251 | 84 | 128 | 15 | 0 |
| best | 478 | 214 | 70 | 132 | 62 | 0 |
| best+centre | 478 | 206 | 73 | 136 | 63 | 0 |

In best, 127 frames let the reader choose between a graph and no graph. Of 590 picked specs, 319 had no counted graphic, 186 contained columns, 84 ranges and one a bridge. Every full archived arm returned zero for the last column. These are overlapping treatments of 55 content versions. The frame count is not a count of independent deals.

To locate the bottleneck, I also ran the current deterministic wave3_k.contents loader and compose.redrawn with wide=True, including the original version before fit or ranking. Of 55 inputs, 23 had a columns option, 18 had a range option, two had a bridge option and 12 had none. No input had a choice between graph signatures at that stage. Tuning a ranking weight cannot recover an absent candidate. Among 70 valid frames with no chart, 46 started without one and 24 had an option upstream.

## One new reading task

For the [Soho House case](2026-12-22-soho-native.md) the original Morgan Stanley Project Bruce book, printed page 19, groups transactions chronologically and includes deal value and buyer. A new companion view orders 16 pairs by the difference between one-day and unaffected premiums. Nine increase on the unaffected basis, seven match and the largest gap is 82 percentage points. A ring identifies coincident observations. The ownership groups are summarized separately, and the right-hand price ranges preserve reported rounding. The viewer loses the buyer and aggregate value lookup, so retain the schedule alongside this view. This is an open-reference authored prototype, not a new generator default.

Each MS19 source row matched the archived exhibit text after whitespace normalization. All four versions preserved the month, target and pair of premiums. A value-only multiset check would miss a name swap. The revised guard matches a unique announcement month and allows source-name prefixes in the shorter variants. Four intact controls passed. In each version every adjacent target swap including wraparound and each single substitution of the first premium with −99% failed, 128 controls in total. Month matching is specific to this sample. All 16 groups of printed percentage and change labels were checked in the PDF. The first render crowded the top endpoint against the change column, so the shared axis was narrowed and the panel rechecked.

## Reproduction

From the checkout run the following on the local archive. It reads stored JSON, performs no model calls and changes no historical results.

```sh
PYTHONPATH=src:. .venv/bin/python scripts/visual_choice_audit.py ../firm-memory-wave5-ag/sweep/*.jsonl
PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/test_visual_choice_audit.py
```

Direct study outputs, the packet, reviewer records and exploratory drivers remain outside Git under corpus/research/b2-review. See [Board 2](board2-openai.md) for the independent review.

## Replaying the missing charts

For the 24 chart-eligible frames whose valid picks were all non-graphs, a local observation wrapper logged each chart candidate passed to compose._try. The original scoring code ran unchanged. All 24 picked lists reproduced the archived slide specs, redraw tags and scores in order. Zero chart candidates survived to ranking. Among 2,308 rejected attempts the recorded reasons were fit 1,446, orphan 388, type 260, stretched 114, ragged 80 and collision 20. These are first recorded reasons across correlated attempts. Do not equate the counts with independent frames or expect eliminating one check to recover as many results. Inspect the remaining 62 frames where a chart is available below the first position separately.
