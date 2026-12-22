# Can repeated panels share a matrix?

Exploratory, 22 December 2026. **Leave the native plans unchanged.** Neither archived GPT run contained adjacent or separated table panels on the same page with even one shared nonblank first-column label. Two hand-authored sensitivity pages offer a narrower use. Several measures can share one set of axis labels in memory while keeping their own titles, units and positions on the slide.

## Native plans

Read only the final JSON specs for the same 35 assignments in two H25 GPT native runs. The [previous trace](panel-loss-probe.md) covers generation and rendering failures in the first. Each run has 23 table plans and 12 football fields. Include all plans, even those missing their rendered PNG. Compare every pair of table or labelled panels on each table page after stripping outer whitespace and ignoring case. The two-column subset includes labelled panels and tables with exactly two declared columns.

| Run | Rendered | Table plans rendered | Panels | Two-column panels | Multiple panels on page | All pairs | Two-column pairs | Pairs sharing a label |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1-native | 28/35 | 21/23 | 41 | 15 | 12/23 | 24 | 4 | 0 |
| 3-native | 27/35 | 20/23 | 44 | 16 | 15/23 | 27 | 3 | 0 |

The repeat uses the same deals. These are separate inventories of development material. Within a panel, repeated first-column entries also mislead. Assignments 3, 14, 29 and 34 in both runs contain different transactions in the same month. Assignment 19 in the repeat has multiple blanks. A date alone cannot identify a transaction. The screen does not detect synonyms, keys embedded in prose, repeated labels in charts or matches across pages.

## Reversible case

Used the [hand-written open specimens](packing-probe.md) for Select Medical image 6 and Utz image 14. Checked the sensitivity areas of both filed images against the existing v2 plans. Each three-by-three grid has WACC down and perpetuity growth across. Group only sibling grids in the same slide row with identical axis headings and unique ticks in the same order. Keep the measures in order under distinct full titles. The key within a group is the **measure, WACC and growth rate**. At the midpoint of the Goldman grids the same two rates identify three different values, a price, an EBITDA multiple and a percentage. A two-key dictionary would overwrite two of them.

| Source and grid row | Measures | Stored tick strings before → after | Values recovered by address |
|---|---:|---:|---:|
| Goldman, Select Medical, row 2 | 3 | 18 → 6 | 27/27 |
| Citi, Utz, row 2 | 2 | 12 → 6 | 18/18 |
| Citi, Utz, row 3 | 2 | 12 → 6 | 18/18 |

The [probe](../../scripts/panel_matrix_probe.py) concatenates values by measure inside each shared WACC row. After JSON serialization it slices the rows back into their original grids and compares every field. An independent address lookup checks the grouped values. All three groups matched. Seven negative controls were rejected, covering duplicate measures, crossing slide rows, mixing different WACC scales, reversed growth columns, reversed WACC rows, an explicit base-case override and a short data row. Swapping two unequal values in a grouped row failed comparison to the original, and removing one value failed reconstruction. The original is required to catch swaps.

This saves 24 stored tick strings. Both originals repeat the axes visibly. Keep the original display, including the Citi bridge beside the two grid rows. The Citi spec retains the footnote anchor on equity value per share but omits the valuation date from the firm-value grid title and formats WACC ticks differently from the image. Reconstruction preserves those limitations. The grouping helper assumes a single reviewed slide and plain grid dictionaries. It cannot verify units, dates, cash-flow basis or note meaning. No new rendering, votes, model calls or production change. A broader test would need new plans with genuinely repeated comparison keys.

## Replay

Run `.venv/bin/python scripts/panel_matrix_probe.py` with the local H25 GPT and packing archives. Two runs agreed. SHA-256 over ordered plan bytes, the two reference image hashes and sorted-key hand-authored slide JSON was `03379c7ed41080d6636180b9ad4d9729b5e63e1e3c87409528f5b14d63e26780`.

Public method search on 22 December 2026 for “tabular data reshaping unique identifier pivot Wickham tidy data row column repeated measured variables” selected [Wickham's journal article on reshaping](https://www.jstatsoft.org/article/view/v021i12) for separating identifiers and measured values. Excluded tutorials and implementation guides. The slide-row restriction is a local choice.
