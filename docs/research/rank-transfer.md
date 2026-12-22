# Why a valid range chart lost to a table

Exploratory replay, 22 December 2026. **In all 42 archived shortlists with a valuation range chart and a non-chart option, the ranges table ranked first.** There were 12 content versions in three archive groups. Two content versions, spanning nine winning frames, carried a footnote about bars or dashed lines into a page with neither. A visually valid page can still give incorrect reading instructions.

## Isolating the ranking stage

The [earlier audit](visual-choice-ceiling.md) covers all 478 frames in the Wave 5 AG best sweep. Here we isolate the 127 with both a chart and a non-chart alternative. We reran the 62 chart-below-first and 65 chart-first frames separately. For each replay the slide specifications, forms, scores and order matched the archived list. A wrapper recorded penalty terms from successful calls to `compose._try`. Every retained score recomputed at four decimal places.

The 127 frames cover 28 content versions, not 127 independent experiments. The archive labels include Soho (65), Surgery (23), Bumble (17), Lakeshore (9), Golden (9), Wave 2 G (3) and CoolCo (1). These are archive groups, with repeated styles, issuers and revisions. The observed proportions do not estimate banker preferences. Chart signatures count columns, bridges and valuation ranges. A non-chart may include other panels. The first pick for each range comparison was specifically a ranges table.

We ranked the same shortlisted candidates with each of seven soft penalties removed, alone and in every pair. We renormalized remaining weights, rounded to four decimal places and preserved existing order on ties. We did not change fit constraints, regenerate the shortlists or open frozen human keys. The original convention that selected a shortlist may limit which alternatives are visible.

| Penalties omitted | Range first / 42 | Columns first / 85 | Total chart first / 127 | Gains / losses vs original |
|---|---:|---:|---:|---:|
| None | 0 | 65 | 65 | 0 / 0 |
| Distance from house fill target | 8 | 53 | 61 | 11 / 15 |
| Left-right balance | 1 | 65 | 66 | 1 / 0 |
| Fill and balance | 12 | 61 | 73 | 13 / 5 |
| Empty horizontal band | 0 | 60 | 60 | 0 / 5 |
| Fill and band | 1 | 43 | 44 | 2 / 23 |

Single omissions produced 60–68 chart-first frames. Across the 21 pairs the extremes were 44 and 73. The table includes both extremes, selected after seeing results. Removing fill and balance together changed chart-first counts by 11 more than the sum of the isolated changes (73 − 61 − 66 + 65). The interaction is descriptive. Counts measure what the policy selects. A different selection is not evidence of a better answer.

The best available chart had lower measured fill than the best non-chart in 105 of 127 frames, with median paired difference −11.1 percentage points. In 66 the chart also had smaller minimum type, in seven larger, and in 54 the same. Median difference was −0.5 pt. The renderer's internal fill statistic differs from the raster occupancy measured on [North Pier](no-reference-cold-storage.md). Its penalty measures absolute distance from a house target. Lower raw fill can be closer to target.

## What to change first

1. When the task is to compare ranges against an offer, retain the offer caption, interval endpoints and whether the price lies inside, below or above each interval. Check that a table can answer that question as directly as the plot. When the question is an exact basis lookup, a schedule may be preferable.
2. Inspect text that describes a removed mark. The research audit now flags specific bar and line language in non-chart winners. We manually checked the two flagged content versions in the best sweep. The same warning appeared on nine frames in each of best+centre, best-balance and best-tables, eight in best-calib and zero in best-wide, ktoday and the eight-frame best-anchor run. These overlapping variants are not independent validation. The pattern can miss paraphrases and can flag a legitimate cross-page citation. It cannot confirm a mark's presence in a rendered export. Preserve the original wording separately and require contextual review before editing.
3. Leave production scoring alone. A change that promotes range charts may hide useful columns. Select for the reader's operation and use geometry to check legibility. Compare lookup accuracy and reading time on new cases before promoting the intervention.

## Reproduction

The local archive and replay outputs remain outside Git. From the repository root set `PYTHONPATH=src:scripts` and `FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf` on the research Mac. Run `python corpus/research/rank-transfer/replay.py` and `control.py` in the same directory from the root, saving stdout separately as rank.jsonl and control.jsonl. Then run `python scripts/rank_transfer.py corpus/research/rank-transfer/*.jsonl` and `python scripts/visual_choice_audit.py ../firm-memory-wave5-ag/sweep/*.jsonl`. To split by chart, filter rows to those with the requested signature in any pick before calling `analyze`. Each input row records content, family, frame, same (the reproduction check), and picks as [form, score, list of chart kinds, terms]. The public tests construct minimal inputs and cover duplicate frames, unmatched picks, score validation, changing the winner in both directions and review cues for stale notes.

## Related methods

Search on 22 December 2026 for “PPTAgent 2025 slide generation evaluation PPTEval” and “Saket task based effectiveness of basic visualizations value retrieval”. Selected two primary works because their methods separate questions this audit cannot settle. [PPTAgent, EMNLP 2025](https://aclanthology.org/2025.emnlp-main.728/) separates design, content and coherence but uses reference presentations. It is a comparison point for evaluation only. [Saket, Endert and Demiralp](https://arxiv.org/abs/1709.08546) compare visualization types by analytical task. We use that older study for experimental design only. Neither paper supplies current banker taste, and no literature benchmark was added to the scores.
