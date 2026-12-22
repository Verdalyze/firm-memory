# HOR-r1 bank-chart: draw charts in the filing's own chart design (protocol)

Registered 23 December 2026, before any "after" page is rendered and before the training pages below were opened.
Write-up: `docs/research/2026-12-23-hor-r1-bank-chart.md`. Outputs (outside the repo): `firm-memory-hor/r1-bank-chart/`.

## Disclosure (read first)
Before writing this protocol the author (Opus) looked at all six test pages: the real page and the wave 5 AG "best" render
of each. Knowing what the test pages look like can leak into the extraction. Mitigations:
- the extraction rules below were written before any training page was opened;
- every grammar field records the training page it was read from; a field that no training page shows takes the
  fallback written here, never a value read off the test page;
- the "before" scores are recorded and committed before any "after" page is rendered.
The scorer is the same agent that built the renderer and is not blind to arm. This is a known bias; the bar is set
on whole attributes with written criteria to limit it. The owner-proxy in round 2 scores the pairs independently.

## Test set (held-out chart pages)
The chart pages of wave 4 Q's 20 pages: football fields **GS-FF, MS-FF, JPM-FF, CITI-FF** and column charts **GS-PREC,
CITI-PREM**. CITI-FF was excluded from board 4 as broken; it is scored here but has no proxy pair unless it now draws
without collisions. Content is Q's transcribed spec (`firm-memory-wave4-q/<page>/spec.json`), unchanged in every number.

## Training set (hold-out rule)
Per filing, the training pages are the filing's OTHER pages whose corpus metadata lists a chart (`chart_types`),
minus all six test pages and minus Q's other 14 pages. A test page never contributes to its own grammar, nor to
another test page's grammar.
- GS (0001104659-26-043531 ex99-cxiii): img004, img007, img009, img011, img012, img013, img015, img018.
- MS (0001140361-25-035726 ex16-cii): slides 4, 8, 10, 11, 12, 16, 17, 24.
- Citi (0001193125-26-362085 ex16cxxv): p8, p9, p10, p12, p16, p17, p18, p19, p21.
- JPM (0001104659-26-063825 ex99-c3): img003, img004, img010.

## Extraction rules (fixed now)
Grammar is read per filing from the training pages, by eye on the full-resolution page, with colours sampled from pixels
and snapped to the nearest colour of the page's house profile when within 0.08 (RGB Euclidean / 441.67).
- **G1 orientation.** Football field: the orientation of the filing's other football-field / range-bar pages; if none,
  horizontal (the convention). Column charts: the majority orientation of the filing's other bar charts.
- **G2 thickness.** Median of bar thickness / row pitch (range bars) or column width / slot (columns), measured in
  pixels on the training charts of the same kind; if none of the same kind, any bar chart in the filing.
- **G3 fill and outline.** Colouring scheme (one colour per method row / one colour for all / by group / reference rows
  grey), the colours, and whether bars carry an outline.
