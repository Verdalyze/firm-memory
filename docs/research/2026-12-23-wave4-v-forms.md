# Wave 4 V: wider redraw forms in compose.distinct (results)

Protocol: `docs/research/protocols/V-forms.md`. It was committed before any run, with amendment V1 added after the
first pass's contact sheets and before any deck run. Results here are appended only. No model calls were made.
Aggregates are in `docs/research/wave4-v/`; drivers are `scripts/wave4_v.py` (sweep, base, stats, look, decks) and
`scripts/wave4_v_exact.py`.
Contact sheets are outside the repo, in `firm-memory-wave4-v/sweep/` (`look-*.png`, `decks/*.png`); the first pass
is in `firm-memory-wave4-v/sweep-v0/`.

## What was built (all opt-in: `distinct(..., wide=True)`; the golden renderer test is unchanged and green)

- **Peer columns** (comps and precedents): the last multiple column as a bar chart. The table's own Median, Mean
  and Average rows are drawn as dashed reference lines with labels; no statistic is computed. A strip variant puts the
  statistics rows in a transposed "Summary statistics" table under the chart.
- **Date columns** (precedents and premiums): deals by date as columns. The median line comes from the table, or
  from a sibling summary table whose header names the column; a "(n)" count there must equal the number of deals.
- **Premia columns**: % premia by period. Either the statistics rows become series over the periods, or the period
  rows become categories.
- **Cards** (overview, key terms, DCF assumptions): a new chart kind `cards` in `render_charts`, with check rules
  (2–12 rows, a non-empty label and value, 2 or 3 per row). A highlighted row is drawn as a primary card.
- **Ranges table** (football field): the bars become a table of Analysis / Basis / Low / High (/ Point). Reference
  lines become a "Reference prices" card band, and the strip stays a table.
- **Continuation** (dense DCF and others): a page split into two, with the second titled "(cont'd)". Pages with a
  side column or a below band are not split.
- **Median key row**: a highlighted Median row counts as a key row, as a distinct archetype.
- **Deck repetition (R's recommendation 2)**: `deck.choose(..., skeleton=True, exempt_parallel=False)`. Here a
  repeat is `compose.difference < 0.25` and parallel pages get no exemption. Chains (a continued pair as one choice)
  are also supported.

Exactness: every new form draws the panel's own strings verbatim (chart value labels use `verbatim`; line labels
read "label: raw"). Two tests check this:
- `tests/test_compose_wide.py` renders each form and reads every `<a:t>` text in the group. Every number text must
  be a source string, or "label: value" made of two source strings. The ranges table must show exactly the same
  number tokens as its source.
- `scripts/wave4_v_exact.py` checks all 836 pages the sweep produced (every pick plus both continuation halves) at
  spec level. Result: **0 numbers not in the source page**. The first run flagged a chart `format: "0"` key, which
  is a number format, not a drawn number.

## Amendment V1 (found by looking, fixed before the decks)

The first pass's contact sheets showed two defects that strict did not catch:
- Continued DCF pages had four page-sized tinted cards holding a few words each (cards stretched to their slot).
- Some continuation halves had a second, untitled single-series chart, because the leftover projection table was
  redrawn again.

Fixes: a card row grows by at most half its own text height; leftover tables are marked `rest` and never redrawn;
spanners follow the kept columns. After the fixes and the merge of `research/benchmark-validity`, Run 1 was re-run
in full. The re-run's sheets (`look-continuation.png`, `look-cards.png`) no longer show either defect.

## Run 1: the 478 frames of wave 3 K's sweep

"K-today" is wave 3 K's distinct (wide off) re-run on today's merged renderer. It separates renderer drift from the
new forms.

