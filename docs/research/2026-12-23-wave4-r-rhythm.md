# Wave 4 R: deck rhythm — what real books do, and choosing variants for the whole deck

Branch `wave4-r` (from `research/benchmark-validity`). Protocol `docs/research/protocols/R-rhythm.md` (part A,
amendments A1, A2, part B and amendment B1, each committed before the data it governs). Driver `scripts/wave4_r.py`;
module code in `src/firm_memory/deck.py` (`form_of`, `layout_iou`, `choose`, `greedy`, `objective`, `rhythm`; the
existing `build_deck` is unchanged); tests `tests/test_deck_rhythm.py` (7, including a brute-force check of the DP).
Full suite: 1040 passed, 5 skipped. **No model calls.** Aggregates: `docs/research/wave4-r/book-stats.json`,
`docs/research/wave4-r/decks.json`. Images and per-page data: `firm-memory-wave4-r/` (outside the repo).

## Short answer

- Real books change form often. Of consecutive analysis pages, 42.5% keep the same form and 70% of runs are one
  page long. They do repeat panel arrangements a lot (37% by box IoU), mostly "one block fills the page".
- Whole-deck DP passes the pre-registered test, but only just. Same-form rate goes from 0.600 to 0.575 (one
  transition in 40). The layout repeat rate does not move. The cost is a 0.0003 score loss.
- The DP is not the limit; the variant pools are. 20 of 44 deck pages have one strict-valid pick, most from a pool
  of one. 26 of 44 have no choice of form. Only DCF pages offer one: as written or columns. Even the best choice the pools allow gets to 0.375
  same-form, so no selector can fix monotony on those pages.

## 1. Real-book rhythm

Twelve books, one per bank, filings outside set R, 12 to 40 pages, pages in exhibit order. Banks: Goldman Sachs,
Morgan Stanley, Centerview, Leerink, GuideCap, Evercore, Moelis, Macquarie, Kroll, Barclays, Jefferies and TD Cowen.
That gives 371 pages: 84 are furniture (cover, disclaimer, agenda, dividers) and 287 are analysis pages. Form comes
from the corpus's existing per-page annotations. Density, panels and boxes come from the page images.

Form mix of analysis pages: table 120, mixed 61, text 44, chart 43, football field 11, bridge 8.

Transition matrix, P(next | this), pooled:

| from \ to | table | mixed | chart | text | FF | bridge | n |
|---|---|---|---|---|---|---|---|
| table | **0.52** | 0.17 | 0.10 | 0.14 | 0.04 | 0.03 | 116 |
| mixed | 0.35 | **0.39** | 0.14 | 0.02 | 0.07 | 0.04 | 57 |
| chart | 0.34 | 0.29 | **0.34** | 0.00 | 0.02 | 0.00 | 41 |
| text | 0.33 | 0.07 | 0.12 | **0.45** | 0.02 | 0.00 | 42 |
| football field | 0.45 | 0.27 | 0.09 | 0.09 | 0.00 | 0.09 | 11 |
| bridge | 0.25 | 0.12 | 0.38 | 0.00 | 0.00 | 0.25 | 8 |

- **Same-form transition rate**: 0.425 (fit half 0.511, held-out half 0.338). Books differ a lot:
  - Centerview has a 14-page text run (its "outside-in" section);
  - GuideCap has a 12-page run of financial-statement tables;
  - Moelis, Macquarie and TD Cowen rarely stay in one form for three pages.
- **Run lengths** (pages in a row with one form): 1: 119, 2: 26, 3: 10, 4: 8, 5: 4, then 8, 12 and 14 once each.
  Mean run 1.69. Fit half: 95th percentile 5.
- **Panels per page** (XY-cut boxes): 0: 10, 1: 111, 2: 76, 3: 25, 4: 16, 5: 16, 6+: 33.
- **Median ink share**: 0.155.
- **Layout repeat** (box IoU ≥ 0.8 with the previous analysis page): 0.367 overall.
  - Non-parallel transitions: 92 of 233.
  - Parallel transitions (same normalised title or "cont'd"): 9 of 42.
  - The exploratory footprint measure gives 0.582, and its parallel rule (same slide type and title stem) gives
    14 of 24 parallel against 146 of 251 non-parallel.

  **Parallel content does not repeat its layout more often than other pages, by either measure.** The brief's
  premise, that repetition belongs to parallel content, is not visible in this data. Treat that with caution,
  because both measures are coarse (see limits).
- **Same form and same arrangement** (the closest of these to "monotonous"): 0.175 of transitions (fit 0.209,
  held-out 0.140).

What the overlays showed (`firm-memory-wave4-r/check/`):
- **Box IoU mostly answers "does one block fill the body?".** A full-page football field after a full-page table
  counts as a repeat.
- **It misses near-identical financial tables whose columns split at gutters.** Leerink's two forecast tables
  score 0.72.

Form and arrangement together are what a reader sees.

## 2. `deck.choose`

The input is one list of candidates per page: score, form and boxes, plus a parallel flag. The objective is:

- the sum of the strict-valid page scores (`compose.score`);
- minus 0.02 × |S − 0.511·(n−1)|, where S is the number of same-form transitions;
- minus 0.03 per non-parallel layout repeat (signature-block IoU ≥ 0.8);
- minus 0.05 per page beyond a run of 5 of one form.

