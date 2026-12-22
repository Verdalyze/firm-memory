# HOR-r1 bank-chart: charts in the filing's own chart design

Protocol: [protocols/HOR-r1-bank-chart.md](protocols/HOR-r1-bank-chart.md). It was committed before any after render, with the before scores and deviation D1. Code: `src/firm_memory/chart_style.py` (opt-in), tests in `tests/test_chart_style.py`. Driver and outputs are kept outside the repo because they read real bank pages: `firm-memory-hor/r1-bank-chart/` (`driver.py`, `pages/<page>/{before,after}.{pptx,png}`, `sheets/`, `pairs/`, `check.json`, `train/`).

## Short version
- **The registered bar is not met.**
  - Mean attributes matched rose from **3.0 to 4.67 of 6** (+1.67; the bar was +2).
  - **JPM-FF stays at 2 of 6** (the bar was ≥4 on every football field).
- **The other parts of the bar are met.**
  - The other three football fields score 5, 5 and 6.
  - 0 new defects; CITI-FF's 4 collisions fall to 0.
  - 0 invented numbers.
  - The golden test and the full suite are green: 1288 passed, 6 skipped.
- **Why JPM fails.** Its real football field is vertical floating columns. No other page in that filing has range bars, so the registered rule (learn only from the same filing's other chart pages, horizontal if none) cannot recover that design. This is the main negative finding: a one-off chart design cannot be learned from the rest of its own book.
- **What moved the scores** was mostly simple, for the rule-based gains:
  - number format (`$ 15.04` for GS, `$4.55` for MS, Citi and JPM), learned per filing;
  - each value printed once in reference-line labels;
  - coloured median lines by role;
  - one colour plus category labels where the "groups" were really categories.

## Scores (by eye on the before | after | real sheets, criteria as registered; scorer not blind)

| page | 1 orient/thick | 2 fill | 3 ref style | 4 ref label | 5 values | 6 axis/grid/legend | before | after |
|---|---|---|---|---|---|---|---|---|
| GS-FF | 1 | 1 | 1 | **1** | **1** | 1 | 4 | **6** |
| MS-FF | 1 | 1 | 0 | **1** | **1** | 1 | 3 | **5** |
| JPM-FF | 0 | 1 | 1 | 0 | 0 | 0 | 2 | **2** |
| CITI-FF | 1 | 1 | 1 | 0 | **1** | 1 | 4 | **5** |
| GS-PREC | 1 | 1 | **1** | **1** | 1 | 1 | 4 | **6** |
| CITI-PREM | 0 | **1** | 0 | **1** | 1 | **1** | 1 | **4** |
| mean | | | | | | | 3.00 | **4.67** |

**Pixel checks on attribute 1** (bar thickness ÷ pitch, or column width ÷ slot):
- CITI-FF: real 0.58, ours about 0.65 after applying the grammar's 0.59.
- CITI-PREM: real 0.44, while Citi's other column charts give 0.65. It fails as the rule predicts.
- GS-FF: real 0.66. GS-PREC: real 0.66. MS-FF: real 0.65. Ours is within ±30% on each.

**Misses that remain:**
- **MS-FF, attribute 3.** The spec carries both a 4.91 and a 4.92 line (a transcription artefact; the real page shows 1M VWAP only as a label), and together they read as one solid line.
- **CITI-FF, attribute 4.** The labels are now dashed tags in the line colour and set side by side, but they are still under the plot, not above it as on Citi's page. Moving them above would mean re-laying the `columns` football field in render_pptx.py, which this experiment does not edit.
- **CITI-PREM, attribute 3.** Citi's other column charts draw solid coloured medians, but this page has a dashed black one. That is a within-filing exception the grammar cannot know.

## Grammar learned, per filing
Hold-out: test pages never used. Full field-by-field citations are in `chart_style.GRAMMARS`.
- **GS** (8 training pages):
  - Numbers: `$ ` with a space, and `x` and `%` spaced.
  - Column charts: by-group colour, solid coloured medians labelled at the line's end, bold values.
  - No range-bar page.
- **MS** (8):
  - Numbers: `$` with no space.
  - Column charts: single colour, dashed coloured mean labelled at the end, y ticks shown.
  - No range-bar page: slide 10 is tagged "football field" in the corpus metadata but is a line chart.
- **Citi** (9):
  - Numbers: `$` with no space.
  - Range bars (p12): bar 0.59 of pitch, dashed lines, labels in dashed tags, regular values outside both ends, no axis or gridlines.
  - Column charts: single colour, width 0.65, solid coloured medians labelled at the end.
- **JPM** (3):
  - Numbers: `$` with no space.
  - Column charts: paired series with a legend.
  - No range-bar page.

## How it is drawn (no render_pptx.py edit)
`chart_style.restyle` edits the spec but never a number. `numbers()` checks that the set of numeric values is unchanged.
- It builds the axis format from the data's decimals and the filing's currency sign.
- It drops a label's trailing value only where the renderer prints the same value beside it.
- It turns one-bar "groups" into a category row.
- It tags lines that span one group with that group, and a line that spans every bar as emphasis.

`chart_style.profile` sets `bar_height`.

`chart_style.post` rewrites slide 1:
- Bottom reference-line labels go side by side when there are two or more (as dashed tags for Citi). A single label stays where the renderer put it.
- Value labels get a white ground and are painted after the lines.
- Values are set regular weight where the filing's range bars use it.

With no grammar, all three functions return their input, so default output is unchanged (golden test green).

**Merge hook (one line, optional).** No edit to render_pptx.py is needed. A caller applies `restyle`, `profile` and `post` around `rp.render`, as the driver does. Wiring it into compose/pipeline would be: `g = chart_style.grammar_for(real_page)`, then `slide = chart_style.restyle(slide, g)`, `style = chart_style.profile(style, g)`, render, and `chart_style.post(pptx, g)`.

## Checks (check.json)

| page | collisions before → after | overflow | type < 6 pt | foreign number tokens |
|---|---|---|---|---|
| GS-FF | 0 → 0 | 0 → 0 | 0 → 0 | 0 |
| MS-FF | 0 → 0 | 0 → 0 | 0 → 0 | 0 |
| JPM-FF | 0 → 0 | 0 → 0 | 1 → 1 (unchanged) | 0 |
| CITI-FF | **4 → 0** | 0 → 0 | 2 → 2 (unchanged) | 0 |
| GS-PREC | 0 → 0 | 0 → 0 | 0 → 0 | 0 |
| CITI-PREM | 0 → 0 | 0 → 0 | 0 → 0 | 0 |

Two notes on the checks:
- The "before" arm re-draws AG best exactly: slide XML is byte-identical on all 6 pages.
- On MS-FF, the drawn number tokens fall from 122 to 119. Those are the duplicated values in labels, not lost content.

Two small text changes come from the renderer's label pattern:
- "Transaction Share Price $14.25" becomes "Transaction Share Price: $14.25".
- MS's line labels lose their trailing colon.

## Proxy set
`firm-memory-hor/r1-bank-chart/pairs/<page>/{ours.jpg,real.jpg}` holds 6 pairs, built with board 4's masking (`wave5_ag_board.prepared`, same masks, width ≤1400, JPEG q85):
- the board's 5 chart pages: GS-FF, MS-FF, JPM-FF, GS-PREC, CITI-PREM;
- CITI-FF, admitted because it now draws with 0 collisions. Its type is still at 0.8 scale, and its implied-value columns are still missing.

I looked at the masked MS pair. No judge was run.

## What failed / not checked
- **Bar missed:** +1.67 against +2 for the mean, and JPM-FF at 2 against ≥4.
  - The likely next step is an opt-in vertical floating-column football field (render_charts `columns` with ranges, inside a tables slide, with the summary table below).
  - Its design would have to come from somewhere other than the same filing: the bank's other books, or a human.
- **Not blind.** The author saw the six test pages before writing the protocol (disclosed there), and scored both arms himself.
- **Not done:**
  - no oracle/ceiling arm (grammar read off the test page);
  - no other bank books used as a source;
  - the training sheets for GS img004/img007, MS slides 4/8/17/24 and Citi p8/p9/p16/p17/p21 were built but not individually opened; the grammar fields cite only pages I read;
  - only the PNGs and the MS pair were looked at; the other five masked pairs were not opened;
  - PowerPoint rendering was not checked (LibreOffice only).
