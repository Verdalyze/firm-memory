# Wave 3 O: what predicts the owner's layout choices?

Protocol (committed before any feature was compared with a label): `docs/research/protocols/O-human-predictors.md`.
Driver: `scripts/wave3_o.py`. Aggregates: `docs/research/wave3-o/screen.json`, `docs/research/wave3-o/opus.json`.
The individual labels, per-variant features and per-pair Opus replies stay outside the repository. Only aggregates are reported here.

**Short answer: nothing tested predicts the owner beyond chance at n = 33.** No objective feature survives
multiple-comparison correction. No Opus prompt does either. This means "not detected", not "no effect": the
study can only detect large effects.

## Material

- 33 unique board pairs (questions 1–38 minus 5 repeats), from 13 distinct contents. The 3 earlier one-at-a-time
  pairs (2 decisive, 1 tie) are not used, as pre-registered.
- **Disclosure: renderer drift.** `render_pptx.py` has changed since the wave 2 J build. Re-measuring the saved specs
  with today's code no longer reproduces the judged pages: 28 of the first 60 variants scored differently, and some
  now even fail a hard constraint. The features were therefore computed with the source the PNGs were built from
  (`git archive 14b6988 src`, plus today's `collide.py`). All 156 variants reproduce their recorded hand scores
  exactly. Any later study that re-measures wave 2 J specs must pin the same source.

## 1. Single-feature screen (48 features, 39 non-degenerate)

The test is leave-one-content-out sign prediction: the direction is learned on the other contents and predicts the
held-out content. The p-value is an exact one-sided binomial over predicted pairs, Holm-corrected over the 39 features.

| Feature | Human prefers | LOCO accuracy | 95% CI | p | Holm p |
|---|---|---|---|---|---|
| type_spread (largest / smallest body type − 1) | lower | 16/22 (0.73) | 0.50–0.89 | 0.026 | 1.0 |
| right_align (share of line ends on 3 common edges) | higher | 21/33 (0.64) | 0.45–0.80 | 0.081 | 1.0 |
| ro_inversions (visual vs logical panel order) | more inversions | 8/11 | 0.39–0.94 | 0.11 | 1.0 |
| chart_share | larger chart | 6/8 | 0.35–0.97 | 0.15 | 1.0 |
| dark ink share | higher | 20/33 (0.61) | 0.42–0.77 | 0.15 | 1.0 |
| ws_lr / ws_tb (ink imbalance) | higher | 20/33 each | 0.42–0.77 | 0.15 | 1.0 |
| compose hand score | — | 5/30 LOCO; 16/33 in-sample | — | 1.0 | 1.0 |

- 1 feature of 39 has an unadjusted p < 0.05; about 2 are expected by chance alone. No feature meets the decision
  rule.
- 9 features are degenerate, meaning they tie on more than 80% of pairs. They are `hole`, `margin_l`, `ws_vband`,
  `notes_share`, `title_len` and every collision count. Collisions are rare: only 5 pairs differ on them at all,
  and 4 of those 5 go to the layout with more text collisions.
- Features whose in-sample agreement is close to 50%, such as hand score, `band`, `gap`, `left_align` and
  `n_left_edges`, score far *below* 50% under leave-one-out. This is the known leave-one-out artefact for a null
  signal: dropping one content flips a near-even majority against that content. It does not mean the signal runs
  the other way.

## 2. Opus prompt variants (39 of 40 calls used)

The prompts ran on 19 pre-drawn pairs (seed 20261222), shown in the board's own A/B orientation.
`ib-deck-rules.json` did not exist when the calls started, so the banker prompt used the driver's fixed 8-rule list.

| Judge | Agreement with human (decisive) | 95% CI | p | Holm p |
|---|---|---|---|---|
| (a) strict banker persona + checkable rules | 12/17 (0.71) | 0.44–0.90 | 0.072 | 0.14 |
| (b) describe both layouts first, then choose | 12/19 (0.63) | 0.38–0.84 | 0.18 | 0.18 |
| wave 2 J Opus prompt, same pairs | 11/18 (0.61) | 0.36–0.83 | 0.24 | — |

- Describe-first made the same choice as the wave 2 J prompt on 18 of 18 pairs. It changes nothing.
- The banker prompt differs from wave 2 J on 3 of 17 pairs. It is right on 2 of them and wrong on 1
  (McNemar p = 1.0).
- The banker prompt produced 1 tie. One of its replies held two JSON objects and stayed unparseable after the
  single pre-registered retry.
- On this subset the old prompt does a little better than its 17/32 over all pairs. The subset happens to be
  slightly easier, so the banker gain is smaller than the raw numbers suggest.

## 3. Recommendation

- **Carry nothing into the ranker yet.** No objective signal and no prompt passed. Fitting a multi-feature model
  on 33 pairs would fit noise.
- Pre-register these as hypotheses for the next human set, one-sided, in this direction:
  - (1) lower `type_spread`: prefer one body size across the panels of a page. render_pptx's later "one body size
    per row" change already moves this way.
  - (2) the banker-rules prompt as the Opus judge.
- Test only those two, so the multiple-comparison cost stays small.
- Detecting 65% agreement with power 0.8 needs:
  - **69 decisive human pairs** for one pre-specified signal (exact one-sided binomial, alpha 0.05);
  - **166 pairs** to screen 39 features again with Holm correction.

  With the owner's ~35-pair sessions, that is two sessions for the two hypotheses above. A full re-screen is not
  realistic.
- Ask for ties on the board. Near-identical pairs are noise for every judge, and the one scorable repeat that
  disagreed points the same way.

## 4. Exploratory, added after the controller note (not pre-registered)

- **Rules file.** `docs/research/literature/ib-deck-rules.json` (24 rules) arrived after the Opus calls had run.
  The banker arm therefore used the driver's fallback list. Re-running the arm with the new file was not possible:
  39 of the 40-call budget had already been spent.
- **Pair-discriminative rules.** Of the 24 rules, only 3 can differ between two arrangements of the same content:
  - one type size per element type;
  - shapes on a grid;
  - consistent margins.

  The rest are deck-level (page numbers, legends, storyline) or content-level (titles, units, sources), and they
  are identical within a pair. "Same size for the same element type" is the literature version of `type_spread`,
  the screen's top unadjusted feature.
- **Checklist arm (model-free).** The variant that wins more of those 3 checks is predicted; equal wins abstain.
  Result: **10/19 decisive (0.53, CI 0.29–0.76, p = 0.50), chance.** `type_spread` alone did better (16/22, see
  section 1); adding the grid and margin checks dilutes it.
- **Flip rate under order swaps.** Not measured: no budget remained. Wave 2 J's 10 swapped repeats remain the only
  Opus flip-rate evidence on these variants.
- **Same-element pairs.** The literature reports model judges are weakest on same-element, different-arrangement
  pairs (kappa 0.11–0.20). Every pair here is of that kind, which is consistent with the near-chance Opus agreement
  above.
