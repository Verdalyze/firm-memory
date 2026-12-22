# R-rhythm • Deck rhythm: real books, and choosing variants for a whole deck

Wave 4 R, 23 December 2026. Branch `wave4-r`. Driver `scripts/wave4_r.py`; module `src/firm_memory/deck.py`
(new functions `rhythm`, `choose`; the existing `build_deck` is untouched).

Why: the owner rejected an authored deck as monotonous. Every page in it was chosen alone. This study measures the
rhythm of real fairness books and tests whether choosing variants for the whole deck at once moves our decks
towards it.

## Part A: measuring real books (committed before any book was measured)

**Books.** Fully annotated exhibits in `corpus/edgar` (every page image has its annotation JSON), from filings not
in set R (`corpus/bench/set-r.txt`), with 12 to 40 pages. One book per bank: the longest such exhibit (ties: first
in sorted path order). Kroll and "Duff & Phelps Opinions Practice of Kroll" are one bank. Pages in the order of the
manifest's `images` list. This gives 12 books (Goldman Sachs, Morgan Stanley, Centerview, Leerink, GuideCap,
Evercore, Moelis, Macquarie, Kroll, Barclays, Jefferies, TD Cowen); the script asserts the list.

**Form class per page**, from the annotation's `slide_type` and `chart_types` (no new model calls):
- furniture: slide_type is cover, disclaimer, agenda, table of contents, or contains "divider". Furniture is
  dropped before any rhythm statistic; the analysis pages that remain are read in order.
- each chart_types entry is a football field (contains "football", "floating bar", "range bar", "range band"),
  a bridge ("waterfall", "bridge"), a chart ("chart", "plot", "histogram", "donut", "pie", "gantt"), a table
  ("table", "grid", "matrix") or nothing (callouts, legends, logos, bullets, diagrams);
- page form: football_field if any entry is one; else bridge; else mixed if it has both a chart and a table;
  else chart; else table; else text.

**Density**: `fidelity.measure` ink share (and dark share) of the page image.

**Panels and boxes**: a deterministic segmentation of the page image (`wave4_r.boxes`): ink mask at 400 px wide;
the top 14% and bottom 8% of the page dropped (title and footer furniture); 4 px cells; cells dilated by 2 cells;
4-connected components; bounding boxes merged while they overlap; boxes under 1.5% of the body area dropped.
Panels = number of boxes. **Layout repeat**: area-weighted IoU of best-matched boxes, averaged over both
directions; a page repeats the previous analysis page if this is at least 0.8.

**Parallel content**: the page's normalised title (lower case; section numbering, "(cont'd)", "continued",
"(n/m)" and similar stripped; text after a dash or colon kept) equals the previous analysis page's, or the title
contains "cont'd"/"continued".

**Target statistics** (pooled over books): form transition matrix; run lengths of one form; same-form transition
rate; layout repeat rate, split by parallel and non-parallel transitions; panels and density distributions.

**Split for step 3**: books at even positions in the list above (0, 2, ...) are the fit half; odd positions are the
held-out half. The rhythm term is fitted on the fit half only; step 3 distances are measured to the held-out half.

**Amendment A1 (before any statistic was computed; after looking at box overlays on 4 books,
`firm-memory-wave4-r/check/boxes*.png`).** Connected components merged whole table pages into one box, so the
segmentation is a recursive XY-cut instead: split on empty rows of at least 3% of the body height and empty columns
of at least 2.5% of the width, leaves trimmed to their ink; then a stack of leaves with left edges within 5% and a
vertical gap of at most 4% is merged (bullet paragraphs are one panel); boxes under 1.5% of the body are dropped. The
bottom band dropped is 10% (Evercore footers sat inside 8%). Known limits seen on the overlays: running decorations
(Kroll corner triangles, logos) count as boxes on every page; legends and panel headers can split off as boxes.

**Amendment A2 (after the first statistics; exploratory, labelled as such wherever reported).** Overlays of 24
sampled transitions (`check/pairs-rep.png`, `check/pairs-non.png`) show the box IoU mostly measures "one block fills
the body" (a full-page football field after a full-page table counts as a repeat) and misses near-identical
financial tables whose columns split at gutters. Added, not replacing: (a) a footprint IoU (Jaccard of occupied
cells of a 32 x 24 body grid, 2% ink per cell, dilated one cell), `repeat2` at 0.8; (b) `parallel2`: same
annotated slide_type and same title stem before the first dash or colon; (c) "same form and repeat" (a transition
that keeps both the form and the arrangement), the closest of these to what a reader calls monotonous. A bug fix in
the pre-registered title rule: curly apostrophes ("Cont’d") are now read as straight ones.

## Part B: the step 3 test (committed after Part A's numbers, before any deck was assembled or chosen)

Part A numbers this is set against (`firm-memory-wave4-r/books/stats.json`): fit half same-form transition rate
0.511, held-out half 0.338; non-parallel box-repeat rate fit 43/107, held-out 49/126; "same form and repeat"
fit 0.209, held-out 0.140.

**Decks.** Variants: wave 3 K's strict-valid, clearly different picks (`firm-memory-wave3-k/sweep4/sweep.jsonl`;
`compose.distinct`, no new model calls). Four frames: citi, morgan-stanley and default at 1056 x 816, citi at
1600 x 900. In each frame the contents with at least one pick, excluding repeat samples (ids with -s2/-s3/-s4),
hand subsets (".a") and G's contents, are typed from the slide (overview: title has "Overview"; football field:
layout; comps: "Public Compan" or "Comparable"; precedents: "Precedent"; DCF: "Discounted Cash Flow"), capped at
1 overview, 2 football fields, 2 comps, 2 precedents, 5 DCF, chosen within a type by most picks then id, and put
in that book order. A deck needs at least 8 pages. A page is parallel to the previous when both have the same type.

**Methods.** Greedy: each page's highest-score pick. DP (`deck.choose`): maximise
  sum of page scores
  - 0.02 x |S - s*(n-1)|, S = same-form transitions, s* = 0.511 (fit half)
  - 0.03 x (non-parallel transitions whose layouts repeat: signature-block IoU >= 0.8, `compose.signature`)
  - 0.05 x (pages beyond a run of 4 of one form; 4 is the fit half's 95th percentile run, rounded up)
with forms from the slide spec (football_field; mixed = a chart panel and a table panel; chart; table; text).
The DP state is (page, pick, S, run length).

**Metrics** (pooled over the four decks; also per deck):
1. Form rhythm (primary): |same-form transition rate - 0.338| (held-out books). Secondary: total variation
   distance between the pooled form-bigram distribution and the held-out books'.
2. Layout repetition (primary): non-parallel repeat rate by the Part A image measure (box IoU >= 0.8) on the
   rendered PNGs, as |rate - 49/126| and as the raw rate. Secondary: "same form and repeat" rate vs 0.140.
3. Cost: mean page score loss of DP against greedy.

**Decision.** DP is called better if metric 1 primary is lower, metric 2 primary is not higher, and the mean
score loss is at most 0.02. Anything else is reported as a negative or mixed result. Decks are rendered to PNG
contact sheets in `firm-memory-wave4-r/decks/` and looked at before any visual claim. No model calls are planned.

**Amendment B1 (before any deck was assembled).** The fit half's run lengths put 93.2% of runs at 4 or less and
97.3% at 5 or less, so its 95th percentile is 5, not 4 as written above. The run cap is 5.
