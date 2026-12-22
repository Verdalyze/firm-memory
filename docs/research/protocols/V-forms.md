# V-forms • Wider redraw forms, and an amendment to R-rhythm's repetition test

Wave 4 V, 23 December 2026. Branch `wave4-v` (from `research/benchmark-validity`). Driver `scripts/wave4_v.py`;
module code in `src/firm_memory/compose.py` (all new forms behind `distinct(..., wide=True)` and new functions),
`src/firm_memory/render_charts.py` (opt-in `cards` kind; opt-in `verbatim` and `lines` on `columns`) and
`src/firm_memory/deck.py` (opt-in `skeleton`, `exempt_parallel`, candidate `chain`). Defaults are unchanged, so
wave 3 K's and wave 4 R's code paths draw byte-identical pages.

Committed after the forms were written and unit-tested on fixtures, and after a handful of contents were rendered
to look at the new forms; **before** the sweep and the decks below were run.

## Why

Wave 4 R found the deck selector works but the pools are thin: 20 of 44 deck pages have one strict-valid variant,
26 of 44 have no choice of form, and only DCF pages have a redrawn form. 274 of 478 frames have no strict-valid
variant at all (wave 3 K).

## What real pages do (corpus/edgar annotations, 2,308 pages; no model calls)

Pages typed by annotated `slide_type`; form by `chart_types` (chart, table, both, neither):

| role | pages | banks | chart+table | chart only | table only | text |
|---|---|---|---|---|---|---|
| trading comps | 286 | 32 | 100 | 64 | 112 | 10 |
| precedents | 106 | 28 | 23 | 14 | 61 | 8 |
| football field / valuation summary | 97 | 26 | 52 | 20 | 22 | 3 |
| transaction overview | 87 | 29 | 2 | 5 | 58 | 22 |
| DCF | 130 | 26 | 28 | 1 | 86 | 15 |
| premiums | 14 | 10 | 3 | 0 | 11 | 0 |

Layout text mentions: comps "median" 139 of 286, "mean" 68, dashed lines 60, "bar chart" 50; precedents "median"
73 of 106, "tile" 22; overview label blocks beside bordered text panels (Morgan Stanley's key-terms rows) and
two-column tables; DCF "sensitivity" 88 of 130. So the forms below are ones real books use.

## The new forms (opt-in; each shows exactly the panel's own numbers, as written)

- **Peer columns** (comps): the comps table's last multiple column (cells like "9.6x", 4 to 16 peers, no
  negatives) as columns, one per peer, beside or under the table that stays. Dashed reference lines only from the
  table's own Median / Mean / Average rows. **Peer strip**: the same, with the table's statistics rows moved to a
  narrow transposed table (one row per metric) next to the chart.
- **Date columns** (precedents): a deal table with a date column and 5 to 20 deals; its last non-negative
  multiple or premium column as columns by announcement date. Median line from the table's own Median row, else
  from the single sibling summary column that names this column (a "(n)" count in its header must equal the deals).
- **Premia columns**: a premiums table (title, headers or most row labels name premia, VWAP, days, weeks, close
  or unaffected) with its percentage columns charted: at most 4 statistic rows become series over the periods, or at
  most 10 period rows become categories (at most 3 series). Other columns stay as a table.
- **Cards** (overview / key terms): a labelled panel of 3 to 12 terms as a grid of cards; highlight kept.
- **Ranges table** (football field): the field as a tables slide: one table of its ranges by group (basis,
  comments and callout text, low, high; alternative cases and markers as rows), reference lines as cards, the strip
  as a table. Badges and the axis are not content and are dropped.
- **Median key row**: when no result row exists, a Median row may be tinted as the key row.
- **Continuation** (dense pages): a tables slide's panels (as written, or of a single redraw) split in reading order
  across two pages, the second titled "(cont'd)", notes and source on both.
- The wave 3 K forms (projection columns, EV bridge, key row) are unchanged. A "compressed projections band"
  (projection columns beside the rest of the table) already exists as one of `candidates`' row cuts of the columns
  redraw, so it is not a new form.

Rendering rules: `columns` with `verbatim` prints each value string as written; `lines` labels sit in a column right
of the plot, the line is drawn behind bars and value labels are knocked out over it. Check rules in
`render_charts.check`: reference lines need a label and a non-negative number string; cards need 2 to 12 rows of a
non-empty label and value, `per_row` 2 or 3. Charts refuse negatives (unchanged), so a column with "(0.8x)" draws no
chart. Selection in `distinct(wide=True)`: after the best pick, a page form (table, chart, mixed, football field,
text) not yet picked ranks before new archetypes, then score; every pick stays STRICT-valid and at least
`DISTINCT` from the others.

