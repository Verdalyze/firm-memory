# Wave 2, workstream I: chart vocabulary (bridge, line, columns, ring, timeline)

23 December 2026. No model calls. Reproduce with `env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/wave2_i.py OUTDIR`. The run reported here is in `<workspace>/firm-memory-wave2-i/` (specs, PPTX, `png/`, `report.json`).

## Summary

Five chart forms are now spec v2 panel kinds: `bridge`, `line`, `columns`, `ring` and `timeline`. They live in a new module, `src/firm_memory/render_charts.py`. `render_pptx.py` changes at one dispatch point, `_draw_panel`. `spec.check` validates them through `render_charts.check`.

Because they are panels, the charts sit beside tables, grids and bullets in panel rows and side columns, and compose.py can arrange them.

Each form has an oracle spec transcribed from a real corpus page. Each passes `check` against its facts and renders in two house styles. Of Kestrel v2's 20 page forms, 13 are now expressible, 5 partly and 2 not at all. Before this work the split was 6, 6 and 8. 795 tests pass after merging research/benchmark-validity, the golden test among them, and v1 output is unchanged.

## Native chart parts or grouped shapes

**Choice: grouped native shapes.** Each chart is one `p:grpSp` holding:

- rectangles for bars;
- `blockArc` presets for ring slices;
- `custGeom` freeform paths for series;
- text boxes for every label.

There are no pictures. A banker can select the chart as one object, ungroup it, and retype or recolour any part. What they lose is PowerPoint's "Edit Data" sheet.

Native `c:chart` parts can be built with the standard library: `make_xlsx` exists for the embedded workbook. They were not built, for two reasons:

1. **The renderer's promises would break.** A native chart hands label placement to PowerPoint, and LibreOffice places labels differently again. The renderer could then no longer promise that text fits and labels never collide, which is the rule every other panel obeys. Fit-search (`_panel_rows`) also needs a drawer that raises when a label does not fit.
2. **The change would spread.** Chart parts need slide relationships, chart XML, embeddings and content types written by `write_package`, and trial slides (`_Slide.trial/absorb`) would have to carry parts as well as XML strings. That touches `render_pptx.py` in several places that agent H is editing.

**Upgrade path.** Add a per-slide part list to `_Slide` and `write_package`. Then emit a `c:chart` alongside the group, or instead of it, with the plot area fixed by `c:manualLayout` and the data labels we already place.

## What `check` and the renderer enforce

- **Receipts.** Every chart number is a string (`check` rejects bare JSON numbers), so the existing receipt rule covers all of them: bridge steps, series points, totals, slices, reference lines, and numbers in event text.
- **Arithmetic.**
  - Each bridge total must equal the steps since the previous total, to its displayed precision. The tolerance grows by half a unit per step, because banks round each step on its own: MS's 3,812 + 324 + 406 − 27 = 4,515 is shown as 4,516.
  - Stacked `totals` must equal the sum of their segments. Moelis shows 4.5% + 1.5% as 6.1%, which is within tolerance.
  - Percentage ring shares must add up to 100. JPM's shareholder ring adds up to 99.
- **Shapes.**
  - A bridge's running total never falls below zero.
  - Line events are in order and at least 2.5% of the series apart.
  - Rings have 2 to 10 slices; timelines have 2 to 10 events.
  - Brackets lie inside the steps.
  - A chart beside other panels needs a `row`.
- **Fit and collisions (renderer).** Each chart tries every body size down to the floor. On a scratch slide it records every label box and raises ValueError if any of these happens:
  - two labels overlap;
  - a label or event badge would cover a series, the zero line or a reference line (checked every 0.02 in along each);
  - a value is wider than its column, or a stacked segment is shorter than its label;
  - ring labels cannot be stacked beside the ring.

  Ring labels and event badges first try other places: pushed apart with leaders, or lifted on a leader.

## Oracles: real page against our render

The values were transcribed by eye. Renders are at the real page's pixel size, in the bank's own style where we have one.

