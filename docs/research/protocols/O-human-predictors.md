# O-human-predictors: pre-registration (written and committed before any feature is compared with a human label)

Wave 3, workstream O. Question: does any objective, model-free property of a compose.py layout, or a differently
prompted Opus judge, predict which of two layouts the owner (who knows what investment bankers expect) picked on
the blind rating board? Driver: `scripts/wave3_o.py`. Results: `docs/research/2026-12-23-wave3-o-predictors.md`.

## Material

- Labels: the rating board's answers, questions 1 to 38. Non-repeat questions are the **unique pairs** (33). The 5
  repeat questions are used only for the consistency count already reported in wave 2 J. The 3 earlier one-at-a-time
  pairs are not in the screen (one is a tie, and they were shown in a different format); they are listed apart.
- Labels are private: they are read from disk outside the repository. Only aggregates are written to the repo.
- Variants: the wave 2 J variant manifest (`docs/research/wave2-j/variants.json`), specs and PNGs as judged.

## Features (per variant; the pairwise feature is the A minus B difference)

All are computed from the spec (re-rendered with `compose.measure`, which is deterministic) and from the judged PNG.

1. compose score terms: `hole`, `fill`, `band`, `ragged`, `grid`, `balance`, `split`, `filled`, and the hand
   `score` (the 7 weighted terms combined).
2. rank.py geometry: `band_rel`, `width_balance`, `depth_balance`, `stretch`, `type_spread`, `chart_share`.
3. fidelity.py PNG features: `ink`, `dark`, `gap` (tallest empty row run inside the inked area = largest empty
   horizontal band), `bands`, `lower`, `rules_body`, `margin_l`, `margin_r`, `line_h`, `chroma`, `left_align`,
   `right_align`.
4. fidelity.py distances as typicality: `style_typ` and `layout_typ`, the median `style_distance` /
   `layout_distance` from the variant to every variant of other contents in the same frame (page size and house
   style). There is no real bank page for most frames, so peers stand in for the house reference.
5. collide.py on the rendered slide XML: `coll_total`, `coll_line`, `coll_text`, `coll_fill`.
6. Whitespace from the PNG: `ws_vband` (widest empty column run inside the inked area, fraction of width),
   `ws_lr` and `ws_tb` (|left - right| and |top - bottom| ink share about the inked area's centre lines).
7. Alignment: `n_left_edges` and `n_right_edges`, distinct left / right edges of body blocks (table frames, the chart
   block, the bullets block, panel titles), rounded to 1% of slide width.
8. Reading order: `ro_inversions` (pairs of panels whose visual Z order, top then left with tops within 2% of height
   treated as one line, disagrees with the spec's logical order: main panels, then side, then below), `n_rows`
   (distinct block top lines) and `max_per_row` (most blocks beside each other).
9. Area shares: `chart_share` (above), `table_share` (table frames' area over the content box), `notes_share`
   (bullets block over the content box).
10. Text density: `chars_per_area` (content characters over the union of block area, as a share of the slide).
11. Type size: `mean_pt` and `min_pt` over body text runs.
12. `n_panels` and `title_len` (title characters). Content is identical within a pair, so these are expected to
    tie on most pairs; they are kept and reported as degenerate rather than dropped after the fact.

## Test

- Primary: **leave-one-content-out pairwise accuracy** per feature. A content is one source slide (the `content`
  field; sets of the same content in other frames share it). For each held-out content, the direction (does the
  human pick the lower or the higher value?) is the majority sign over the other contents' non-tied pairs; that
  direction predicts the held-out pairs. A pair whose feature difference is within 1e-6 (relative to the feature's
  spread) is a tie: no prediction. A training majority of zero predicts nothing.
- Accuracy is reported over predicted pairs, with coverage (predicted / 33) and an exact Clopper-Pearson 95% interval.
- p-value: exact one-sided binomial test of the correct count against 0.5 over predicted pairs.
- Also reported, descriptive only: in-sample sign agreement (no direction learning) and how many folds keep the
  majority direction.

## Multiple comparisons

Holm-Bonferroni over every non-degenerate feature (a feature is degenerate if it ties on more than 80% of pairs),
family-wise alpha 0.05.

## Decision rule

- A feature is a **candidate ranker signal** only if its Holm-adjusted p < 0.05, coverage >= 60%, and the learned
  direction is the same in at least 90% of folds. Anything else is "not detected at this n", never "no effect".
- With 33 pairs, even an unadjusted p < 0.05 on one feature among ~45 is expected by chance about twice; such
  features are listed as hypotheses for the next human set, not carried into the ranker.
- No multi-feature model is fitted: with 33 pairs it would be fitted to noise.

## Opus prompt variants (budget 40 calls, `claude-opus-5-5` through `firm_memory.llm.ask`)

- Pairs: 19 of the 33 unique pairs, drawn by `random.Random(20261222).sample` over the unique pairs sorted by
  question number, shown in the board's own A/B orientation. Both prompts run on the same 19 pairs (38 calls); the
  2 spare calls retry an errored or unparseable reply, once each, in plan order.
- (a) **banker**: a strict senior-banker persona plus checkable IB layout rules, taken from
  `docs/research/literature/ib-deck-rules.json` if it exists when the calls start, otherwise a fixed short rule list
  written in the driver before any call. The same question as wave 2 J (fewer edits before a top-bank board book).
- (b) **describe-first**: the wave 2 J question, but the reply must first describe each layout (blocks, positions,
  widths, empty space, alignment) and only then choose.
- Ties are allowed and are abstentions. Metric: agreement with the human over decisive replies, exact one-sided
  binomial against 0.5, Holm over the two prompts. The wave 2 J Opus agreement on the same 19 pairs is reported
  beside it (exact McNemar, descriptive).
- A prompt "becomes predictive" only if its Holm-adjusted p < 0.05. Given 19 pairs that needs about 14/19 or better.

## Power

The number of human pairs needed to detect 65% agreement with power 0.8 is computed by exact binomial (one-sided
alpha 0.05, and again at a Holm-like alpha of 0.05 / number of features screened).