The dynamic program is exact: its state is (pick, S, run length), and a brute-force test checks it. `form_of` reads
the form from the slide spec. `greedy` is the baseline: each page chosen alone. The constants are in `deck.py`:
`TARGET_SAME`, `RUN_CAP`, `WEIGHTS`.

A likelihood term (maximise log P(form | previous form)) was considered and rejected before running. Maximising a
Markov likelihood picks the most self-persistent form, which is table → table. That would make decks more
monotonous, not less. The DP instead matches a rate.

## 3. Synthetic decks (pre-registered test)

Four decks of 10 to 12 pages were built from wave 3 K's strict-valid, clearly different picks. No new model calls.
Frames: citi, morgan-stanley and default at 1056 × 816, and citi at 1600 × 900. Pages run in book order: overview,
football fields, comps, precedents, then up to 5 DCF pages. Contact sheets are in `firm-memory-wave4-r/decks/` as
`<frame>-greedy.png` and `<frame>-dp.png`. I looked at all of them.

| metric (pooled, 40 transitions) | greedy | DP | held-out books |
|---|---|---|---|
| same-form rate | 0.600 | 0.575 | 0.338 |
| primary 1: distance to held-out | 0.262 | **0.237** | |
| TV distance of form bigrams | 0.474 | 0.474 | |
| non-parallel layout repeats (image boxes) | 7/14 | 7/14 | 49/126 |
| primary 2: distance to held-out | 0.111 | 0.111 | |
| same form and repeat | 0.325 | 0.300 | 0.140 |
| mean page score | 0.9570 | 0.9567 | |

**Decision rule: met.** Primary 1 is lower, primary 2 is not higher, and the score loss is 0.0003. The effect is
one transition: in the morgan-stanley deck, the last three DCF pages go from columns, columns, table to columns,
table, columns. The other three decks are identical to greedy.

Exploratory (not pre-registered), on the same pools:
- **Weights ×3 or ×10**: only citi@1600 changes, to 0.444.
- **Lowest same-form rate any choice reaches**: 0.364, 0.300, 0.400 and 0.444 per deck. Pooled, that is 0.375,
  close to the held-out books' 0.338, at a mean score cost of about 0.003.

So the pools can reach the real rate on the DCF pages. The registered target (0.511) stops short because the fit
half is the run-heavy half (Centerview, GuideCap).

What the sheets show:
- **In the morgan-stanley deck, pages 4 to 8 read alike.** They are dense full-width tables (comps, comps,
  precedents and two DCF pages), and the first three have one valid variant each. The citi decks show the same
  pattern.
- **The DCF run is the one place a choice exists.** Greedy often gives four "columns over two tables" pages in a
  row. Citi@1600 pages 6 to 9 are near-identical skeletons, and neither IoU calls them repeats: widths shift by a
  few percent, and the pages are parallel, so the penalty is waived anyway.

## What failed or is weak

- **The DP's gain is one transition in 40.** It passes the pre-registered rule, but it is not a visible fix for
  monotony. The cause is upstream: 20 of 44 pages have one strict-valid pick, and 26 of 44 have no choice of form. Overview, football field, comps and
  precedents pages have no redrawn form in `compose.distinct`: no bar chart of peer multiples, no premia columns.
  The only working redraw is DCF columns, and bridge never fires on this corpus (wave 3 K).
- **Parallel pages are exempt from the repeat penalty, as the brief asked.** That exemption is exactly where our
  decks are most monotonous (five DCF pages in a row). The real books do not support the exemption: parallel pages
  repeat less, not more.
- **Neither box measure catches "same skeleton, slightly different widths".** wave 3 K's `compose.difference`
  (family plus IoU, < 0.25 = same) is the better repeat test for our own pages. It was not used, because the
  protocol fixed IoU ≥ 0.8.
- **The fit/held split put the run-heavy books in the fit half.** The target came out at 0.511, against 0.338
  held-out (0.425 pooled).

## Recommendations

1. **Widen the pools before tuning the selector.**
   - Add redraws for the non-DCF pages: peer-multiple bars beside the comps table, premia columns, a football field
     with a strip.
   - Fill-fit the dense DCF pages that have no valid variant (the 274 of 478 frames from wave 3 K).
2. **Use `compose.difference < DISTINCT` as the repeat test inside `deck.choose`, and drop the parallel exemption.**
   Real books show no extra repetition on parallel content.
3. **Fit the same-form target on all 12 books (0.425), or per house.** Style is consistent per filing (AUC 0.91), so
   a per-house target is plausible.

## Limits and what I did not check

- Form classes come from the corpus's earlier model annotations (`chart_types`, `slide_type`). They were not
  re-verified page by page. Spot checks on the overlay sheets agreed.
- The XY-cut segmentation was checked visually on 4 books only. Running decorations (Kroll corner triangles, logos)
  count as boxes.
- The 4 synthetic decks mix contents from several deals in one frame, with v1/v2 samples of a task on consecutive
  pages. They test selection, not deck writing.
- No owner or judge rating of the decks. Board 2 showed owner consistency is 1/6 on forced choices, so this rests on
  measured statistics only.
- `graphify update .` was not run in the worktree.
