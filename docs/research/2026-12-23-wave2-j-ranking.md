# Wave 2, workstream J: can a learned ranker pick the better compose layout?

23 December 2026. Protocol: `docs/research/protocols/J-ranker.md`, committed (6890491) before any judgment.
Code: `src/firm_memory/rank.py` (features, stdlib logistic regression, leave-one-family-out analysis),
`scripts/wave2_j.py` (build, pairs, judge, fit). Data: `docs/research/wave2-j/` (variants, frozen pair plan, 78
judgments with reasons, analysis). Renders: `<workspace>/firm-memory-wave2-j/`.
78 judge calls (`claude-opus-5-5`, `llm.ask`) out of 80. No generator calls. No set-R output. Bank names in the
content replaced with "the Advisor"; no logos.

## Verdict

**The fitted ranker is worse than compose's hand weights on held-out families, and worse than chance. It is not
shipped.** The hand weights, which earlier looked like chance at picking winners, do rank above chance on this
larger sample: 64% held-out, p = 0.014.

| held-out (leave one family out), 67 decisive pairs | pooled | family mean | worst family (n >= 3) |
|---|---|---|---|
| chance | 0.50 | 0.50 | 0.50 |
| compose hand weights | **0.64** | **0.69** | 0.43 (surgery) |
| ranker, pre-registered (11 features) | 0.36 | 0.39 | 0.21 (soho) |
| ranker + readability (13 features, pre-registered secondary) | 0.48 | 0.63 | 0.14 (bumble) |

McNemar test, ranker against hand: the ranker is right where hand is wrong on 3 pairs, and the reverse holds on 22.
The secondary model gives 8 against 19. No part of the decision rule is met. In sample the ranker reaches only
0.66, against 0.64 for hand. The features cannot separate the judge's preferences much better than the hand sum, and
the weights they learn come out family-specific. Five of the 11 weights keep the same sign in only 5 of the 8 folds.

## Material

- 156 strict-valid variants, 68 sets, 17 distinct contents, 8 filing families (soho 19 sets, surgery 14,
  5and2 11, golden 9, bumble 7, lakeshore 5, ulysses 2, coolco 1). A set is one content in one frame: page shape
  (1056x816 or 1600x900) times house style (default, MS, GS, Citi, JPM). **The ">= 30 content sets" target is met
  only by frames, not by distinct content.** Strict validity is the bottleneck. Of 39 full contents, only 15 gave
  2 or more strict variants in any frame. No full page from Select Medical (GS5, GS6) did, nor did the full Citi14.
  Two hand subsets of dense pages (CITI14.a and EV-PREC-v2.a) were screened for yield and added, so ulysses and
  coolco come only from those subsets. Swarm C's v1 specs and most football fields never pass strict.
- Pairs: one random pair per set, with sides at random (68). Then 10 of those were shown again with sides swapped.

## Judge

- **Self-consistency: 10 of 10** swapped repeats chose the same variant. Ties: 1 of 78 (abstention allowed).
  Position: A 45, B 32 (two-sided p = 0.17).
- Absolute rejection, scored separately: the judge would accept as-is only 31 of 136 variant views (23%). The hand
  score separates accepted from rejected variants with an AUC of 0.69.
- The reasons are concrete and repeat. Give the wide build table the full width, with no wrapped labels. Set the
  two small tables side by side below it. Do not stretch a sparse bridge across the page. Use one type size.

## Which features matter

Weights fitted on all families are standardised; a positive weight means preferred. The largest weights are
balance (-1.0), fill (+0.9), width_balance (-0.7), split (-0.5) and ragged (+0.5). Stretch comes out +0.3, the
wrong way round. On its own, "lower stretch wins" is right on only 34% of pairs. The cause is in the feature:
|log(slot / natural)| counts a squeezed table and a stretched table alike. The judge punishes squeezed tables with
wrapped labels, but accepts a full-width lead table that is a little stretched. Of the readability features,
type_spread (-1.2) has a stable sign in 8 of 8 folds and chart_share in 7 of 8. On held-out families they help the
ranker (0.36 to 0.48), but not to the hand weights' level.

## Exploratory (after seeing the data; not pre-registered, not a held-out result)

- One rule explains most preferences: **the lead block runs full width in the first row** (compose families
  `rows1…`). It wins 72% of decisive pairs (5and2 100%, lakeshore 90%, golden 88%, surgery 68%, soho 61%) and needs
  no fitting. Taken first, with the hand score as tie-break, it reaches 73%. rows12 beat rows21 in 29 of their 31 decisive
  meetings. This is a candidate pre-registered feature for a next round (a
  signed squeeze term is the other), not a finding.
- Football fields (controller note after wave2-g): chart+strip against chart+table-below split **7 to 6**. On the
  bumble frames this judge does not prefer the strip over the table under the chart. The wave2-g observation is not
  replicated here, and chart_share did not rank bumble's held-out pairs (0.14). Fidelity style % was not a feature.
  These frames are synthetic, so most sets have no real page to measure it against.

## Limits

- One model family as judge, so its taste is correlated with the generator's taste. The labels are not human.
- Sets share content across frames. Pairs within a family are not independent, and the families are unequal
  (coolco 1 pair, ulysses 2).
- Compose's picks are diverse by design. Many pairs pit layout families against each other rather than near
  neighbours, so this tests "which skeleton", not fine placement.

## Reproduce

```
env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave2_j.py build OUT   # ~9 min, LibreOffice PNGs
env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave2_j.py pairs OUT
env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave2_j.py judge OUT   # 78 Opus calls
env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave2_j.py fit OUT
```
The first build wrote only the last spec of each set. `respec` rewrote the specs: compose is deterministic, and
`fit` asserts that every regenerated variant's features equal those stored at judging time.

## Human calibration (added 22 Dec, after the analysis above)

The owner, who knows what investment bankers expect, rated a blind subset on a local rating board: pages renamed, sides shuffled, no model verdicts shown. That gave 33 unique pairs plus 5 swapped repeats, 2 of which can be scored. The individual labels are judgement data, kept outside the repository; only aggregates are reported here.

| Comparison | Agreement | Chance test |
|---|---|---|
| Human vs Opus judge, all pairs | 17/32 (0.53) | p = 0.43 |
| Human vs Opus, pairs with different arrangements | 15/29 | about chance |
| Human vs compose hand weights | 16/33 (0.48) | p = 0.64 |
| Full-width lead table preferred by the human | 8/17 | the Opus rule (72%) does not hold |
| Human repeat consistency | 1 of 2 scorable repeats | too few to judge |

Earlier, on two clear-cut pairs shown one at a time, the human agreed with Opus 2/2. On a third pair, which differed only in width split, the human called a tie where Opus had a preference.

**Reading**
- On the variants compose produces today, the Opus judge does not predict this human's choices.
- The "full-width lead table" rule found above is an Opus preference, not a confirmed banker one.
- Many pairs may simply be too close to call. The human used no ties on the board and was inconsistent on one of two repeats, which points the same way.

**Consequences**
- No model judge is used as a ranking label until it agrees with human ratings on clearly different pairs.
- Variant generation should aim for *clearly different* compositions. Near-identical pairs are noise to both judges.
- Human rating sets should be about 30 pairs.
