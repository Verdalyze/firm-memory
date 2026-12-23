# Slide spec v1: what the model writes, what our code draws

Inspired by ib-deck-engine (separate reasoning from layout), hire-your-mck (native PowerPoint; a receipt for every number) and many-ppt-skills (checkable bans). The model never places a pixel: it writes this JSON, `spec.check` validates it, and `render_pptx` draws native PowerPoint shapes and tables.

```json
{"spec": 1,
 "deck": {"company": "Acme Corp", "firm": "Kestrel Lane Advisory", "date": "August 2025", "status": "Preliminary draft"},
 "slides": [
  {"layout": "football_field",
   "title": "Summary of valuation analyses", "subtitle": "Implied value per share ($)",
   "axis": {"min": 3, "max": 11, "step": 1, "format": "$0.00"},
   "lines": [{"label": "Unaffected price", "value": "4.91"}, {"label": "Offer price", "value": "9.00", "emphasis": true}],
   "groups": [{"name": "Valuation methodologies",
               "rows": [{"label": "Discounted cash flow", "basis": "12.2%–13.5% WACC; 9.75x–10.75x exit",
                         "low": "8.64", "high": "10.30",
                         "markers": [{"label": "Midpoint", "value": "9.47"}],
                         "alt": {"label": "Street case", "low": "8.10", "high": "9.40"}}]},
              {"name": "For reference only", "reference": true, "rows": []}],
   "footnotes": ["..."], "source": "Proxy statement, summary of financial analyses."},
  {"layout": "tables",
   "title": "...", "subtitle": "...",
   "panels": [{"title": "Selected public companies", "kind": "table",
               "columns": ["Company", "2025E AV/EBITDA"], "align": ["left", "right"],
               "rows": [{"cells": ["Vail Resorts", "9.6x"]}, {"cells": ["Median", "13.0x"], "style": "subtotal"},
                        {"cells": ["Target", "9.0x"], "style": "highlight"}]},
              {"title": "Key terms", "kind": "labelled", "rows": [{"cells": ["Offer price", "$9.00 per share"]}]}],
   "footnotes": [], "source": "..."}
 ],
 "receipts": [{"value": "1,784", "formula": "9.00 * 198.189", "note": "equity value, $ millions"}]}
```

**Rules that `spec.check` enforces (returns a list of problems; empty means valid):**
- **Numbers:** every number shown (in cells, low/high/markers/lines, subtitles, footnotes) must either appear in the source facts, ignoring formatting ($, commas, %, x, spaces), or be listed in `receipts` with an arithmetic `formula` (numbers and + − × ÷ ( ) only). The formula is computed and must match the shown value to its displayed precision. No other numbers are allowed. "n.a." is allowed.
- **Bans (from AI-tell lists):** no title over 90 characters; no "Key takeaways", "Summary box" or similar takeaway panel; no emoji; at most 3 panels per tables slide; at most 14 rows per football field; at most 18 rows per table panel.
- **Layouts:** only `football_field` and `tables` (panel kinds `table` and `labelled`).

**Renderer contract:** `render_pptx.render(spec: dict, out: Path) -> None` writes a native 16:9 .pptx, one slide per spec slide, with editable shapes, lines and tables (no pictures). Fixed house geometry is measured from real board books in `corpus/edgar`: margins, title size and weight, a thin rule, the table style (no vertical lines, hairline row rules, right-aligned numbers, bold subtotals, a tinted highlight row), the football-field style (category bands, bars, dashed reference lines with labels, diamond markers, dashed outline boxes for alt ranges), and the footnote and source block above a footer with firm, status and page number. Colours come from a theme dict (default: two blue families plus greys), not from the model. `render_pptx.to_png(pptx: Path, outdir: Path) -> list[Path]` renders each slide with LibreOffice headless.

## Spec v2 (opt-in, `"spec": 2`)

Adds five things, measured as the largest renderer gaps against real pages (docs/research/2026-12-22-renderer-ceiling.md). The renderer honours them only when `spec` is 2. A v1 spec renders byte-for-byte as before, whatever extra keys it carries, and v1 validation is unchanged.

- **Football-field `strip`:** implied metrics under the chart, one column per axis value (Morgan Stanley p9): `{"header": "Share Price", "values": ["3", …, "11"], "rows": [{"label", "cells": [one per value], "style"?: "highlight"}]}`. Its header row replaces the tick labels. Every value must lie on the axis.
- **Table `spanners`:** `[{"label": "Premium Paid", "from": 4, "to": 5}]` puts a bold label and a rule over columns 4–5 (0-based).
- **`grid` panel:** a sensitivity grid. `{"kind": "grid", "row_header": "WACC", "col_header": "Perpetuity Growth Rate", "columns": [...], "rows": [{"label", "cells"}], "base"?: [r, c]}` draws a filled spanner, a rotated row band, and a tinted, bold base case (the centre by default).
- **`bullets` panel:** a commentary column, one bullet per row (`{"cells": [text]}`).
- **Panel `row`:** panels with the same `row` sit side by side and rows stack. Each row gets the least height it fits in, plus a share of the rest. Tables that do not fit at normal padding retry with dense row padding. All panels in the rows share one body size: the smallest any of them needs.
- **Slide `side`:** `{at: "left" or "right", width (share of the content width), panels, from, divider}` is a column of panels beside the body. With `from: N` (tables only) the rows before row N run full width and the side column sits beside the rows from N down (Citi p14: bridge beside the 2x2 grids); `divider: true` draws a dashed rule between them. Panels beside or below a football field use the chart's 8 pt type.
- **Notes:** a footnote that starts "Source:" joins the source line.

