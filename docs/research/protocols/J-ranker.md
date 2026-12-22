# J-ranker: pre-registration (written and committed before any judgment is collected)

Workstream J, wave 2. Question: can a transparent pairwise ranker, fitted on blind judgments, pick the better of
two strict-valid compose.py layouts of the same content better than compose's hand weights, on filing families it
has never seen? Code: `src/firm_memory/rank.py`, driver `scripts/wave2_j.py`.

## Material

- Content: the Soho decks (three native deck specs, morgan-stanley house), the swarm D hand oracles (MS9, MS19,
  MS18, GS6, GS5, CITI14), swarm C's 24 generated set-A specs, and two hand subsets of dense pages
  (CITI14.a = DCF build + firm-value bridge; EV-PREC-v2.a = precedents table + selection criteria). The subsets were
  chosen after a dry run showed the full pages have no strict-valid layout; this is disclosed, not hidden. No set-R
  output is used. Every real bank's name in the text is replaced with "the Advisor" before rendering; no logos.
- A **set** is one content rendered in one frame (page shape 1056x816 or 1600x900, times house style default /
  morgan-stanley / goldman-sachs / citi / jp-morgan). Within a set only the arrangement differs.
- Variants: `compose(k=4)` with the STRICT limits, default slack 0.15; if fewer than 2 are picked, slack 0.5 (still
  strict-valid only). Sets with fewer than 2 strict-valid picks are dropped.
- **Filing families** (siblings of a task, and different tasks on the same filing, share a family): soho, surgery
  (Centerview and Moelis DCFs), 5and2, bumble (Goldman and Morgan Stanley fields), lakeshore, golden, ulysses,
  coolco, selectmedical. The dry run found strict-valid sets in 8 of these (all but selectmedical): about 68 sets
  from 17 distinct contents. Exact counts are in the results doc. The task's ">= 30 content sets" is met by sets,
  not by distinct contents; both numbers are reported.

## Judgments

- Judge: `claude-opus-5-5` through `firm_memory.llm.ask` (Read tool only, in a fresh temp folder holding only
  `A.png` and `B.png`). Hard budget 80 calls. No generator calls.
- Plan (frozen in `pairs.json` by seed 20261223 before the first call): one random pair per set, left/right at
  random; then 10 of those pairs again with sides swapped, interleaved at random. About 78 calls; the remaining
  calls retry errored or unparseable replies, once each, in plan order.
- Prompt (verbatim in `scripts/wave2_j.py`): which layout needs fewer edits before it would fit a top-bank board
  book? A, B or tie, plus one reason; and, per variant, would a senior banker accept it as-is (absolute).
- Ties are allowed and are abstentions: they are left out of training and of accuracy, and counted.

## Features and model

- Per variant: compose's seven score terms (hole, fill, band, ragged, grid, balance, split) plus four geometric
  features: band_rel (tallest empty band / filled share), width_balance (largest gap between a block's share of its
  row's width and its share of that row's text), depth_balance (table row-pitch spread, max/min - 1), stretch
  (largest |log(table slot width / natural width)|).
- Model: Bradley-Terry logistic regression on standardised feature differences, no intercept, both orientations of
  every decisive pair, L2 = 1.0 (fixed, not tuned), stdlib gradient descent.

- **Secondary model (pre-registered, added on a controller note before any judgment):** the same model with two
  readability features added: type_spread (largest / smallest body type size - 1) and chart_share (football-field
  block's share of the block area). It is reported beside the primary model under the same split and the same
  decision rule, but only the primary model can be shipped from this study. Fidelity style % is not a feature:
  most sets have no real page at their frame to measure against (frames are synthetic), so it cannot be computed
  uniformly; wave2-g found ranking by it picked the wrong football-field variant.

## Split and metric

- **Leave-one-family-out**: for each family, fit on the decisive unique pairs of all other families, predict that
  family's pairs. Repeats never enter training or accuracy.
- Primary metric: held-out pairwise accuracy over all decisive unique pairs (pooled).
- Baselines on the same pairs: compose's hand weights (higher `score` wins; an exact tie counts 0.5) and chance (0.5).
- Also reported: mean accuracy over families and the worst family (over families with at least 3 decisive pairs),
  McNemar exact test ranker vs hand, binomial tests vs chance, fitted weights on all families and how many folds keep
  each weight's sign.
- Absolute rejection, scored separately: share of variants the judge would accept as-is, and the AUC of compose's
  hand score for acceptance.
- Judge consistency: on the 10 swapped repeats, the share where the same variant (or tie) is chosen both times;
  position bias: A / B / tie counts over all calls.

## Decision rule

The ranker may become compose's default only if all hold on held-out families: pooled accuracy at least 5 points
above the hand weights, McNemar one-sided exact p < 0.05, family-mean accuracy above the hand weights', and worst
family no lower than the hand weights' worst. Otherwise it is reported and not shipped. If the judge agrees with
itself on fewer than 7 of 10 swapped repeats, the labels are too noisy to support any ranking claim and the report
says so first.

## Frozen at commit

Build done before this commit (no judgments): 156 strict-valid variants, 68 sets, 17 distinct contents, 8 families
(soho 19 sets, surgery 14, 5and2 11, golden 9, bumble 7, lakeshore 5, ulysses 2, coolco 1). `pairs.json`: 78 calls
(68 unique pairs + 10 swapped repeats), in `<workspace>/firm-memory-wave2-j/`.
