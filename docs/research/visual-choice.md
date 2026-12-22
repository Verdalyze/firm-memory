# Which question does a slide answer?

Exploratory DSG study, 22 December 2026. The owner rejected the repeated tables, boxes and familiar italic styling. See [recent UI discussion](ui-sentiment.md), [finance comments](finance-visual-feedback.md), [six pinned GitHub sources](ui-repositories.md) and [independent replication handoff](visual-choice-handoff.md). The discussions contain disagreement. Their frequency in a complaint-oriented sample cannot estimate prevalence.

## Transfer from interface design

The [Financial Times visual vocabulary](https://github.com/Financial-Times/chart-doctor/blob/main/visual-vocabulary/README.md) organizes visuals by relationship. Use that principle before retrieving layouts. The [July 2026 Design Theater preprint](https://arxiv.org/abs/2607.22928) checks stated reasoning against implementations across 120 generated interfaces. We adopted the distinction by inspecting rendered outcomes separately from generator intent. Neither source tests banker preferences. Supplemental queries were “2026 AI generated websites visual homogenization design empirical study typography”, “italic serif AI slop design websites 2026 typography reddit” and “site:github.com Financial Times visual vocabulary”. We used the primary paper and newsroom repository and excluded marketing summaries.

The current public layout lookup in src/firm_memory/layout_examples.py indexes by role and canvas. Filtering for peer_table and wide returns R01, a single schedule. That route starts after the choice of representation. The folio was authored separately, so this observation does not establish what caused its design. In the folio 17 of 19 interior pages include an HTML table. Counting SVG elements also misleads. The old peer comparison has seven, all rendering variations of the same two-point comparison.

### Proposed agent instruction for the next experiment

1. Identify one decision a reader can make and one exact lookup they must retain. Name the focal entity, denominator, unit, time basis and comparator. Reject unsupported data.
2. Draft two materially different ways to answer the decision. For example, peer rank by multiple and position against enterprise value address different questions. Recoloring one plot does not create a second hypothesis.
3. Hide the chart. Record what comparison became harder. Hide the schedule. Record what exact value was lost. Remove redundant pieces or restore the lookup at the point of use. Use a schedule alone where exact lookups dominate.
4. Keep the firm frame consistent. Compare body structures across unrelated page roles. A static header should survive that check. The same exhibit should survive when the analyst needs a like-for-like comparison across periods.
5. Validate rendered labels, not just the declared layout. Keep house exceptions. Record errors, arithmetic required, readability and preference separately.

## What changed in the test

The same [reviewed folio](solo20-review.md) was re-rendered, with pixel digests matching all 20 original PDF pages under PyMuPDF. The CSS experiment crossed decorative slant on the cover and running dates with subordinate row slant. The controls were independently rendered. Text after whitespace normalization stayed identical throughout.

| Treatment | Pages with changed pixels | Italic PDF spans |
|---|---:|---:|
| Neither removed | 0 | 83 |
| Remove cover and footer italics | 20 | 63 |
| Remove financial row italics | 9 | 20 |
| Remove both | 20 | 0 |

The exhibit-only arm preserves typography. Only 6, 11 and 17 changed. The combined viewing sample also removes slant and changes body-page headings to upright Arial bold. The latter is an additional intervention, so do not attribute its appearance to slant alone. Use the typography pairs to isolate that question.

| Page | Revised comparison | What to verify |
|---|---|---|
| 6 | Each acquisition's depreciation and interest against 100% of its EBITDA | GradeEight interest exceeds EBIT. Five potential deals reduce coverage from 1.11× to 1.06× on the stated borrowing assumption. The five-target values are residuals. |
| 11 | Enterprise value on a log scale against 2026 multiples with two DSG observations and the peer median | At constant enterprise value the switch from management to consensus moves DSG above WESCO. Size alone does not establish valuation. |
| 17 | Split of cash uses, advisory cost discrepancy and equity draws against the funding balance | A $75m draw leaves $309m before DSG cash. The $2.326m gap between disclosures remains unresolved. Do not add it to total uses. |

The first attempt still left a table on every previously tabular page. The second removed the expense grid from 17 and showed both fee disclosures at one scale. The full revision still has tables on 16 interior pages. A clipped Global Industrial label in development exposed a gap in the text-collision check. Checking rendered SVG text bounds separately caught a class of problem that PDF text counts alone cannot exclude.

## Independent reading pilot

Two fresh OpenAI readers each saw one condition at 870 pixels wide with no key and no access to the other condition. Each received the same eight prompts. Both recovered GradeEight, the coverage change, nearest peer by enterprise value, WESCO crossing, mean forward multiple, residual funding, fee discrepancy and advisory share correctly to displayed precision. The redesigned page supplied a direct answer for the coverage change, nearest peer, crossing and residual funding. The original reader used comparisons, inference or arithmetic on those four. The alternative lost a direct 15.8× peer mean, which the reader recalculated as 15.83×. Both calculated the advisory share. These classifications are self-reported. The redesign also changed prose, so the effect of graphics alone is unknown. No timing, human preference score or causal claim. We restored the mean and added the 57.0% share after the pilot. Those edits have render checks only.

## Local replay

In ignored corpus/research/folio, run python3 study.py type, then python3 study.py exhibit. Run verify.py and check2.py with PyMuPDF and checkmarks.py with Playwright and local Chrome. The pilot alternative is preserved in pilot/exhibit.pdf. The original book, proxy, scripts and outputs remain local. This is a design study and has no production default changes.
