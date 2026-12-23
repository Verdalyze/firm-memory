# AUTO-shape-to-form: a bank-practice prior on visual form by data shape (arm)

Registered 23 December 2026, before any arm generation, render or score. Benchmark: [AUTO-bench](AUTO-bench.md)
(split, measures and reference unchanged; this arm adds measures, listed below, without editing the bench).
Outputs: `<workspace>/firm-memory-auto/shape-to-form/` (outside the repo). No model calls.

## What was seen before this was written (disclosure)
- The bench protocol, its results doc and its `reference.json` (the fit-half practice table P(form | shape)).
- The baseline's candidate sets (`bench/best/gen.jsonl`) tabulated by shape and set of forms offered, on dev **and
  held-out**. On held-out, a page has a choice between two forms on about 58 of 216 frames (range: football field or
  table, 20; time series: mixed or table, 32; peer: mixed or table, 1). No arm output was seen.
- One dev check (MS9, Morgan Stanley 16:9): the valid pool holds one layout, so widening the score slack adds nothing.
  A dev-only count of forms in the full valid pool against the k=4 picks was started before this file was committed;
  its result, if used, is reported as dev data.

## Idea
Banks choose a visual form for a page partly by the shape of its data (a valuation range is a football field 81% of
the time; a time series is a table 42%, a chart and table 27%, a chart 17%). The arm learns P(form | shape) from
public bank pages in the EDGAR corpus and uses it when `deck.choose` picks one layout per page. Nothing about a past
slide is copied: the prior is a table of frequencies over 1164 pages.

## The prior (learned, not hand-set)
- Source: the bench's **fit half** of EDGAR analysis pages (filings split by `sha1(accession) mod 2`), with the bench's
  `data_shape` and `form_of`. This is `reference.json["practice"]`.
- **Evaluation table:** P_chk(form | shape) from the **check half** (509 pages), which the prior never sees. All
  appropriateness bars below use the check table, so the arm is not scored by the table it was given.
- Page shape at choose time: `data_shape` of the first candidate's title and strings (the chooser sees only candidates,
  not the source frame). Agreement with the scorer's source-frame shape is reported on dev.

## Code (opt-in)
- `deck.choose` / `deck.objective`: a page may carry `"prior": {form: value}`; the objective adds
  `weights["prior"] × prior[form]` for the chosen candidate. Without a `"prior"` weight or key, nothing changes
  (default `WEIGHTS` has none; golden test and current callers untouched).
- `scripts/auto_shape_form.py`: the two choosers below, as bench hooks; candidates are the baseline's own
  (`bench/best/gen.jsonl` copied), so pages drawn, fallbacks and missing pages cannot change.

## Configs
- **baseline** = bench "best" (already scored).
- **mode**: per-page prior = P_fit(form | shape). Rewards the most common bank form for the shape.
- **mix**: deck-level quotas. For each shape in a deck, target count of form f = n_shape × P_fit(f | shape). Pages
  with one form count first; then pages with a choice, in deck order, are given the offered form with the largest
  remaining deficit (ties: higher P_fit, then the baseline pick). The per-page prior is 1 for the assigned form, 0
  otherwise. Aim: a deck whose mix per shape follows bank practice, so forms alternate where banks alternate.
- **Weight** `w` for each config: tuned on **dev only**, from {0.02, 0.05, 0.1, 0.2, 0.5}. Rule: the smallest `w` that
  reaches 90% of the best dev A1 gain over baseline, subject to the dev guards G2–G4. Chosen `w` is recorded in an
  amendment before held-out is run. Held-out is run once per config.

## Measures (held-out decks, 24; paired by deck)
- **A1 (primary, appropriateness):** practice share under the check table: mean over a deck's pages of
  P_chk(form | shape), then mean over decks. Shape as the bench computes it (source frame).
- **A2 (mix):** page-weighted total variation distance between our pooled P(form | shape) and P_chk(form | shape),
  over shapes with ≥ 5 of our pages. Lower is better.