| measure | wave3-K (sweep4) | K-today | wave4-V first pass | **wave4-V** |
|---|---|---|---|---|
| frames with no strict-valid variant | 274 | 281 | 238 | **239** (234 counting continuation pairs) |
| frames with ≥2 variants | 68 | 68 | 137 | **136** |
| frames with ≥3 variants | 33 | 32 | 64 | **64** |
| frames with a choice of page form | 44 | 44 | 100 | **99** |
| contents (of 55) with ≥2 variants somewhere | 13 | 13 | 30 | **30** |
| frames with a strict continuation pair | – | – | 119 | 90 |

- Against K-today, 42 frames went from 0 to ≥1 variant and none went from ≥1 to 0.
- The 8 losses against sweep4 seen in the first pass are renderer drift: K-today itself loses them, and has 7 more
  zero frames than sweep4.
- Forms picked (excluding "as written"):
  - cards 67, columns 66, ranges table 38, columns+cards+cards 31, cards+cards 21;
  - premia columns 13, peer columns 10, columns+cards 10, peer strip 9, peer columns+cards 8;
  - cards+premia 7, date columns 3+1.
- **Negative: 239 of 478 frames still have no strict-valid variant.** By far the most common rejection is fit
  (37,600 of about 47,000 rejections), then orphan (5,325) and stretched (1,927).
  - Ten contents have zero variants in all 10 frames: CITI14.a, MS19, SOHO2.3, MQ-DCF-v1, MS18, SOHO1.1, GS-DCF-v1,
    and others.
  - These pages are too dense for the frame in any arrangement this module offers. Continuation only rescues 5
    frames, because each half must itself pass strict, and the halves often fail on orphan or stretched.
- Run time: about 45 CPU-minutes for the sweep (2,717 s; the first pass took 3,423 s).

## Run 2: R's deck experiment, same page lists, three pools

Pre-registered: R's four decks (citi, morgan-stanley and default at 1056; citi at 1600; 44 pages), comparing the
old pool (sweep4) with the new pool.

**Deviation, forced by drift.** On today's renderer, 4 citi pages can no longer be drawn at all in any pool:
KR-COMPS-v2, EV-PREC-v1 and EV-PREC-v2 at citi@1056, and SOHO2.4 at citi@1600. Their sweep4 picks now raise
"subtitle does not fit", and neither today's K nor V finds a valid variant. So the pre-registered 4-deck pooled
comparison cannot be run as written. Two substitutes are reported:
- (a) the 2 decks that are complete in every pool (22 pages);
- (b) all 4 decks, with those 4 pages removed from every pool alike and parallel flags recomputed (40 pages).

| pool, view (b), 40 pages | pages ≥2 variants | pages with a choice of form |
|---|---|---|
| old (sweep4) | 24 | 18 |
| K-today | 24 | 18 |
| **wave4-V** | **30** | **28** |

Same-form rate of the chosen deck. Real books: **0.338 held-out, 0.425 all**.

| view | pool | greedy | DP (R) | **DP amended** | DP amended, target 0.425 | skeleton repeats, amended | mean score, amended |
|---|---|---|---|---|---|---|---|
| (b) 40 pp | old | 0.556 | 0.528 | **0.500** | 0.444 | 0.028 | 0.955 |
| (b) 40 pp | K-today | 0.556 | 0.583 | **0.500** | 0.444 | 0.028 | 0.955 |
| (b) 40 pp | wave4-V | 0.639 | 0.556 | **0.500** | 0.417 | **0.000** | **0.967** |
| (a) 22 pp | old | 0.60 | 0.55 | **0.55** | 0.50 | 0.05 | 0.958 |
| (a) 22 pp | wave4-V | 0.65 | 0.50 | **0.50** | 0.45 | **0.00** | **0.969** |

Pre-registered decision (amended DP): new is better if it is closer to 0.338, skeleton repetition is not higher, and
the score loss is ≤0.02.
- View (b): **not shown**. Same-form ties at 0.500, so "closer" fails. Skeleton repeats fall from 0.028 to 0 and the
  score rises by 0.012.
