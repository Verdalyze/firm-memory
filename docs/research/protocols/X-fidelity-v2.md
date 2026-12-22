# X-fidelity-v2: a style score that does not reward shrunken pages or penalise correct typefaces (wave 4 X)

Registered 23 December 2026 on branch `wave4-x`, before any v2 code was written and before any control below was
run under either version. Driver: `scripts/wave4_x_fidelity.py`. Outputs:
`<workspace>/firm-memory-wave4-x/`. No model calls.

## Question

Swarm E's style % (`fidelity.style_distance`, `set_distance`, `progress`) separates templates well (same filing vs
cross-bank AUC 0.91), but two later waves found it points the wrong way on our own renders:

- wave 4 Q: shrunken, under-filled renders of two Centerview pages scored 106% and 113%, above the real pages (80%,
  70%); the page-filling renders scored 55% and 52%. Q traced it to `line_h` and the foot-rule terms.
- wave 3 N: a better-matched typeface lowered CITI14 from 69.5 to 62.2 (MQ-FF 108 to 82), through `line_h`.

Can a v2 score keep the discrimination and fix both defects, as measured by controls fixed in advance?

## Data

- **Pool:** swarm E's pool, rebuilt by `fidelity_validate.pool` on the main checkout's corpus (6 banks with 3+
  non-cover pages in each of 2+ filings; 120 pages expected). If the pool differs from E's, that is reported.
- **Split:** pool pages are split per bank by `random.Random(20261223)` into dev (half, rounded down) and test.
  Design work looks at dev controls and at the AUC on dev-page pairs only. The test half is run once, after v2 is
  frozen in a commit.
- **Control frame:** each control page is scored against its own template (the bank's other pages in its filing,
  `template_pages`, up to 16, the page itself left out), with E's floor (`floor_set`: 60 pool pages of other banks)
  and the version's own label-free scale (pool IQR / 1.35, floored at default / 3, as `robust_scale`). Score =
  `progress` in % of floor→ceiling. Δ = control − original, in points.
- **Typeface pairs:** a rendered `.pptx` of a page from a bank whose measured face is not Arial (wave 3 N:
  Centerview Gill Sans → drawn in Cabin, Kroll Nunito Sans, Macquarie → Lato, Citi → Work Sans), exported through
  LibreOffice twice with only the `<a:latin typeface>` changed (Arial vs the measured face's drawn substitute) and the
  render-substitute property cleared. Every box, size and break position is the same pptx; only the face changes.
  Sources: every such `.pptx` in the wave 2 G, wave 3 L, wave 4 Q and wave 4 T output folders, plus wave 3 N's four
  before/after pairs (CITI14, CV-FF, MQ-FF, KR-PREC; N refitted those, so they are reported apart). Each is scored
  against the same references its wave scored it against. **Dev pairs:** wave 3 N and wave 4 Q. **Test pairs:**
  wave 2 G, wave 3 L, wave 4 T.

## Controls (constructed on the 800 px page used by `features`)

Body region: from the heading bottom (`fidelity._heading`; 0.18 H if none) + 0.01 H down to 0.85 H, across the inked
width (`measure` bbox left to right). This is the frame a renderer fills; the title and the notes/footer stay put.

- **(a) shrink:** the body region's pixels scaled to 70% in both axes (area average), placed at the region's top-left
  corner; the rest of the region white. (a2, reported, not required: the whole inked bbox scaled to 70% at its
  top-left.)
- **(b) typeface:** the pairs above, Δ = measured face − Arial.
- **(c) empty band:** a white band 0.25 H tall centred on the body region's middle (clipped to the region).
- **(d) density:** in the body region, every second run of inked rows (row runs on the full inked width) painted
  white. The ink ratio achieved is reported.
- E's controls, kept: greyscale, rotated palette, title band −4%, body jitter, 1600 px resample.

## Requirements (all on the test half; v2 is accepted only if every one holds)

1. **Discrimination:** same filing vs cross-bank page-pair AUC ≥ **0.85**, on the full pool.
2. **(a) shrink:** v2 scores the shrunk page lower than the original on ≥ 90% of test pages, and beats v1: a larger
   share lower than v1's, or, if both are 100%, a more negative median Δ.
3. **(b) typeface:** v2 |Δ| ≤ **10 points** on ≥ 90% of test pairs and median |Δ| ≤ **5 points**, and v2's median
   |Δ| is smaller than v1's.
4. **(c) empty band:** as (a): lower on ≥ 90%, and beats v1 the same way.
5. **(d) density:** as (a): lower on ≥ 90%, and beats v1 the same way.
6. **Kept controls:** greyscale and rotated palette median Δ ≤ −20 under v2; 1600 px |median Δ| ≤ 5.

Secondary (reported, no threshold): same bank other filing vs cross-bank AUC (v1 0.69), top-1 bank identification,
per-feature AUCs, (a2), title −4% and jitter, real target pages' own scores.

If v2 fails a requirement, it is reported as failed; the rule is not changed after the data exists.

## v2 design space (fixed now)

v2 is the v1 mean of bounded terms with these changes allowed, chosen on dev only:
- drop `line_h` (face-dependent ink-run height);
- redefine or drop the foot-rule terms (`foot_rule`, `rules_foot`), e.g. a narrower footer zone or rules with no
  body text below;
- add fill terms, each |Δ| / pool spread capped at 3 spreads like the others: tallest empty band (`gap`), dark share
  (`dark`), ink share, content bottom, share of body row bins with ink.

All terms equal weight; spreads label-free; nothing is fitted to bank labels. The smallest set that passes every
requirement on dev is frozen (commit) before the test half and the recomputation run.

## Recomputation under v2 (after the freeze)

Each wave's own references, floor and pages, v1 recomputed beside v2 (v1 must reproduce the published numbers; any
mismatch is reported):
- wave 2 G: variants and real targets; the ranking claim (CV-FF and MO-FF top picks are the rejected pages) and
  LE-DCF's 114% over its real page's 103%.
- wave 3 K: report whether any K headline rests on style % (K's measure is layout difference); recompute if so.
- wave 3 L: variant median (63) and the LE-FF 4.6% call.
- wave 4 Q: before/after/real style % on the 13 measured pages, rule 4, and the CV-COMPS / CV-PREC table.
  **In-sample:** Q's pages are dev data for v2's design.
- wave 4 T: valid-only medians per arm, the paired bootstrap Δ style % (same seed, 10,000 resamples), and the
  critic before/after table.
- wave 3 N: CITI14, CV-FF, MQ-FF, KR-PREC before → after (dev).

A conclusion **flips** if a reported difference changes sign, a registered criterion changes pass/fail, or an
ordering a write-up used as evidence reverses. Old write-ups are not edited; each affected one gets one appended
pointer line to the wave 4 X write-up.
