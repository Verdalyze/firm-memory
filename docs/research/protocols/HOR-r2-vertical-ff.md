# HOR-r2 vertical-ff: chart forms the per-filing grammar could not learn (protocol)

Registered 23 December 2026, before any code for the new forms, before the prior pool below is opened, and before any
"after" render. Write-up: `docs/research/2026-12-23-hor-r2-vertical-ff.md`. Outputs (outside the repo, they read real
bank pages): `firm-memory-hor/r2-vertical-ff/`.

## Disclosure
The author (Opus) has seen all six test pages and r1's renders of them, and the hypothesis names the forms the test
pages use (JPM-FF vertical floating columns, CITI-PREM dashed black median and narrow columns, CITI-FF labels above the
plot). The forms are built knowing they are on the test pages; that is the point of the experiment. What is tested is
whether a rule that never reads a test page *selects* them. The selection rule and the prior pool are fixed here, before
the pool is opened. The scorer is the author and is not blind to arm; a second rater (below) is blind to arm and order.

## Test set (unchanged from HOR-r1)
GS-FF, MS-FF, JPM-FF, CITI-FF (football fields) and GS-PREC, CITI-PREM (column charts), with wave 4 Q's transcribed
specs, every number unchanged.

## Rubric (HOR-r1's six attributes, unchanged)
Each page is scored 0/1 per attribute, ours against the real page, by eye on a contact sheet at full width, using the
criteria in `protocols/HOR-r1-bank-chart.md`: 1 orientation and thickness (±30% of the real ratio), 2 fill and
outline, 3 reference-line style (dash and colour class), 4 reference-line label (position class, value printed once,
number format), 5 value labels (position class, number format), 6 axis, gridlines and legend.

## Before scores (HOR-r1's "after" renders, as scored in its write-up)

| page | 1 | 2 | 3 | 4 | 5 | 6 | total |
|---|---|---|---|---|---|---|---|
| GS-FF | 1 | 1 | 1 | 1 | 1 | 1 | 6 |
| MS-FF | 1 | 1 | 0 | 1 | 1 | 1 | 5 |
| JPM-FF | 0 | 1 | 1 | 0 | 0 | 0 | 2 |
| CITI-FF | 1 | 1 | 1 | 0 | 1 | 1 | 5 |
| GS-PREC | 1 | 1 | 1 | 1 | 1 | 1 | 6 |
| CITI-PREM | 0 | 1 | 0 | 1 | 1 | 1 | 4 |

