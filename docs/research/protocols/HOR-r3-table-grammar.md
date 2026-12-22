# HOR-r3 table-grammar: draw tables in the filing's own table grammar (protocol)

Registered 23 December 2026. Committed before any "after" page is rendered and before any training page below is opened.
Write-up: `docs/research/2026-12-23-hor-r3-table-grammar.md`. Outputs (outside the repo, because they read bank pages):
`firm-memory-hor/r3-table-grammar/`.

## Why
Board-4 judges tagged "table style" on 88 of 120 views and "spacing" on 89, yet no arm has targeted tables. HOR-r1
bank-chart read each filing's chart design from its other chart pages (+1.67 of 6). This round does the same for tables.

## Hypothesis
Reading each book's table grammar from its OTHER table pages, and applying it as an opt-in style pass, raises the
matched table attributes on the board-4 table pages by >= 2 of 7 on average, with no new defect and 0 invented numbers.

## Disclosure (read first)
The author (Opus) has looked at all 13 test pages: the real page and the baseline render, to score "before" below.
Knowing the test pages can leak into the grammar. Mitigations, as in HOR-r1:
- the extraction rules are written here before any training page is opened;
- every grammar field cites the training page(s) it was read from; a field no training page shows keeps the
  renderer's current drawing (no value is read off a test page);
- before scores are committed here before any after render.
The scorer built the pass and is not blind. A second rater (below) is registered to bound that bias.