| form | real page (corpus/edgar/…) | our PNGs (…/firm-memory-wave2-i/png/) | by eye |
|---|---|---|---|
| bridge | `0001104659-26-120740/tm2628180d1_ex99-cviii/tm2628180d1_ex99-cviiiimg011.jpg` (MS SOTP) | `bridge-morgan-stanley-1.png`, `bridge-goldman-sachs-1.png` | Same anatomy: floating steps, blue totals, dashed brackets over the business segments, the circled 4,516, and the price table below. MS colours each step differently; ours uses one colour for increases and grey for decreases. |
| line | `0001140361-25-035726/ny20055352x2_ex16-cii/ny20055352x2_ex16-ciislide8.jpg` (MS share price) | `line-morgan-stanley-1.png`, `line-citi-1.png` | Commentary rail, price table, the line with dashed offer and unaffected lines, and 7 events. MS writes ~25 events as text on the chart; ours shows numbered badges with a key, so the plot is narrower. Prices are 50 month-end closes read off the chart, where MS plots daily closes. |
| columns (clustered) | `0001104659-26-120740/tm2628180d1_ex99-cviii/tm2628180d1_ex99-cviiiimg008.jpg` (MS plan vs consensus) | `columns-morgan-stanley-1.png`, `columns-jp-morgan-1.png` | Nearly the bank's page: a 2x2 of clustered pairs with values on top and gaps for 2029–30 consensus. Differences: the top row shrinks to a smaller size than the bottom row (its labels are wider), and there are no CAGR arrows. |
| columns (stacked) | `0001104659-26-134396/tm2630555d2_ex16-cxxv/tm2630555d2_ex16-cxxvimg017.jpg` (Moelis projections) | `stacked-citi-1.png`, `stacked-goldman-sachs-1.png` | Stacked growth with values in the segments and totals on top, beside single-series revenue and EBITDA. There is no margin diamond overlay; the margins went to a bullets panel. |
| ring | `0001104659-26-063825/tm2611054d2_ex99-c3/tm2611054d2_ex99-c3img003.jpg` (JPM concentration) | `ring-jp-morgan-1.png`, `ring-goldman-sachs-1.png` | Three rings in JPM's teal, orange, navy and purple, with circled lead shares and leaders on crowded small slices. Our rings are smaller (the label columns are reserved), and the logos are drawn as names. |
| timeline | `0001104659-25-125664/tm2534188d1_ex99-civ/tm2534188d1_ex99-civimg011.jpg` (GS company history) | `timeline-goldman-sachs-1.png`, `timeline-morgan-stanley-1.png` | Same grammar: arrow band, boxes alternating above and below with arrows, square bullets, a tinted key event, and a banner of bullets on top. GS's boxes are taller and denser; ours leave a band of white between the banner and the timeline, because panel rows give spare height to the top row. |

There is also a Kestrel-style payback line (labelled points, zero line, no axis): `kestrel12-1.png`.

## Vocabulary now: Kestrel v2's 20 forms (swarm B §5 updated)

| status | before | now |
|---|---|---|
| expressible | 6: 2, 8, 10, 13, 14, 16 | **13**: those plus 4 mix rings, 5 sensitivity bars, 6 loss bars, 9 2x2 history (columns and a labelled line; CAGR tag on the panel title missing), 12 payback line, 15 sweep and exit bridge, 18 sensitivity line |
| partial | 6: 3, 7, 9, 11, 17, 20 | **5**: 3, 7 (strip only on football fields), 11, 20 (no numbering badges on bullets), 17 (side table, not axis-aligned) |
| not expressible | 8: 1, 4, 5, 6, 12, 15, 18, 19 | **2**: 1 cover with a photo ribbon (out of scope: no pictures), 19 week-by-week calendar grid (a table with filled cells per week; the timeline is a chronology, not a calendar) |

**The page anatomy (2026-12-22).** Its six valuation page types were already drawable after swarm D. These forms add what those pages carry beside the main exhibit:

- the EV-to-equity or SOTP bridge;
- the share-price page with offer and unaffected lines;
- projection columns by year;
- ownership rings;
- the deal-background chronology.

## Gaps left, ranked

1. **"Edit Data".** Charts are shapes, not `c:chart` parts (see the trade-off above).
2. **One body size per page.** Each chart shrinks on its own, so a 2x2 can mix sizes.
3. **Annotation devices.** There are no CAGR arrows, axis titles, combined bar-and-line charts, or diamond overlays on bars.
4. **Bridge colours.** Decreases are always grey, with one colour for increases. Some banks give each step its own hue.
5. **Events.** Long event lists go into a key; MS's inline text callouts are not drawn.
6. **Model prompt.** `SCHEMA_V2` does not offer the chart kinds yet, so the frozen H25 prompts are untouched.

## Not verified

- Renders come from LibreOffice only, not PowerPoint. `blockArc` and `custGeom` are standard presets, but PowerPoint's rendering was not checked.
- Oracle values were read by eye from JPEGs. The line oracle's prices are approximations of the bank's daily series.
- The accept/reject judgements against the real pages are my eye, not a banker's.
