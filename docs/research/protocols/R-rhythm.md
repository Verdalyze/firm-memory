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

## Part B: the step 3 test (to be committed after Part A's numbers and before any deck is chosen)

(appended below)