Mean 28 / 36 = 4.67. The before images are r1's `pages/<page>/after.png`, re-rendered from the merged code as a check
that nothing drifted (r1's slide XML is the reference).

## New opt-in forms (render_charts.py / chart_style.py; render_pptx.py not edited)
- **F1 vertical floating-column football field.** `chart_style.restyle` turns a `football_field` slide into a `tables`
  slide: row 1 a `columns` panel with the opt-in `range` form (one floating column per method from low to high, its
  colour per method, low value under the column and high value over it, markers as diamonds, reference lines
  horizontal and dashed with the label at the line's left end, no axis ticks or gridlines); row 2 a table with the
  methods as columns and each comment "metric: value" split at its first ": " into a metric row. A marker set of
  three or fewer per method gets a key; more are labelled beside their diamonds.
- **F2 dashed median and narrow columns.** For a `bars` slide, `chart_style.post` re-strokes the median/mean lines
  (dash, colour class) and narrows each column about its centre to a width fraction of its slot.
- **F3 reference-line labels above the plot.** For a football field, `chart_style.post` moves the reference-line
  labels from under the rows to a tier above the first row, and starts the lines below them.

## Selection rule (arm A, the registered arm: it decides the bar)
For each form attribute and each test page, the first level that has evidence decides:
1. **Same filing, same chart kind.** The filing's training pages of the same kind (range bars for football fields,
   columns for column charts), as listed in HOR-r1 (`chart_style.GRAMMARS[*]["trained_on"]`), majority by page.
2. **Cross-filing prior, same chart kind.** Only where level 1 has no page of that kind. The pool is every corpus page
   whose metadata tags it a football field (`slide_type` or `chart_types` contains "football field"; 75 pages), minus
   every page of the four test filings. Each pool page is classified by eye from a thumbnail contact sheet for:
   (a) orientation: vertical floating columns vs horizontal bars (pages with no range chart are dropped);
   (b) reference-line label position: above the plot / below the plot / at the line's end / none.
   The prior is the majority class; vertical (F1) is chosen only if vertical pages are > 50% of the classified pool.
   Ties keep the renderer's current drawing.
3. Otherwise the renderer's current drawing (HOR-r1).

Consequences fixed now, before opening the pool:
- CITI-FF: level 1 (Citi p12) decides orientation (horizontal) and label position, read off p12.
- CITI-PREM: level 1 (Citi p18, p19, p10 columns: solid coloured medians, width 0.65) decides; F2 is not applied in
  arm A unless those pages show otherwise when re-read. Arm A therefore is not expected to gain on CITI-PREM.
- GS-FF, MS-FF, JPM-FF: no range-bar page in their filings, so the level-2 prior decides orientation and label
  position. If the prior's label position differs from what r1 draws, arm A applies it, and GS-FF / MS-FF can lose
  points. That is part of the test.
- GS-PREC: level 1 (GS columns, r1) decides; unchanged.

## Oracle arm (O; a ceiling, not a result)
The form read off the test page itself: JPM-FF F1; CITI-PREM F2 (dashed, black, width = the real page's 0.44); CITI-FF
F3; the other pages as in arm A. It shows what the forms can reach when chosen correctly.

## Second rater
One `claude-opus-5-5` call per page and arm (before, A, O: 18 calls, budget 40), shown only the six attribute
definitions and two images (ours and the real page, order randomised with seed 20261223, not labelled), asked for 0/1
per attribute on whether the two match. Agreement with the author is reported as the share of the 108 attribute
cells that agree, and Cohen's kappa. The author's score is the registered score.

## Success bar (arm A; all must hold)
1. Mean over the six chart pages >= 5.3 of 6 (>= 32 of 36).
2. JPM-FF >= 4 of 6.
3. 0 collisions (`collide.collisions`) and 0 overflowing boxes (`wave4_w_fit.overflow`) on every page; type under 6 pt
   on no page where the before render had none.
4. 0 invented numbers: every number token drawn is in the page's source spec (wave 5 AG `foreign` check), and
   `chart_style.numbers` of the restyled spec equals that of the source spec's slide. A form may drop a label, never
   alter a value.
5. The golden byte-identical renderer test and the full suite are green.

A page that fails to draw in an arm scores its before values for that arm and fails bar 3.

## Procedure
1. Commit this protocol.
2. Open the prior pool (thumbnail sheets) and Citi p12, record the classification table and the resulting choices
   (appended to this file as "Prior, as read"), commit.
3. Build F1–F3 with tests (TDD), golden test green, commit.
4. Render before / A / O, run checks, build contact sheets, look at each, score, run the second rater, write up.
   Results are appended only.

## Prior, as read (appended after opening the pool; before any form code or render)
Pool: 69 pages (75 football-field-tagged pages minus the 6 of the four test filings). Sheets:
`firm-memory-hor/r2-vertical-ff/prior/pool-{0..7}.jpg`, page list `prior/pool.json` (index = `#n` on the sheets).
Dropped as having no range chart (tables, a bar chart of analyst ratings): #5, #11, #18, #19, #21, #40, #59, #68.
Classified: 61.

| attribute | classes (pool indices) | majority |
|---|---|---|
| orientation | vertical floating columns 6 (#26, #27, #28, #29, #31 Evercore; #49 BofA); horizontal 55 | **horizontal** (90%) |
| reference-line label | above the plot 43; below the plot 8 (#0, #1, #2, #31, #33, #35, #48, #67); at the line's end 1 (#49); no reference line 9 (#24, #25, #60–#66) | **above the plot** (70%; 83% of pages that have a line) |

Citi p12 (level 1 for CITI-FF), re-read: horizontal range bars; the reference-line labels sit **above the plot** in dashed
tags (light blue / red), above the column header; values regular, `$` with no space.

Resulting arm A choices (fixed now):
- **JPM-FF:** orientation from the prior = horizontal, so F1 is **not** applied in arm A. Label position from the prior
  = above the plot (F3).
- **GS-FF, MS-FF:** label position from the prior = above the plot (F3). MS-FF's renderer already draws its labels
  above (the plain football field); GS-FF's `columns` football field draws them below, so F3 moves them.
- **CITI-FF:** label position from p12 = above the plot (F3), as dashed tags.
- **CITI-PREM, GS-PREC:** level 1 (r1 column grammar), F2 not applied.

So arm A cannot reach bar 2 (JPM-FF >= 4) unless F3 alone and the existing drawing carry it there; this was known
from the classification above, before any render. The vertical evidence that exists (5 Evercore pages in one
filing, 1 BofA page) is a minority even pooled. The oracle arm still tests F1.

## Results (appended; see the write-up)
Author scores before / A / O: 28 / 28 / 35 of 36 (means 4.67 / 4.67 / 5.83). JPM-FF 2 / 2 / 6. Bars 1 and 2 fail in
arm A; bars 3–5 hold. Second rater (18 calls): 28 / 27 / 34; agreement 98/108 (90.7%), kappa 0.67.
