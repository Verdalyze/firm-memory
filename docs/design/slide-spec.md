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
- **Panel `row`:** panels with the same `row` sit side by side and rows stack. Each row gets the least height it fits in, plus a share of the rest. Tables that do not fit at normal padding retry with dense row padding.

`spec.check` on v2 allows up to 6 panels per tables slide (v1: 3). The number rules apply to strip and grid cells like any other.

**v2 prompt (opt-in):** `make_spec(task, pack, ask, version=2, proxy_text=...)` adds the proxy's management projections section (`proxy.projections`) to the facts and asks with `spec_prompt_v2` (`SCHEMA_V2` plus a page-anatomy guide per slide type). `probe=` feeds trial-render errors into the repair round, and `role_warnings(spec, facts)` reports labelled prices whose role differs from the facts. The v1 prompt and checks are unchanged. Pilot: docs/research/2026-12-23-swarm-c-generation.md.