## Test set (13 pages)
Every page of the HOR-r2 integrate-tells manifest whose layout is `tables` (board 4's 17 base pages minus the four chart
pages and CITI-PREM), plus EV-DCF (named in the brief; outside board 4's base set, now drawing at scale 1.0):
GS-DCF, MS-DCF, MS-PREC, JPM-COMPS, JPM-DCF, CV-COMPS, CV-DCF, CV-PREC, EV-PREM, EV-DCF, KR-COMPS, MO-PREM, MO-DCF.
CITI-DCF still does not draw and is excluded. Content is wave 4 Q's transcribed spec, unchanged in every number.

## Baseline ("before" = r2-combined)
AG best + r1 board4-tells keys + r1/r2 chart grammar + HOR-r2 integrate-tells keys, i.e. the HOR-r2 `r2.py` "after"
arm, re-drawn on `hor-r3-base` (9b8ab15). The 13 re-drawn PNGs are byte-identical to HOR-r2's after PNGs (checked).
"After" = before + `table_style.profile(prof, g)` + `table_style.post(pptx, g)`, with `g` the book's grammar.

## Unit of style: the book
A grammar is read per book (the exhibit folder in the corpus: one deck), since swarm E found style consistent within
a filing's deck, and two of the test filings (EV, MO) hold more than one book whose tables differ.

## Training set (hold-out rule, fixed now)
Per test book: the book's other pages whose corpus metadata `chart_types` names a table, minus all 20 wave 4 Q pages;
if fewer than 3, the same accession's other books of the same bank; evenly spaced, up to 4 (`train.py`).
- GS (ex99-cxiii): img002, img007, img012, img014.
- MS (ex16-cii): slides 10, 17, 22, 3.
- JPM (ex99-c3): img002, img008, img010, img011.
- CV book 1 (d847314dex99c3; CV-COMPS, CV-DCF): g00g05, g00g06, g00g07, g00g10.
- CV book 2 (d81410dex99c6; CV-PREC): p10, p15, p23, p5.
- EV-PREM (exc10 holds 2 table pages, so accession-wide): exc8img04, exc4img18, exc6img03, exc10img19.
- EV-DCF (exc4): img06, img17, img24, img33.
- KR (ex99-c1_bright): 009, 013, 021, 027.
- MO book 1 (exc7; MO-PREM): img05, img25, img45, img65.
- MO book 2 (exc12; MO-DCF): img04, img05, img06, img08.

## Extraction rules (fixed now)
Read by eye on the full-resolution training pages, colours sampled from pixels. For each field, the value shown by the
majority of the training pages that have a table showing it; a tie, or no training page showing it, keeps the
renderer's current drawing.
- G1 header ground: none, or a filled band (colour).
- G2 header text: colour and weight.
- G3 header rule: none / continuous / one segment per column (white gaps); colour; hairline (<= 1 pt) or heavy.
- G4 body rows: none / hairline rules (colour) / banded fills (colour).
- G5 vertical rules: none / at column-group boundaries / between all columns.
- G6 summary rows (totals, averages, medians): fill (colour or none), rule above (yes / no), outlined box (yes / no),
  bold (yes / no).
- G7 number alignment: right / centred.

## Rendering (opt-in; default off)
New module `src/firm_memory/table_style.py`, mirroring `chart_style`:
- `grammar_for(page_path)`: the book's grammar, or None.
- `profile(prof, g)`: sets STYLE['table'] keys render_pptx already reads (header_fill, header_color, header_bold,
  header_rule, row_rule, band_fill, subtotal_fill, key_fill, subtotal_bold).
- `post(pptx, g)`: edits the written slide's table XML (frames named "Table: ..."): segmented header rules, vertical
  rules, rule above / outline round summary rows, centred numbers. Never a cell's text.
With g None both return their input (golden test green). Grids (sensitivity tables) are not touched. render_pptx.py,
chart_style.py, compose.py, generate.py, spec.py, style_extract.py and hor_proxy.py are not edited; a change that
needs a renderer hook is recorded as a hook, not built.

## The seven scored attributes
Scored 0/1 per page on the page's main table (the table panel with the most rows on our page) against the same
content on the real page, by eye on a before | after | real contact sheet with zoomed crops.
1. **Header ground**: the column-header row filled or not as on the real page; if filled, same colour family.
2. **Header text**: same colour class (white / brand colour / black-dark grey) AND same weight (bold / regular).
3. **Header rule**: rule under the column header present or absent as on the real page; if present, same colour
   class (black-dark / grey / brand colour), same weight class (hairline / heavy) and same form (continuous / one
   segment per column).
4. **Body rows**: same separation class (none / hairline rules / banded fills; a uniformly tinted block counts as none).
5. **Vertical rules**: present or absent as on the real page.
6. **Summary rows**: the same cues as the real page's: fill (and its colour family), rule above or outlined box, bold.
   Where neither table has a summary row, a match.
7. **Number alignment**: numbers right-aligned or centred as on the real page.

## Before scores (r2-combined against the real page; recorded before any after render)

| page | 1 ground | 2 head text | 3 head rule | 4 body | 5 vertical | 6 summary | 7 align | total |
|---|---|---|---|---|---|---|---|---|
| GS-DCF | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 7 |
| MS-DCF | 1 | 1 | 1 | 1 | 0 (real: rule after 2Q 2025) | 1 | 1 | 6 |
| MS-PREC | 1 | 1 | 1 | 1 | 1 | 0 (real: stats rows in the table, light blue) | 1 | 6 |
| JPM-COMPS | 1 | 1 | 0 (grey vs black) | 0 (real hairlines) | 1 | 0 (green vs per-region pastels) | 0 (real centred) | 3 |
| JPM-DCF | 0 (real TV header cell green) | 1 | 1 | 1 | 1 | 1 | 1 | 6 |
| CV-COMPS | 1 | 0 (green regular vs black bold) | 0 (black full vs blue segments) | 0 (real banded grey) | 1 | 1 | 1 | 4 |
| CV-DCF | 1 | 0 (green regular vs black bold italic) | 0 (black full vs blue segments) | 1 | 0 (real rule before Terminal Year) | 0 (real outlined boxes) | 1 | 3 |
| CV-PREC | 1 | 0 (blue regular vs black bold) | 0 (black full vs blue segments) | 0 (real hairlines) | 1 | 0 (real outlined box) | 0 (real centred) | 2 |
| EV-PREM | 1 | 1 | 0 (black full vs blue segments) | 1 | 1 | 0 (real grey, outlined) | 0 (real centred) | 4 |
| EV-DCF | 1 | 0 (blue vs black) | 0 (full vs black segments) | 1 | 1 | 1 | 1 | 5 |
| KR-COMPS | 0 (real light grey band) | 0 (navy/green bold vs dark regular) | 0 (heavy dark vs grey hairline) | 1 | 1 | 0 (bold vs regular) | 1 | 3 |
| MO-PREM | 0 (real navy band) | 0 (black vs white) | 0 (rule vs none) | 1 | 0 (real rules between columns) | 1 | 1 | 3 |
| MO-DCF | 0 (real navy band) | 0 (black vs white) | 0 (rule vs none) | 1 | 1 | 0 (real grey fill, no rule) | 1 | 3 |

Mean before: 55 / 91 = **4.23 of 7**. The after bar is therefore a mean >= 6.23.

## Success bar (registered)
1. Mean matched attributes on the 13 pages rise by **>= 2.0 of 7**.
2. **>= 70%** of the 13 pages (>= 10) gain >= 1.
3. **0 new defects** on all board-4 pages drawn (the 13 here; the other pages are not touched by the pass): no rise in
   collisions (`collide.collisions`, also `tables=True`), overflow (`wave4_w_fit.overflow`), wrapped cells; no fall in
   type share or least share.
4. **0 foreign number tokens** (wave 5 AG `foreign` against Q's source spec), and the drawn-number check used by r1/r2.
5. Golden byte-identical test and the full suite green.
A page that does not draw "after" scores its before values and counts as a failure for (2).

## Second rater (registered)
`claude-opus-5-5` via `firm_memory.llm.ask`, one call per page and arm (13 x 2 = 26 calls, cap 40), blind to arm and
order: two images (ours, real) in random order named a.png / b.png, asked to score the same seven attributes 0/1 on
the main table. Reported: its before and after means, and agreement and Cohen's kappa with the author over the 182
page x arm x attribute cells. The rater does not decide the bar; it bounds the author's bias.

## Secondary (report only)
If HOR-r3-bankmade-reward's scorer exists, write `manifest.json` ([{page, ours_png, real_png}]) of the after pages
for later scoring. It is not run here.

## Results (appended 22 Dec 2026, after the after renders; nothing above was edited)

One implementation bug was found on the first after render and fixed before scoring: for "segments" the profile had
set `header_rule` to null, and the renderer draws the rule above subtotal rows in the header rule's colour, so those
rules fell back to the theme colour (EV-DCF's black total rules turned blue). The profile now keeps the grammar's rule
colour and weight, and the post-pass alone clears the header cells' border. All 13 pages were re-rendered; the scores
below are on that render.

| page | 1 | 2 | 3 | 4 | 5 | 6 | 7 | after | before | gain |
|---|---|---|---|---|---|---|---|---|---|---|
| GS-DCF | 1 | 1 | 1 | 0 (hairlines added; real none) | 1 | 1 | 0 (centred; real right) | 5 | 7 | -2 |
| MS-DCF | 1 | 1 | 1 | 1 | 0 | 1 | 1 | 6 | 6 | 0 (PNG byte-identical) |
| MS-PREC | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 6 | 6 | 0 (PNG byte-identical) |
| JPM-COMPS | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 5 | 3 | +2 |
| JPM-DCF | 0 | 1 | 0 (black; real grey 798881) | 0 (hairlines added; real none) | 1 | 1 | 1 | 4 | 6 | -2 |
| CV-COMPS | 1 | 1 | 1 | 0 | 1 | 0 (tint + rule; real grey box) | 1 | 5 | 4 | +1 |
| CV-DCF | 1 | 1 | 1 | 1 | 0 | 0 (tint + rule; real boxes) | 1 | 5 | 3 | +2 |
| CV-PREC | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 7 | 2 | +5 |
| EV-PREM | 1 | 1 | 0 (black; real blue segments) | 1 | 1 | 0 (grey, no box) | 0 | 4 | 4 | 0 |
| EV-DCF | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 7 | 5 | +2 |
| KR-COMPS | 0 | 1 | 1 (5D6B74 hairline vs real 808080: judged grey) | 1 | 1 | 0 | 1 | 5 | 3 | +2 |
| MO-PREM | 0 | 0 | 1 | 1 | 0 | 1 | 1 | 4 | 3 | +1 |
| MO-DCF | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 7 | 3 | +4 |

- Mean after 70 / 91 = **5.38** (before 4.23): **+1.15**. Bar 1 (>= +2.0) **fails**.
- Pages gaining >= 1: **8 of 13** (62%). Bar 2 (>= 10) **fails**. Two pages lose 2 each (GS-DCF, JPM-DCF).
- New defects: **0** (collisions, collisions with tables, overflow, wrapped, share, least identical before and after
  on all 13). Bar 3 passes.
- Foreign number tokens: **0** on both arms; drawn-number counts identical per page. Bar 4 passes.
- Golden test and full suite: green (bar 5 passes).
- Second rater (claude-opus-5-5, blind, 27 calls: one call returned two JSON objects and was re-run; one answer
  corrected itself in prose and its final object was kept): before 57 / 91 = 4.38, after 63 / 91 = 4.85 (**+0.46**),
  6 of 13 pages gain. Agreement with the author on 182 cells **75.3%**, Cohen's kappa **0.44**. The rater scored the
  byte-identical MS-DCF pair differently between arms (+1), so its per-page noise is at least one attribute.
- Secondary: `manifest.json` written for 12 of the 13 pages (EV-DCF has no r1 real-image pair); not scored.

**Verdict: not supported.** A per-book grammar read from the book's other pages moves the matched-attribute count
by about one attribute, not two; within-book variation costs GS-DCF and JPM-DCF two attributes each.