- View (a): **better**: 0.50 against 0.55, skeleton 0 against 0.05, score +0.012.
- The two views disagree, so I do not claim the decision. What does hold in both views:
  - the wider pool removes every skeleton repeat;
  - it raises the mean strict score;
  - it gives 10 more pages a real choice of form.
- Why same-form barely moves: the amended DP aims at R's target of 0.511, and both pools can already reach it. The
  metric mostly shows the target, not the pool. Run at target 0.425 (exploratory), the new pool gets nearer
  (0.417 against 0.444). It cannot get near 0.338, because R's page lists put 5 DCF pages in a row, and every DCF
  form is "mixed" or "table".
- Image-level repeats on non-parallel transitions (R's secondary measure) fall from 6 of 12 to 4 of 12 with the new
  pool.

Exploratory, with chains (a continued pair as one choice): the amended DP picks one chain (citi@1600 comps: table,
then "(cont'd)" peer chart and cards). Same-form is 0.459 over 41 pages, skeleton repeats are 0, and the score is
0.968. This is not pre-registered and decides nothing.

## Pictures looked at

These contact sheets were Read and looked at:
- `look-peer_columns`, `look-peer_strip`, `look-median_key_row`, `look-date_columns`, `look-premia_columns`,
  `look-cards`, `look-ranges_table`, `look-continuation` (both passes);
- the amended-DP decks for morgan-stanley@1056, citi@1056 and citi@1600 (chains).

Defects that remain:
- Peer columns also fire on precedent tables (EV-PREC), so the "peers" are deal dates. The chart is honest, but its
  title is the column header, not "peers".
- In premia columns with many long period labels (SOHO3.1), the category labels run to 3 lines in small type.
- The ranges table's "Reference prices" cards at 1056 are legible but small.
- No overlaps or clipped numbers were seen.

## Not checked

- No human rating. "Better" here means the deck metrics only.
- Spec-level exactness is one-way: no foreign numbers. That every source number survives is tested only on the
  fixtures and for the ranges table; continuation splits move numbers between pages by design.
- The sweep ran on the merged renderer. The earlier first pass ran before the merge.
- The pre-registered 4-deck comparison could not run (see deviation).
- R's re-assembly of decks from the new sweep (choosing which contents form a deck) was not done.

## Amendment V2 results: re-run with `tables=True` (after merging wave 4 Y)

At the controller's request, Run 1 and Run 2 (view (b)) were re-run after merging `research/benchmark-validity`,
which includes wave 4 Y. The limits were `STRICT + tables=True`, so notes drawn over a table count as collisions.
Aggregates: `docs/research/wave4-v/sweep-stats-tables.json` and `decks-trim-tables.json`. The output is in
`firm-memory-wave4-v/sweep-tables/`.

- **Every number is identical to the tables=False run**: zero frames 239 (K-today 281), ≥2 variants 136, choice of
  form 99, every rejection count, and every deck metric (amended DP same-form 0.500 old and new; decision still not
  shown in view (b)).
  - I checked that the flag reached the worker processes.
  - This agrees with Y's own note that the switch costs no sweep candidate.
  - So the table-overlap check, though now on, removes nothing here.
- **Why frames are empty.** Like Y's count, I counted the zero frames where every candidate failed fit. Sweep rows
  record each candidate's first failing rule, and fit is checked first, so "only fit" means fit fails everywhere.
  - K-today: 73 of 281 zero frames are fit-only. This matches Y's 73.
  - wave4-V: 69 of 239 are fit-only.
  - So **170 of V's 239 empty frames have some candidate that fits the page** but is blocked by a layout rule:
    orphan, stretched, ragged, band or type.
  - This corrects the reading above: "these pages are too dense for the frame" holds only for the 69 fit-only frames.
  - For the others, the layout rules (or their thresholds; see Y's `STRICT_Y1`) are what block them, not density.
  - V's sweep was not re-run under `STRICT_Y1`; that is not checked.
