# Page anatomy codebook (v1, frozen 2026-12-22 before any page was coded)

Purpose: describe what is physically on a valuation page so real bank pages and
generated candidates can be compared element by element. Every item is coded
from the page image alone. No access to the spec, HTML or task facts is needed
or allowed while coding.

One record per page, one JSON object per line. Keys are the `key` column below.
When an item cannot be decided from the image, write `null` and add the key to
`hard` (a list). Never guess silently.

## Units and conventions

- "Page" = the whole slide image, including margins.
- "Content area" = page minus the outer margin and any header/footer bar.
- A "number" is any numeric token a reader would read as a value: `$12.50`,
  `8.5x`, `12%`, `FY2025E` counts as one, axis tick labels count, page numbers
  and footnote markers do not.
- A "colour" is a distinct fill hue used for data marks. Shades of grey and
  black count together as one colour only if used for data marks; text,
  axes and gridlines never count.
- Text size: judge cap height of the smallest text that is still meant to be
  read (footnotes count, watermarks do not) against page height.

## Items

| # | key | type | definition |
|---|-----|------|-----------|
| 1 | `layout` | enum | Dominant composition: `chart` (one chart, no table), `chart+table` (a chart and a table each occupying at least 15% of the content area), `table` (one or more tables, no chart), `multi_chart` (two or more separate charts, no table at 15%+), `chart+text`, `table+text` (chart/table plus a commentary text block of 15%+), `text`. |
| 2 | `chart_types` | list | Each chart kind present: `floating_bar` (horizontal or vertical range bars, football field), `bar`, `stacked_bar`, `line`, `scatter`, `pie`, `waterfall`, `none`. |
| 3 | `panels` | int | Number of visually separate content blocks (a block = a chart, table, or text box separated from others by a rule, box, background change, or a gap of 3%+ of page height). Header bar, title and footer notes do not count. |
| 4 | `series_colours` | int | Number of distinct data-mark colours across all charts (0 if no chart). |
| 5 | `ref_lines` | int | Reference lines drawn across a chart (current price, offer price, 52-week high, median line). 0 if none. |
| 6 | `ref_lines_labelled` | bool/null | Every reference line carries a text label with its value or name. `null` if `ref_lines` = 0. |
| 7 | `markers` | bool | Point markers inside a chart beyond the bars themselves: ticks, diamonds, dots for median/point estimate, value labels at bar ends do NOT count (see 8). |
| 8 | `bar_end_labels` | bool | Numeric labels printed at the ends of range bars or tops of bars. |
| 9 | `alt_ranges` | bool | A second, visually distinct range for the same row (dashed, hatched, lighter shade, outlined), e.g. "with synergies", "illustrative", "for reference only". |
| 10 | `implied_strip` | bool | A row, column or small table of implied outputs tied to the chart rows: implied share price, implied multiple, implied EV, implied premium. Football-field pages: a column of implied values or metric basis beside the bars counts. |
| 11 | `method_column` | bool | A text column or row label block that states the methodology/assumptions per row (e.g. "8.0x-10.0x FY26E EBITDA", "WACC 9-11%, TGR 2-3%"). Plain method names alone ("DCF") do not count. |
| 12 | `sensitivity_grid` | bool | A 2-D grid of values over two input axes (WACC x growth, multiple x year). |
| 13 | `grouped_headers` | bool | A table header that spans two or more columns (e.g. "EV / EBITDA" over "2025E 2026E"). |
| 14 | `summary_rows` | bool | Table rows for mean, median, high, low, or selected range. |
| 15 | `table_rows` | int | Data rows across all tables (excluding header and summary rows). 0 if no table. |
| 16 | `callouts` | int | Boxed or arrowed annotations that state a value or conclusion apart from the chart/table body (e.g. "Offer: $X", "Implied premium 35%"). Legends do not count. |
| 17 | `badges` | bool | Circled/boxed letters or numbers used as keys (e.g. (A), (1) icons tied to rows), or section-tracker tabs. Ordinary superscript footnote markers do not count. |
| 18 | `footnotes` | int | Count of distinct note entries at the bottom of the page (numbered, lettered, or separate "Note:" sentences). The source line is coded separately. |
| 19 | `source_line` | bool | A line beginning "Source"/"Sources". |
| 20 | `branding` | enum | Bank identity elements: `none`, `logo` (bank logo or name in header/footer), `bar` (coloured header/footer bar or rule in a house colour without logo), `logo+bar`. Confidentiality stamps alone = `none`. |
| 21 | `title_words` | int | Words in the page title (the headline at top). |
| 22 | `subtitle` | bool | A second line under the title giving units, date, or framing (e.g. "($ in millions, except per share)"), or a takeaway sentence. |
| 23 | `numbers` | int | Approximate count of numbers on the page (see conventions). Count exactly up to 30, then estimate to the nearest 10. |
| 24 | `min_text` | enum | Smallest legible text: `xs` (cap height < 1.0% of page height, roughly < 7pt on a 7.5in slide), `s` (1.0-1.4%, 7-9pt), `m` (1.4-2.0%, 9-11pt), `l` (> 2.0%). |
| 25 | `whitespace` | enum | Largest empty rectangle inside the content area as a share of it: `low` (< 10%), `mid` (10-25%), `high` (> 25%). |
| 26 | `palette` | enum | Overall colour use: `mono` (one hue plus greys), `duo` (two hues), `multi` (three or more hues). |

Notes on hard calls:

- Item 3 (`panels`) and item 25 (`whitespace`) are coarse by design; code the
  first reading, do not measure.
- Item 23 (`numbers`) is approximate above 30. Agreement is judged on the
  buckets 0-30, 31-60, 61-120, 121+.
- Item 11 vs item 10: a column that says "8.0x-10.0x" is a method/assumption
  (11); a column that says "$21.40-$27.90" is an implied output (10). A page
  can have both.

## Extra fields per record

- `id`: task id. `source`: `real`, `claude_html`, or `gpt_native`.
- `bank`, `slide_type`: copied from the task file after coding (not used while coding).
- `hard`: list of keys the coder found hard on this page.
- `note`: one short free-text line (optional).
