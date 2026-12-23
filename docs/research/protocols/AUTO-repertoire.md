# AUTO-repertoire: widen the visual repertoire (arm of AUTO-bench)

Registered 23 December 2026, before any arm code ran on benchmark frames and before any baseline-vs-arm number
was computed. Benchmark: [AUTO-bench](AUTO-bench.md) (split, measures and reference unchanged; held-out used once).
Outputs: `<workspace>/firm-memory-auto/repertoire/` (outside the repo).
No model calls.

## What was done before this file (selection step, not an outcome)

A census of the EDGAR corpus annotations (`chart_types` of every analysis page `auto_bench.real_pages()` returns)
was run to choose which forms to build. Each chart type string is mapped to one family by the first matching rule
(the rules are in `scripts/auto_repertoire.py`, `FAMILIES`, frozen with this file). Fit-half pages (1164) carrying
each family:

| Family | Fit pages | Drawable before this arm |
|---|---|---|
| bar/column | 158 | yes (columns) |
| line | 126 | yes (line) |
| stacked bar | 53 | yes (columns, stacked) |
| football field | 47 | yes |
| **combo bar+line** | **37** | **no** |
| pie/donut | 23 | yes (ring) |
| bridge | 22 | yes |
| **scatter/dot** | **18** | **no** |
| **horizontal bar** | **18** | **no** |
| area | 15 | no |
| timeline | 11 | yes |
| tornado | 10 | no |
| process/flow | 8 | no |
| gantt/calendar, org/structure, histogram, harvey balls | ≤ 4 each | no |

The three most frequent missing families are combo bar+line, scatter/dot and horizontal bar, and the benchmark
frames hold data for each (projection tables with an amount row and a % row; comps tables with two numeric columns
per company; comps and precedents tables with one multiple per entity). Area (15) is next but no benchmark frame
holds a composition time series, so it is not built. Sensitivity tables are already drawn (grid panels).

## The arm

Opt-in only (`repertoire=True` on `compose.redrawn` / `compose.distinct`; nothing changes without it). Three new
chart panel kinds, native DrawingML shapes like the other charts, each validated by `render_charts.check`:
- **`combo`**: columns for one amount row of a projection table, with a % row of the same table (margin or
  growth) as a line with point labels on its own scale. Every label prints the cell as written.
- **`hbars`**: one horizontal bar per entity for one multiple column of a comps or precedents table, longest
  first, with the table's own Median/Mean rows as dashed reference lines. Labels print cells as written.
- **`scatter`**: one point per company, x and y from two numeric columns of the same comps frame (one table, or two
  tables of the same frame joined on the exact company label), each point labelled with the company. Axis ticks are
  derived scale labels in shapes named "Tick …" (Amendment 1 of AUTO-bench treats these as not data).

Each redraw keeps the source table on the page (or its remaining rows), as the existing wide redraws do. With
`repertoire=True`, `distinct` also ranks a candidate whose chart-kind set is not yet among the picks before new
archetypes (after a new page form, as `wide` already does), so a new form can reach the k = 4 picks.
`deck.form_of` counts the three kinds as charts.

Config `repertoire` = the AUTO-bench "best" generator with `repertoire=True`; same chooser (`deck.choose`), same
fallback, same k = 4.

## Measures

Per deck-frame (a frame in one deck: 216 held-out, 224 dev):
- **Family set of a page:** football field layout; bridge; columns (stacked → stacked bar, range → football field,
  else bar/column); line; ring → pie/donut; timeline; combo → combo bar+line; hbars → horizontal bar; scatter →
  scatter/dot. Cards, tables, text: no family.
- **Practised families of a shape:** on fit-half real pages of data shape s (`auto_bench.data_shape`), the families
  carried by at least 2% of those pages and by at least 3 pages. Shapes with fewer than 20 fit pages are weak (as
  AUTO-bench V3) and reported separately.
- **M1 (primary):** share of deck-frames where at least one generated pick (not the fallback) draws a family
  practised for the frame's shape.
- **M2:** mean number of distinct practised families available per deck-frame among the picks.
- **M3:** deck-frames with at least one valid generated pick (coverage).
- Secondary (reported, not bars), on the chosen deck pages: graph share counting the new kinds; distinct kinds
  per deck; form entropy; decks whose chosen pages include a new kind; the AUTO-bench page measures (space, type,
  compactness, collisions, overflow) as `auto_bench.score` computes them.

## Hypotheses and pass bars (held-out, run once)

- **H1 (primary).** M1 rises by at least 0.05 (absolute) over the baseline, and no held-out deck has a lower
  per-deck M1 than its baseline deck.
- **H2 (exactness).** 0 invented numbers on every chosen page, dev and held-out (AUTO-bench measure). Unit tests
  show each new form prints only source strings (and "Tick" scale labels for scatter).
- **H3 (no loss).** M3 is not lower than the baseline: no frame that had a valid generated pick loses it.
- **H4 (looks right).** I Read at least 20 held-out renders that use a new kind (all of them if fewer). At most 10%
  show a visible defect (overlapping or clipped labels, marks outside the plot, an unreadable chart).
- **H5 (regression).** The golden renderer test and the full suite pass.

Verdict: **supported** if H1–H5 all hold; **partial** if H1 fails but H2, H3, H5 hold and H4 holds or M2 rises;
**not supported** otherwise.

## Dev use

The arm is built and tuned on dev decks only (soho-a, soho-b, mix-2). Held-out decks are generated once, after the
code is committed, and scored with the code of that commit.