- Reported, not bars: the bench's practice share (fit table, circular for this arm), modal agreement, form mix.
- **Guards:** G1 invented numbers 0; G2 distinct forms per deck (deck mean) not lower by more than 0.10; G3 pages with
  a mid gap not up by more than 10% relative; G4 share of pages ≥ 95% house type not down by more than 0.05; G5 pages
  drawn identical (mechanical). Graph share (deck mean) is reported for both configs.

## Hypotheses and pass bars (held-out)
- **H1 (mode):** A1 rises by ≥ 0.02 over baseline, one-sided sign test over decks with a nonzero difference p < 0.05,
  G1–G5 hold.
- **H2 (mix):** A2 falls by ≥ 0.02 over baseline and A1 does not fall by more than 0.01, G1–G5 hold, and graph share
  (deck mean) does not fall by more than 0.02.
- **Verdict:** supported if H1 or H2 passes; partial if a primary moves the right way but misses its size or
  significance bar, or passes with a failed guard; not supported otherwise.

## Predictions (registered; reported, not bars)
- P1. Mode lowers graph share on held-out (time-series frames offered "mixed or table" go to table, P_fit 0.42 vs 0.27).
- P2. The arm changes few pages: at most ~60 of 176 held-out pages have a choice of form at all. Effects on A1 will
  be small in absolute size (< 0.05), because the candidate sets, not the chooser, limit which forms exist.
- P3. Space and type measures move by noise only (same candidates; a different pick of the same frame).

## Contact sheet
Before/after pages for every changed page of at least 4 held-out decks, under `shape-to-form/sheets/`, looked at
(PNG read) before any claim about visual quality.

## Amendment 1 (23 December 2026, after dev tuning, before any held-out arm run)
Nothing above is edited.
- **Plumbing fixes found on the first dev run** (no measure changed): scripts after commit bf9547d read `~` paths
  without expanding them, and five scripts derived the corpus path from `parents[2]`, which points outside the repo in
  a git worktree. The first dev render of changed pages failed on this (15 and 36 pages, all with a missing-file
  error); the renders were deleted and redrawn after the fix.
- **Chooser shape = scorer shape** on all 202 dev pages.
- **Dev sweep (picks only, A1 / A2 / distinct forms per deck)**, baseline A1 0.410, A2 0.273, distinct 2.625:
  - mode w 0.02 / 0.05 / 0.1 / 0.2 / 0.5: A1 0.412 / 0.414 / 0.428 / 0.479 / 0.482; A2 0.268 / 0.278 / 0.302 / 0.425
    / 0.439; distinct 2.67 / 2.67 / 2.71 / 2.50 / 2.42 (w ≥ 0.2 fails G2).
  - mix w 0.02 / 0.05 / 0.1 / 0.2 / 0.5: A1 0.414 / 0.439 / 0.461 / 0.470 / 0.470; A2 0.266 / 0.301 / 0.316 / 0.340
    / 0.340; distinct 2.67 / 2.67 / 2.83 / 2.92 / 2.92.
- **Chosen by the registered rule:** mode **w = 0.1** (best guard-passing gain 0.018; w = 0.1 is the only one at
  ≥ 90% of it); mix **w = 0.2** (best gain 0.060; 0.1 reaches 0.051 < 90%).
- **Dev guards with renders:** mode w 0.1: 15 pages changed, distinct 2.71 (+0.08), mid-gap pages 30 (−2), ≥95%
  type 0.649 (−0.004), invented 0. Mix w 0.2: 36 changed, distinct 2.92 (+0.29), mid-gap pages 31 (−1), ≥95% type
  0.609 (−0.044, inside the 0.05 guard), invented 0. Both pass G1–G5 on dev.
- **Seen on dev, relevant to H2:** A2 rises (worse) for both configs, because the fit and check tables disagree on
  range pages (football field 0.81 fit vs 0.58 check; both rows are weak, 16 and 19 pages). The bars stay as
  registered.
- The dev-only availability count (full valid pool vs k=4 picks) was stopped unfinished and is not used.