Tests (`tests/test_compose_wide.py`): every redraw keeps the number tokens of its source; the texts drawn inside each
new chart or card group on a rendered slide are source strings as written (or "label: value" of two source strings).

## Amendment to R-rhythm (its recommendation 2)

From this protocol on, **deck repetition** is: consecutive pages whose rendered signatures have
`compose.difference < DISTINCT` (0.25), i.e. the same skeleton. **The parallel exemption is dropped**: parallel
pages (same page type) are penalised and counted like any other. In `deck.choose` this is `skeleton=True,
exempt_parallel=False` with R's weight 0.03 per repeat. R's image box-IoU measure is still reported for
comparison, as a secondary metric. R's other constants are unchanged: same-form target 0.511, weights
{same 0.02, repeat 0.03, run 0.05}, run cap 5.

## Run 1: the sweep (wave 3 K's frames)

Wave 3 K's 478 frames (`scripts/wave3_k.py contents()`: J's 47 content sets × 10 house frames, plus G's 8 specs in
their auto profile), today's renderer, `distinct(..., k=4, wide=True)`, STRICT limits. For every tables content,
continuation pairs: each split of the slide as written and of each single redraw; each half gets
`distinct(wide=True)`; a split counts if both halves have a pick.

Reported against wave 3 K (`firm-memory-wave3-k/sweep4/sweep.jsonl`, same frames):
contents and frames with at least 2 and at least 3 clearly different picks; frames with no strict-valid variant
(274 before), single-page only and with continuation; forms picked; rejection counts.

## Run 2: the decks (wave 4 R's frames)

Frames: citi, morgan-stanley and default at 1056 × 816, citi at 1600 × 900. **Pages: R's exact page lists**
(contents in order, from `firm-memory-wave4-r/decks/decks.json`). Pools: (a) R's pools (sweep4 picks) and
(b) the new wide picks of the same content in the same frame. Every pick is rendered for its signature and image.

Methods: greedy (best score per page) and DP under the amendment, for both pools.

Metrics, pooled over the four decks (and per deck):
1. pages with at least 2 strict-valid variants; pages with a choice of form (2 or more page forms among picks);
2. same-form transition rate of the chosen deck, against the real books: held-out 0.338 and all 12 books 0.425;
3. skeleton repetition: share of transitions with `difference < 0.25` (all transitions, no exemption);
   secondary: R's image box-IoU repeat rate (non-parallel, as R reported it);
4. mean page score.

**Decision.** The wider pools are called better for the deck if, under the amended DP, (i) the pooled same-form
rate is closer to the held-out books' 0.338 than with R's pools, (ii) the skeleton repetition rate is not higher than
with R's pools, and (iii) the mean page score is at most 0.02 lower. Anything else is reported as negative or mixed.

Exploratory, labelled as such wherever reported: DP with target 0.425 (all 12 books, R's recommendation 3); decks
re-assembled by R's part-B rule from the new sweep; continuation pairs as two-page candidates (`chain`, scored as
the mean of its two pages) in the DP.

Every new form's PNG is looked at before any visual claim; contact sheets go to
`<workspace>/firm-memory-wave4-v/`. No model calls.

## Amendment V1 (after run 1's first pass and its contact sheets; before any deck was run)

Looking at every new form's contact sheet (`firm-memory-wave4-v/sweep-v0/look-*.png`, the first pass) showed two defects that the
strict rules did not catch:

1. **Stretched cards.** A card grid filled whatever height its row was given, so a continued page holding only a
   few short terms became four page-sized tinted boxes, and strict scored it as full (it reads shape boxes).
   Fix: a card row grows by at most half its own text height; the rest of the slot stays empty, where the band and
   orphan rules see it.
2. **Redraw of a redraw.** In a continuation half, the table an earlier redraw left behind (the projection rows
   not charted) was redrawn again as a second, untitled single-series chart. Fix: what a redraw leaves as a table
   is marked `rest` and never redrawn again. Also, a table cut to some of its columns keeps a spanner only if all
   its columns are kept (re-indexed).

Run 1 is re-run in full with these fixes, after merging `research/benchmark-validity` (its renderer changes are
opt-in fit options plus per-row cell padding in house styles). Both passes are reported; the decks use the re-run.
Wave 3 K's distinct (wide off) is also re-run on the same renderer, so the effect of the new forms is separated
from renderer drift since wave 3 K. Nothing else changes.

## Amendment V2 (after the V results were written; before any run with it)

Wave 4 Y added `score(tables=True)`, collide's check for notes drawn over a table. At the controller's request, Run 1
(wave 4 V and K-today) and Run 2 (view (b), the 4 decks with the same pages removed) are re-run with
`limits = STRICT + tables=True`. The V1 results stay as they are. The V2 results are appended next to them, and
the decision rule is unchanged. No other change.
