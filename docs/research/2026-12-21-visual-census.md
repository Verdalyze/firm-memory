# How often does a deal question predict the visual?

The question helped predict existing visual labels on 23 of 26 held-out issuers. **Retrieve combinations of exhibits** when the reader needs both a trend and exact values. Share performance pages carried both a line and a table 81.9% of the time, with each issuer given equal weight. DCF pages paired an ordinary table tag with a sensitivity tag 57.9% of the time. Those are observed conventions. Whether the pairing improves comprehension requires a reader test.

## Which pages should an analyst look up first?

Each percentage is the share of pages with that tag within an issuer, averaged over issuers with the question. Tags overlap. The final column proposes a design check for the source pages, based on the task a reader faces.

| Question | Issuers | Pages | Frequent tags | What to inspect |
|---|---:|---:|---|---|
| Public peers | 26 | 249 | Table 87.5%, bar 26.0%, line 21.4% | Compare definitions and periods in columns. For rank, align bars and label the median directly. |
| Past deals | 25 | 105 | Table 87.8%, bar 26.2% | Keep dates and consideration beside each multiple so the reader can filter outliers. |
| Discounted cash flow | 24 | 127 | Table 77.1%, sensitivity 73.0% | Trace cash flows into the grid. Check both axes, units and the selected case. |
| Offer terms | 21 | 83 | Table 74.2% | Keep each condition beside the amount or timing it qualifies. |
| Forecasts | 17 | 68 | Table 67.1%, bar 25.6%, stacked bar 15.0% | For mix changes, check that stacks add to totals and mark the first projected period. |
| Cost of capital | 15 | 62 | Table 96.9%, sensitivity 33.8% | Keep input sources and weights visible alongside the resulting rate. |
| Share performance | 14 | 40 | Line 96.4%, table 81.9% | Show the path and the horizon returns. Align dates and rebasing across both views. |
| Financial summary | 9 | 20 | Table 77.8%, stacked bar 25.9% | Separate levels from margins and preserve fiscal period labels. |
| Valuation summary | 9 | 18 | Table 94.4% | Inspect method assumptions before putting ranges on one axis. Explicit football field labels are excluded here. |
| Analyst price targets | 8 | 17 | Table 72.2%, bar 50.0% | Keep broker and date beside each estimate and identify stale research. |
| Ownership | 7 | 14 | Table 100%, pie or donut 57.1% | Separate economic and voting interests. Verify each denominator. |
| Premiums | 7 | 12 | Table 100% | Show each unaffected date, price and lookback beside the premium. |
| Market context | 3 | 19 | Bar 55.0%, table 50.0%, line 35.0% | Check geography and units. Too few issuers for a reliable default. |

**Longer books can change the apparent convention.** Counting every page equally puts public peer tables at 75.1% and analyst target bars at 70.6%. Equal issuer weights move those estimates to 87.5% and 50.0%. An issuer with one eligible page can then carry as much weight as one with dozens. Inspect both estimates when support is thin.

## Transfer test

The local EDGAR archive had 2,308 annotated JPEGs. SHA-256 deduplication removed 31 byte-identical repeats across books, retaining the first sorted path. A fixed list of subject labels selected 834 pages in 13 groups. Explicit form labels such as “football field” and “capitalization table” would give away the answer. Their exclusion also means the valuation summary row cannot estimate range usage across all valuation work.

For each holdout, remove every book with that issuer CIK, a proxy for a deal. Predict presence of each of 13 visual families independently. Average squared probability error over families and pages within each held-out issuer, then over issuers. Lower Brier loss is better.

| Training estimate | Mean loss |
|---|---:|
| All eligible questions combined, equal issuer weights | 0.04978 |
| Same question, equal page weights | 0.04182 |
| Same question, equal issuer weights | 0.04136 |

Both question estimates fell back to the first row when fewer than three other issuers had the question. This affected 19 market context pages. The issuer-weighted question estimate reduced loss by 16.9% versus the first row. Its advantage over pooling pages was small and held for 16 of 26 issuers.

This exploratory analysis uses existing slide types and chart tags from the same annotations. The vocabulary was inspected across the archive before grouping. Empty tag lists (58 pages) and wholly unmatched lists (5) contribute zeros. The script maps each tag to its first matching family, also counting explicit line overlays and volume bars on line charts. Sensitivity tables and grids share a family. Unlabeled marks, mixed graphics and varying annotation practices can bias rates. Nearby drafts and house templates may persist across issuers. The exercise measures annotation predictability given a subject label. It does not evaluate generated slides, prove design quality or contribute to historical blind results.

## Image audit of 20 source pages

I inspected four groups of four tagged pages plus four controls without a table tag. Each JPEG was checked against all four families. The counts below describe the selected pages only. The sample oversamples ranges, repeats issuers and was reviewed with the tags visible.

| Tag | Tagged pages | Visual check |
|---|---:|---|
| Ordinary table | 13 | 12 clear tables. One page used aligned percentage strips around a guidance chart. Count it only if a single row qualifies. |
| Line | 5 | All five had plotted series. Event rules and growth arrows on their own did not qualify. |
| Range | 4 | All four showed intervals. One was a small set of annotated spans under an offer price table. |
| Sensitivity | 6 | Four had conventional two-input grids. One was a tornado table with downside and upside cases. One was a sparse stepped scenario display. |

I saw no clear missing plotted series, interval graphic, two-input grid or separate ordinary table in the corresponding untagged pages. I excluded sensitivity-only tables from the ordinary table count. The four line or range examples drawn per group do not establish archive-wide recall.

**Check the shape before reusing a match.** The sensitivity rate cannot tell an analyst how often to use a two-input matrix. A tornado isolates the effect of changing one input at a time. A matrix shows combinations. A range tag can point to a supporting strip. Also verify the subject itself. Sample page 2 compares guidance revisions with consensus, despite its public peers label. Sample page 18 has peer logos above the bars despite no logo tag. Logo prevalence from these annotations is especially uncertain.

To replay on the same archive, use Python 3.13 and the census script's sorted JSON paths, first-image SHA-256 filter and question inclusion rule. Build `pool` as ordered pairs of path and `families(data["chart_types"])`. Draw without replacement across groups using one generator. Open each selected path with its extension changed to `.jpg`. Page numbers above are one-based draw positions.

```python
import random

rng = random.Random(20261221)
chosen = []
for tag in ["range", "sensitivity", "line", "table", None]:
    candidates = [path for path, tags in pool if path not in chosen
                  and (tag in tags if tag else "table" not in tags)]
    chosen.extend(rng.sample(candidates, 4))
```

## Reproduce locally

Run from the repository root with the existing public EDGAR archive.

```sh
python -m pytest -q tests/test_visual_census.py
python scripts/research_visual_census.py
```

The [script](../../scripts/research_visual_census.py) writes ignored `corpus/research/census/results.json` with both weighting schemes, joint rates with tables, unmatched labels and holdout scores. Inspect original pages under the [reference workflow](../reference-book.md) before adopting any design.
