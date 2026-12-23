# R05 • What survives a second look?

The initial gate passed. The expanded repeat test barely passed. Neither justifies letting a model choose for an analyst. This is an OpenAI replay on historical J material. No Claude calls, private owner votes or prior individual model votes were used.

## Evidence

[Original plan](R05.md) c6ea6e9 and [exploratory extension](R05-reversal.md) c019a51. The coordinator had prior aggregate results. Six separate reviewer contexts received anonymous images in ascending order, the layout question, and the requested response fields. The reviewers saw no prior verdicts. All 78 original slots and all 68 additional slots returned valid records. Each pair uses a single arrangement comparison in a frame. The 68 unique pairs represent 17 contents and eight families. Several frames and reviewer decisions are correlated. The initial ten reversals represent just ten pairs.

| Check | Observed |
|---|---|
| Original 68 | 45 left, 22 right, 1 tie |
| Interleaved swapped controls | 10/10 same decisive winner, 5 within and 5 across reviewer batches |
| All 68 reversed in fresh contexts | 56/68 same decisive winner (82.4%), 10 switches, 2 single ties |
| Stable choices by second batch | 21/23, 18/23, 17/22 |
| Selected left regardless of arrangement | 8 pairs |
| Selected right regardless of arrangement | 2 pairs |
| Same slide judged acceptable as delivered | 53/136 accepted twice, 58 rejected twice, 25 changed |

The first test cleared 8/10. The extension cleared 80% by one pair above the minimum of 55. A single orientation is adequate only for provisional internal triage on this sample. Reviewers, order and orientation changed together. Neither systematic position bias nor human agreement is identified. No trustworthy inference about another bank follows. Individual judgments were sent for separate aggregate assessment in local handoff codex-044. The outcome of that comparison is pending.

## Why the failures matter

In the disputed valuation summary at original display index 50, one reviewer prioritized breathing room for the implied metrics, another the chart's alignment with the price columns. Both identified the subtitle's proximity to the rule. An objective spacing fix can survive a disagreement over composition. In pair ID 46, one reviewer saw better spacing and one saw equivalent alternatives. Avoid forcing a firm preference from a near tie.

An exploratory visual-distance diagnostic compared normalized absolute tile ink differences at 40 by 30 resolution. Both halves split at the median had 28/34 stable decisions. The mean difference within five families with representation on both sides was +2.06 percentage points for the larger changes. Alternative grids 20 by 15 and 80 by 60 each yielded 27/34 and 29/34. The sign varied by family. Do not use visual distance alone to decide which candidates require a person.

The local review PDF shows all 12 disagreements, restoring the first orientation and labeling each choice accordingly. These are historical variants, not newly generated recommendations. Individual labels remain outside Git.

## Replay

Run scripts/r05_prepare.py with the sibling archive, then scripts/r05_score.py with saved a/b/c JSONL. Run scripts/r05_reverse.py, scripts/r05_stability.py and scripts/r05_distance.py using the saved second batch. The preparation and distance scripts need Pillow. All outputs reside under corpus/research/r05. Replaying stored judgments is deterministic. Fresh reviewers may differ. No model selection or layout weight changes were made.

## Literature and scope

On 22 December 2026 Firecrawl paper search returned eight records per query since January 2024. Queries were “multimodal judges position bias pairwise evaluation vision language preference human alignment presentation slides”, “slide generation benchmark presentation design human evaluation PPTBench layout”, “personalized preference visual design user alignment aesthetics pairwise ranking” and “function calling structured JSON schema real world large language model constrained decoding benchmark JSONSchemaBench BFCL”. These 32 results may overlap. We read targeted full-text passages for four papers. Selected for direct methodological relevance to review, personalization, slide checks and interface validation. Excluded unrelated image generation, biology and architecture papers. No confidential examples were used in queries. Treat arXiv versions as preprints.

* [Evaluating Human-LLM Alignment on Visualization Preference](https://arxiv.org/abs/2611.06272) distinguishes several human perceptual dimensions. A deterministic choice can obscure disagreement. For the next pilot collect readability and preference separately.
* [Whose Taste Is It Anyway?](https://arxiv.org/abs/2612.05377) uses grouped splits that keep related assets together. Keep revisions of a transaction in the same split. Evaluate personalization on another deal by the same reviewer.
* [PresentBench](https://arxiv.org/abs/2603.07244) uses instance-specific binary checklists. Require the chart's own source, unit, date and footnote checks before asking which option looks better.
* [JSONSchemaBench](https://arxiv.org/abs/2501.10868) distinguishes valid inputs wrongly rejected from invalid ones accepted. The local brief test uses this distinction on transport cases. It does not benchmark constrained decoding.

These studies inform test design. None establishes which slide an M&A banker will accept.

## Follow-up received 23 December 2026

The pending comparison above is resolved. The independent custodian reported agreement with the owner on **21 of 32** overlapping decisive choices (one-sided p = 0.055, local handoff 034). Agreement with another model was 54/66 on a different denominator. Consistency after swapping sides does not establish personal preference. [R06](R06-results.md) did not reproduce the owner result. No individual ratings were imported.
