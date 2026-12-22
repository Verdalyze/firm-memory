# Z-table-style: per-filing table micro-style from page pixels (wave 4 Z)

Registered 23 December 2026 on branch `wave4-z`, before any evaluation page was measured by the extractor, before
any hand label was written, and before any before/after render. Driver: `scripts/wave4_z_table.py`. Outputs:
`<workspace>/firm-memory-wave4-z/`.

## Question

Wave 4 P found the gap to the real book is inside the panels (row shading, header style, weight and italics per
row role, table width, number format). Can these be measured per filing from the pixels (and stored text) of some
table pages, and do they hold on another table page of the same filing? Applied in `render_pptx`, do they bring
our redraws of real pages closer to the originals?

## Attributes (what a hand label records, per page; "main table" = the table with the most body rows)

| id | attribute | labels |
|---|---|---|
| A1 | header fill behind the main table's column headers | none / light / dark (dark: text on it is white or near white) |
| A2 | rule directly under the main table's column headers | none / thin / thick (thick: at least 2 px at the page's own resolution, or visibly heavier than the body rules) |
| A3 | separation of the main table's body rows | none / rules (lines between most rows) / banded (alternating fill) |
| A4 | a tinted fill behind one or more body rows of any table (averages, totals, key row, group label) | yes / no |
| A5 | some body rows bold while others in the same table are regular (subtotals, totals, means) | yes / no |
| A6 | some body rows set in italics (ratio rows, memo rows) | yes / no |
| A7 | some row labels indented against others in the same column | yes / no |
| A8 | the main table spans at least 90% of the content width (margin to margin) | yes / no |
| N1 | negative numbers | parens / minus / none seen |
| N2 | dollar sign in a currency column | all rows / first and total rows only / none seen |

Hand labels are written for all evaluation pages, from the page image at full resolution (zoomed crops allowed),
before the extractor is run on any evaluation page, and committed in `docs/research/2026-12-23-wave4-z-table.md`
(or a labels file beside the driver) in a commit that precedes the evaluation run.

## Evaluation pages (fixed now; 21 pages, 15 banks)

Wave 4 Q's 14 table pages (keys and paths in `scripts/wave4_q_teardown.py`): GS-DCF, MS-DCF, MS-PREC, CITI-DCF,
JPM-COMPS, JPM-DCF, CV-COMPS, CV-DCF, CV-PREC, EV-PREM, EV-DCF, KR-COMPS, MO-PREM, MO-DCF.

Seven more, one per filing, chosen with `random.Random(20261226).choice` among the filing's pages whose stored
`chart_types` mention a table (pages under `corpus/edgar/`):

| key | bank | page |
|---|---|---|
| HL | Houlihan Lokey | 0001104659-26-120740/tm2628180d1_ex99-cii/tm2628180d1_ex99-ciiimg011 |
| CIBC | CIBC | 0001213900-26-123393/ea031294901ex99-civ/ea031294901_ex99-c6img38 |
| BARC | Barclays | 0001213900-26-114469/ea030984401ex99-c2/ea030984401_ex99-c2img13 |
| PJT | PJT Partners | 0001193125-26-067535/d95008dex99cii/g95008ex99_c2p27g1 |
| LE | Leerink Partners | 0001104659-26-134396/tm2630555d2_ex16-cxxi/tm2630555d2_ex16-cxxiimg020 |
| PWP | Perella Weinberg | 0001140361-26-039675/ny20082659x2_ex99-c6/ny20082659x2_ex99-c6img7 |
| JEF | Jefferies | 0001213900-26-123393/ea031294901ex99-cviii/ea031294901_ex99-c10img5 |

A page that turns out to hold no table is reported and dropped, not replaced.

**Fit pages.** For each evaluation page: up to 6 other table pages (stored `chart_types` mention a table) of the
same book (exhibit folder), evenly spaced; if fewer than 3, other books of the same accession and bank. Never the
evaluation page itself.

**Development pages** (thresholds are set on these only; no evaluation page is opened by the extractor during
development): table pages of Moelis cxix (0001104659-26-134396), Morgan Stanley cvii (0001104659-26-120740),
Goldman Sachs cii (0001104659-25-125664), Solomon (0001193125-25-230454), Jefferies cvii (0001213900-26-123393),
William Blair cviii (0001193125-26-377697). The extractor is frozen (commit recorded) before the evaluation run.

## Measures and criteria

**1. Attribute agreement (primary).** For each evaluation page and attribute, the label predicted by the filing
profile (fit pages only; A1-A8 from pixels, N1-N2 from the fit pages' stored text) against the hand label.
Pooled agreement over all page × attribute cells where the hand label is defined.

- **Supported** if pooled agreement ≥ 0.75 **and** it beats the majority-label baseline (each attribute's most
  common hand label, predicted for every page) by ≥ 0.10.
- Per attribute: agreement reported; an attribute below 0.70 is reported as "not reliable" and is not switched on
  by default in any profile built from it.
- Secondary (descriptive): the per-page detector run on the evaluation page itself against the same hand labels
  (detector error vs within-filing variation).

**2. Before/after layout distance (on wave 4 Q's 20 transcribed pages).** `fidelity.layout_distance` of our render
to the real page, as wave 4 Q measures it (`wave4_q_teardown.measures` / `residuals`). Style % is not used.

- Before: Q's "after" arm (the spec as transcribed, profile with `house.teardown` fixes, Q's scale search), redrawn
  with this branch's code.
- After: the same, with the extracted table fields (fit pages as above, the target never among them) written over
  the profile's `table` and `numbers` sections. Hand profiles are overridden too; nothing else changes.
- **Supported** if, over the pages drawn in both arms, the median paired difference (after − before) is ≤ −0.005
  **and** more pages get closer than farther (a change under 0.002 counts as a tie). Guard: no page that draws
  before may fail to draw after; a failure counts against.
- Secondary: Q's `fill` and `rules` defect counts before and after; the same on auto-profile pages only.

## Not in scope

No model calls are planned (at most 10 Sonnet calls if a page must be transcribed; none is expected). No judge,
no human preference. Contact sheets real | before | after are produced and looked at; eye calls are the agent's.