`spec.check` on v2 allows up to 6 panels per tables slide (v1: 3). The number rules apply to strip and grid cells like any other.

### Spec v2 bank forms (docs/research/2026-12-23-swarm-d-renderer.md)

- **Ratio rows:** a table row with `"style": "ratio"`, or with no style and a label starting "%", is italic with its label indented (% Growth, % Margin).
- **Badges:** slide `"badge": "A"` draws a filled circle by the title; a football-field row `"badge": "1"` draws one between band and label. The colour is the family the badge names (A or 1 = first).
- **Callout:** a football-field row `"callout": "text"` draws a boxed note above the row at the chart's right edge, pointing at its bar.
- **Cross-references:** a table panel `"marks": [[row, column], ...]` circles those body cells in red; `"mark_note": "High / Low shown on p. 9"` explains them under the table.
- **Bullets:** a bullets row `"level": 2` is an en-dash sub-point; the panel's `"divider": true` rules it off from the panel to its right.
- **Three-column football field:** `"columns": {"method", "chart", "comments"}` plus row `"comments": [str]` draws Methodology | bar | Comments (Goldman): header pills, method and basis side by side, no gridlines or ticks, square-bullet comments, reference lines labelled under the chart. A lettered row badge also sets the row's bar colour.
- **`bars` layout:** `{"layout": "bars", "format": "0.0x", "bars": [{"value", "group"}], "lines": [{"label", "value", "from", "to", "group"?, "emphasis"?}], "rows": [{"label", "cells": [one per bar]}]}`: a column per deal coloured by group, values on top, a legend, median/mean lines over a run of columns, and deal facts under the columns (Goldman precedents). `spec.check` accepts `bars` only in v2; `badge` values are not counted as numbers.

**v2 prompt (opt-in):** `make_spec(task, pack, ask, version=2, proxy_text=...)` adds the proxy's management projections section (`proxy.projections`) to the facts and asks with `spec_prompt_v2` (`SCHEMA_V2` plus a page-anatomy guide per slide type). `probe=` feeds trial-render errors into the repair round, and `role_warnings(spec, facts)` reports labelled prices whose role differs from the facts. The v1 prompt and checks are unchanged. Pilot: docs/research/2026-12-23-swarm-c-generation.md.

### Spec v2 chart panels (docs/research/2026-12-23-wave2-i-charts.md)

Five panel kinds for a v2 `tables` slide, drawn by `render_charts.py` as one group of native shapes each. They share panel rows and side columns with tables, grids and bullets; beside other panels a chart needs a `row`. Every number is a string, so the receipt rule covers it.

- **`bridge`** (waterfall: EV to equity, sources and uses, SOTP): `{"steps": [{"label", "value", "total"?: true, "emphasis"?: true}], "format"?: "0", "brackets"?: [{"label", "from", "to"}], "connectors"?: true}`. A total rises from the axis; a step floats from the running total; a negative step is "(27)". `check`: each total equals the steps since the previous total, to its displayed precision (each step rounds on its own); the running total never falls below zero.
- **`line`** (share price history): `{"x": [labels], "series": [{"name", "values", "area"?, "labels"?}], "lines"?: [{"label", "value", "emphasis"?}], "events"?: [{"at": index into x, "label"}], "axis"?: {"min", "max", "step"}, "format"?: "$0.00"}`. Reference lines are labelled right of the plot; events are numbered badges on the first series with a key at the right; `labels` puts each point's value beside it and drops the y axis. `check`: one value per x; events in order and at least 2.5% of the series apart.
- **Direct endpoints**. Set `"direct": true` on a line panel to label the two values of each named series and remove the legend. If ranks change, names appear at both ends. Use only two observations, no areas, events or reference lines. Distinct values must stay distinct at the requested precision. Tied endpoints do not fit. Use a table in that case. The default range fits the labelled data, so compare numbers rather than angles across panels.
- **`columns`** (stacked or clustered): `{"categories", "series": [{"name", "values", "labels"?: false}], "stacked"?: true, "totals"?: [one per category], "format"?: "0"}`. Clustered values sit above their bars ("n.a." leaves a gap); stacked values sit inside segments. `check`: totals only on stacked charts and equal to the segment sum, to their precision.
  - Optional `"aligned_rows": [{"label":"Growth","values":{"East":"8.2%","West":"n.a."}}]` for categories East and West. Supply one numeric string or missing marker per category, keyed by the exact unique category names. Use unique single-line labels. Set `row_position` to `above` or `below` (default). Ordinary columns only. A valid key cannot verify a transcribed amount.
  - For ordinary columns, `"lines":[{"label":"Peer median","value":"7.8x","from_category":"West"}]` starts the line at the named category and extends through the last category. Omit the key for full width. Supply the verified benchmark separately. Changing the extent does not recalculate the median.
- **`ring`** (donut): `{"slices": [{"label", "value", "emphasis"?}], "center"?: {"value", "label"}, "format"?: "0%"}`. `check`: 2 to 10 slices; percentage shares add up to 100 within rounding.
- **`timeline`** (deal chronology): `{"events": [{"date", "title", "text"?: str | [str], "side"?: "above" | "below", "emphasis"?}]}`, 2 to 10 events. `check`: each event has a date and a title.

Fit and collisions are the renderer's: each chart tries every body size down to the floor and raises ValueError if any label would overlap another, cover a line, or leave its column. The forecast revisions prompt additionally offers direct endpoint comparisons. Other slide types retain the original prompt.