- **G4 reference line.** Dashed or solid, colour class, weight class (hairline <= 1 pt, else heavy), extent.
- **G5 reference-line label.** Position (above the plot / below the plot / at the line's end / boxed tag), content
  pattern (label then value; the value printed once), weight.
- **G6 value labels.** Position (outside both ends / above and below / inside / on top of a column), number format
  (currency sign, a space after it, decimals as in the data), bold or regular.
- **G7 axis, gridlines, legend.** Tick labels shown or not, gridlines shown or not, a legend or key shown or not.

## The six registered chart attributes and how each is scored
Each test page is scored 0/1 per attribute, ours against the real page, by eye on a before | after | real contact sheet
at full width, with these criteria. Where the real page has no instance (e.g. no reference line), ours matches only if
it also draws none.
1. **Orientation and thickness**: same orientation AND bar thickness / pitch within ±30% of the real page's ratio
   (pixel-measured on the largest bar).
2. **Fill and outline**: same colouring scheme (per row / single / by group; grey reference rows when the real page
   has them) AND the main bar hue in the same family (distance <= 0.15) AND outline presence the same.
3. **Reference-line style**: same dash (dashed vs solid) AND colour class (black or dark grey / mid grey / red /
   brand colour) for the majority of reference lines.
4. **Reference-line label**: same position class AND the value printed once (no duplication) AND the same
   number format as the real label.
5. **Value labels**: same position class AND same number format (currency sign and spacing, decimals).
6. **Axis, gridlines and legend**: tick labels, gridlines and legend each present/absent as on the real page.

## Rendering (opt-in; default off)
A new module `src/firm_memory/chart_style.py` turns a filing grammar into (a) spec-level edits that touch no number
(label text without the repeated value, colour/emphasis flags, axis format strings built from the data's own decimals),
(b) profile keys the renderer already reads (`bar_height`, `families`, `reference_family`, `reference_line`,
`numbers`, `bars`), and (c) an optional post-pass on the written .pptx shapes (e.g. remove gridlines, add outlines,
move value labels). Chart forms the renderer cannot draw may be added in `render_charts.py` as opt-in panel options.
`render_pptx.py` is not edited. With no grammar, output is byte-identical (the golden test).

## Success bar (registered)
On the six held-out chart pages:
- mean attributes matched rises by **>= 2 of 6** versus AG best;
- **every football-field page (4) matches >= 4 of 6**;
- **0 new defects**: no new collisions (`collide.collisions`), no new overflowing boxes (`wave4_w_fit.overflow`), and
  no type below 6 pt that was not below 6 pt before;
- golden renderer test green and the full suite green;
- **0 invented numbers**: every number token drawn on an after page is in the page's source spec (wave 5 AG
  `foreign` check); axis ticks that are not data are not drawn where the grammar says no axis.
A page that does not draw "after" scores its "before" values and counts as a failure for its own bar.

## Proxy set
For each test page among board 4's 17 base pages (GS-FF, MS-FF, JPM-FF, GS-PREC, CITI-PREM), our after page and the
real page masked and resampled exactly as board 4 (`wave5_ag_board.prepared`, same masks, real width capped at 1400 px,
JPEG q85) into `pairs/<page>/{ours.jpg,real.jpg}`. No judge is run here.

## Before scores (AG best against the real page; recorded before any after render)
Attributes 1–6 as above; 1 = matches.

| page | 1 orient/thick | 2 fill | 3 ref style | 4 ref label | 5 values | 6 axis/grid/legend | total |
|---|---|---|---|---|---|---|---|
| GS-FF | 1 | 1 | 1 | 0 (value printed twice) | 0 (no "$ ") | 1 | 4 |
| MS-FF | 1 | 1 | 0 (one solid, no gold) | 0 (twice; no "$") | 0 (no "$") | 1 | 3 |
| JPM-FF | 0 (horizontal vs vertical) | 1 | 1 | 0 (below plot, twice) | 0 (left/right, no "$") | 0 (no marker key) | 2 |
| CITI-FF | 1 | 1 | 1 | 0 (below plot, overlapping) | 0 (no "$") | 1 | 4 |
| GS-PREC | 1 | 1 | 0 (all grey) | 0 (twice) | 1 | 1 | 4 |
| CITI-PREM | 0 (columns 1.5x too wide) | 0 (4 colours vs 1) | 0 (solid grey vs dashed black) | 0 (twice) | 1 | 0 (legend, no category labels) | 1 |

Mean before: 18 / 36 = 3.0 of 6. The bar for after is therefore a mean >= 5.0 and each football field >= 4.

## Deviation D1 (written after reading the training pages, before any after render)
The rules above say which kind of chart G1 and G2 are read from but not G3–G7. Reading the training pages showed that
a filing's column charts and its range bars use different line and label styles (GS: solid coloured medians on column
charts, while nothing in the training set is a range bar). Clarification: **G3–G7 are read from training charts of the
same kind (range bars for football fields, columns for column charts). Where a filing has no training chart of that
kind, the renderer's current drawing of that attribute is kept.** The number format (currency sign, space after it,
space before "x" or "%") is a filing-wide property and is read from any chart or table of figures on the training
pages. The scored attributes, the criteria and the bar are unchanged.

Consequence known before rendering: only Citi has a same-kind range-bar training page (p12). JPM's filing has no other
range-bar page, so G1 falls back to horizontal and JPM-FF (vertical floating columns on the real page) cannot gain
attribute 1 under this rule.
