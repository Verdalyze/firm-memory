# Which pipeline claims survive replay?

Exploratory audit, 23 December 2026. Two independent reviewers traced extraction and retrieval, and generation and checks. The research lead separately challenged the style score. We used local Git history through `a7a5189`, public filing images, frozen experiment outputs and synthetic perturbations. Commit IDs below refer to the local history before republication. Subjects and paths disambiguate rewritten IDs. We did not run a model, regenerate the historical experiments, measure banker preference or estimate production error rates.

## Title recovery depends on the layout

`8cfb7a2` introduced profile extraction. The [style study](2026-12-23-swarm-a-style-extract.md) reports 13/16 held-out title tops within 0.005 page heights and already flags PJT. In `scripts/style_extract_eval.py:118–127`, the profile and the held-out target both rely on the same detector. This measures consistency. It cannot independently verify which words form the heading.

On the [census](heading-census.md) pages we checked whether a detected heading started in a broad upper-left region, x below 10% and y between 2.5% and 17%. PJT image 12 returns x = 63.2% despite the left title column. We changed the horizontal search interval from 16–75% to 1.5–23.5% in scratch copies of `src/firm_memory/style_extract.py`.

| Page group | Current | Narrow search only | Also narrow the segment selection interval |
|---|---:|---:|---:|
| Cascade | 3/31 | 2/31 | 30/31 |
| Oak | 8/9 | 9/9 | 9/9 |
| Stellar | 16/16 | 16/16 | 16/16 |

The second selection in `_segment` can undo the initial search. The apparent gain is tuned on Cascade. A logo or a note can pass this coordinate test. Before any default change, annotate actual heading words and boxes on fresh books, including right-panel headings.

## What memory keeps and what it returns

- **Repeated evidence.** `8c4d5d1` introduced rules and examples from graded edits. `a7d722d` ranks rules by eligible deliverable share. In `src/firm_memory/standard.py:91–129` the supporting matter count and the retained examples respond differently to copies. Replaying `scripts/kestrel_memory_probe.py` with 0, 5 and 20 copies keeps two supporting matters while summed grade moves 1.9 → 6.9 → 21.9 and distinct returned examples fall 2 → 1 → 1. Exact deduplication preserves two in every case. This synthetic test uses a single rule. It does not establish a ranking reversal or justify merging independent repeated feedback.
- **Position tiebreak.** `582fb00` added exemplar grids. `src/firm_memory/exemplar.py:47–66` uses the last numeric run as page position. The `g1` suffix makes all 31 Cascade and 16 Stellar substantive images look like page 1. Replacing this with HTML order in memory, excluding the target and identical slide types, changed the ordered first three for Cascade 15/31, Oak 0/9 and Stellar 0/16. First choice changed on 0/56. This isolates an experimental selector, outside the MCP path. Pass explicit filing order before attributing a gain to proximity.

## A style score can run backwards

`91ea41e` added ranked variants and `40c56f2` made distance v2 optional. `house.variants` defaults to v1. In `src/firm_memory/fidelity.py`, progress is 100 × (floor − distance) / (floor − ceiling). If the cross-book floor is lower than the within-book ceiling, a worse distance earns more points. Equal anchors produce division by zero.

We used all 65 substantive pages from the four census books. Slide a window of 3, 4 or 5 pages along each book's eligible sequence. For each window, use the first three eligible pages of each other book as the floor sample. Recompute with the last three for sensitivity. Use the implementation's upper middle value for even counts.

| Book | Windows | Inverted v1, early / late | Inverted v2, early / late |
|---|---:|---:|---:|
| Cascade | 84 | 3 / 4 | 0 / 0 |
| Oak | 18 | 0 / 0 | 0 / 0 |
| Stellar | 39 | 0 / 0 | 0 / 0 |
| Mango | 18 | 0 / 0 | 0 / 0 |

For Cascade images 11–13 the early v1 floor is 0.5058 and ceiling 0.5602. No ties occurred. Even with positive spans, 1,422/2,842 v1 and 1,417/2,924 v2 same-book page comparisons fell outside 0–100 using early floors. These repeated, overlapping observations are diagnostic. The scale is relative and unbounded. The result does not show historical winners changed, or v2 predicts taste. Suppress the normalized contribution on nonpositive spans and retain raw distance for diagnosis until ranking can be calibrated against independent judgments.

## What the generation checks actually count

- `bf00d24`, [wave 5 AF](2026-12-23-wave5-af-native2.md). Recounting the five frozen profile results gives 372 exact fields plus 30 within tolerance out of 431 (86.3% exact, 93.3% including tolerance). Eleven missed and 18 were absent. The separate frozen comparison had 0/58 identical slide XML results. Those figures agree with the report. XML changes can be visually trivial. Field recovery cannot stand in for visual or byte-level reproduction.
- `f225036` and `abf4bdc`, [wave 5 AG](2026-12-23-wave5-ag-integrate.md). The summary says 20 drawn pages, but CITI-DCF failed in each arm. Each arm has 19 assessed pages, 11/20 primary successes including the failure in the denominator. The separate sweep checks 774 slide specifications (590 singles and 184 continuation halves), with continuation attempts limited to the first 141 frames. The replay found zero foreign tokens under both historical token checks. These counts do not establish a complete exported-page reconciliation.
- In `scripts/wave5_ag.py:217–233`, the `foreign` helper returned no flag for six synthetic changes. These were accounting parentheses around 10, a percent versus a multiple, 3 replacing 24, exchanging 10 and 20, omitting 20, and repeating 10. It caught 4 replacing 24 and an explicit minus sign on 10, and correctly allowed 10.00 for 10. Compare signs, units, row and period keys, and occurrence counts at export. These are checker limitations, not errors observed in those 774 specifications.

## Reproduction boundary

Run from the project root with `PYTHONPATH=src:scripts` and the repository interpreter. The public synthetic probe is `scripts/kestrel_memory_probe.py`. The local scripts under ignored `corpus/research/pipeline-audit/` are `memory/{test,railtest,rail2test,rank}.py`, `span.py`, `late.py` (after the early feature cache), and `eval/replay.py`. The replay expands three home-relative driver paths at runtime. It requires the original local wave 5 AF and AG caches. The score checks require macOS image decoding and the census file lists. No raw documents or recovered private examples are included.

Focused test runs passed 27 tests in `tests/test_house.py` and `tests/test_fidelity.py`, and 25 in `tests/test_judge.py`, `tests/test_perturb.py` and `tests/test_research_judge.py`. The replay used the original runtime. The subsequent [pipeline review](pipeline-review.md) records the ranking guard and retrieval changes. Next compare guarded and raw rankings on independently rated variants, and evaluate title location against independent text labels.
