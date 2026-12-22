# HOR-r2 vertical-ff: chart forms the per-filing grammar could not learn

Protocol: [protocols/HOR-r2-vertical-ff.md](protocols/HOR-r2-vertical-ff.md). The rule and bars were committed before the prior pool was opened (de186a9). The prior as read was committed before any form code (2efe6d8). The form code was committed before any scored render (07eacde).

Code is in `src/firm_memory/render_charts.py` (opt-in `range` form of the `columns` panel) and `src/firm_memory/chart_style.py` (`PRIOR`, `select`, `vertical_ff`, and two new `post` passes). Tests are in `tests/test_render_charts.py` and `tests/test_chart_style.py`.

The driver, rater and outputs are kept outside the repo, because they read real bank pages: `firm-memory-hor/r2-vertical-ff/`.

## Short version
- **The registered bar is not met.**
  - Arm A (the registered selection rule) scores a **mean of 4.67 of 6**, unchanged from r1's 4.67. The bar was 5.3.
  - **JPM-FF stays at 2 of 6** (the bar was 4).
- **What is met:**
  - 0 collisions, 0 overflow and no new type under 6 pt;
  - 0 invented numbers;
  - golden and full suite green.
- **The forms work when they are chosen.** The oracle arm (each form read off the test page itself) scores **5.83 of 6**: JPM-FF goes from 2 to 6 and CITI-PREM from 4 to 6. That is a ceiling, not a result.
- **Why A fails: selection, not drawing.**
  - The cross-filing prior is 61 football-field pages from other filings, and 90% of them are horizontal. So the rule never picks the vertical form for JPM.
  - The same prior puts reference-line labels above the plot (70% of pages). That fixes CITI-FF, which got the same answer from its own filing's p12 (+1). It breaks GS-FF, whose real page labels the line below the plot (−1). The two cancel.
  - CITI-PREM's dashed black median and narrow columns appear on no other Citi column chart. The filing-first rule therefore keeps the solid coloured median, as r1 predicted.
- **Main finding.** A one-off chart design cannot be recovered from the filing's other pages, nor from a pooled bank-convention prior. For JPM's vertical football field the convention points the other way (6 of 61 pages are vertical, and 5 of those 6 come from one Evercore filing). Choosing these forms needs a signal from the user or the firm: a template, an example page or a human choice. It cannot be mined from the corpus.

## Scores
Scoring is by my own eye (Opus, the author), on contact sheets of before | A | O | real at full width. I am not blind to arm. The criteria are r1's six attributes, unchanged.

| page | before (r1 after) | A (registered) | O (oracle ceiling) | what moved |
|---|---|---|---|---|
| GS-FF | 6 | **5** | 6 | A: the prior moves "Offer: $ 16.50" above the plot; the real page has it below (attr 4 lost) |
| MS-FF | 5 | 5 | 5 | no change: its labels were already above; attr 3 still fails (4.91/4.92 lines read as one) |
| JPM-FF | 2 | **2** | **6** | A: the prior says horizontal, and the label moved above while the real one is at the line's left end (attr 4 still 0). O: vertical floating columns, values above and below, dashed offer line labelled at its left end, marker key |
| CITI-FF | 5 | **6** | 6 | A: tags above the plot, read from Citi p12 (attr 4 gained) |
| GS-PREC | 6 | 6 | 6 | unchanged (slide XML identical) |
| CITI-PREM | 4 | 4 | **6** | O: columns at 0.44 of the slot, black dashed median (attrs 1 and 3) |
| **total / mean** | 28 / 4.67 | **28 / 4.67** | 35 / 5.83 | |

**Second rater.** One `claude-opus-5-5` call per page and arm, 18 calls in all (the budget was 40). Each call saw only the attribute definitions and two unlabelled images in random order.
- Its totals are 28 (before), 27 (A) and 34 (O).
- It agrees with me on **98 of 108 cells (90.7%)**, with Cohen's **κ = 0.67**.
- 9 of the 10 disagreements are one pattern repeated on MS-FF's three identical renders. The rater gives attr 3 to MS-FF (I do not) and takes attrs 4 and 6 away (I gave them). The 10th: it gives JPM-FF before attr 5 (I gave 0).
- Under the rater, A is 27 against before at 28. It agrees on every movement A made (GS-FF −1, CITI-FF +1).

## Registered checks (check.json)

| page | collisions (before / A / O) | overflow | type < 6 pt | foreign numbers | numbers kept by restyle |
|---|---|---|---|---|---|
| GS-FF | 0 / 0 / 0 | 0 | 0 / 0 / 0 | 0 | yes |
| MS-FF | 0 / 0 / 0 | 0 | 0 / 0 / 0 | 0 | yes |
| JPM-FF | 0 / 0 / 0 | 0 | 1 / 1 / **0** | 0 | yes (O: 52 number tokens drawn vs 41; the metrics table and marker values are now on the page, all from the spec) |
| CITI-FF | 0 / 0 / 0 | 0 | 2 / 2 / 2 (unchanged) | 0 | yes |
| GS-PREC | 0 / 0 / 0 | 0 | 0 | 0 | yes |
| CITI-PREM | 0 / 0 / 0 | 0 | 0 | 0 | yes |

- The before arm re-renders r1's after pages: slide XML is byte-identical on all 6.
- Full suite: 1328 passed, 6 skipped, golden green (before the final base merge; the number after it is in the last section).

## Prior (as registered and read)
69 pool pages (75 tagged football fields minus the four test filings). 8 were dropped because they show no range chart, which leaves 61.

| | counts |
|---|---|
| Orientation | horizontal 55, vertical 6 (Evercore #26–#29 and #31, one filing; BofA #49) |
| Reference-line label | above the plot 43, below the plot 8, at the line's end 1, no line 9 |

Thumbnail sheets: `prior/pool-*.jpg`. Classification by eye on ~560 px thumbnails; a few label positions on dense pages are uncertain (#35 and #48 could be read either way). Even flipping all uncertain ones would not change either majority.

## The forms (all opt-in; no grammar = byte-identical output)
- **F1 vertical football field.**
  - `chart_style.vertical_ff` turns a `football_field` slide into a `tables` slide. The top panel is a `columns` chart with `range: true`. Below it is a table with the methods as columns: each comment "metric: value" is split at its first ": " when every method has the same metrics; otherwise the comments go in whole.
  - `render_charts._range_columns` draws the panel:
    - one floating column per method, under a header pill;
    - the high above the column and the low below it, both clear of the diamonds;
    - diamonds for markers, with a key at the left when a method has 3 or fewer, otherwise labels beside the diamond on alternating sides;
    - dashed horizontal reference lines labelled at their left end;
    - no axis, ticks or gridlines: the scale runs over the data, so no non-data number is printed.
  - `render_charts.check` validates `range` panels: two series, low ≤ high, markers per category.
- **F2 narrow columns and dashed black median.** `chart_style.post` works on a `bars` slide. It narrows each column about its centre to the grammar's share of the slot, and it re-strokes medians as dashed and/or black, with black labels.
- **F3 labels above the plot.** `chart_style.post` works on a `columns` football field. It moves the reference-line labels from under the rows to a tier just under the chart header, and starts each line below its label.
- **Selection.** `chart_style.select(g, oracle=None)`:
  - It takes the filing's own range-bar page first (`range.label_pos`, now recorded for Citi p12), else `PRIOR`.
  - `oracle` overrides fields with values read off the test page.
  - `GRAMMARS` is not mutated. r1's behaviour stays available by passing the plain grammar, and the r1 tests still pass.
- **render_pptx.py is untouched.** F1 needs no renderer hook because it is a slide conversion into existing `tables` panels.

## Outputs (`<workspace>/firm-memory-hor/r2-vertical-ff/`)
- `sheets/<page>.jpg`: before | A | O | real contact sheets. All six were opened and looked at before scoring.
- `pages/<page>/{before,A,O}.{pptx,png,json,spec.json}` and `pages/<page>/ours.png` (arm A, unmasked).
- `manifest.json`: `[{page, ours_png, real_png}]` for round-3 graded scoring. `real_png` points at `r1-bank-chart/pairs/<page>/real.jpg`.
- `check.json`, `rater.json` (raw second-rater answers and order), `scores.json` (author scores, agreement, disagreements), `prior/`, `driver.py`, `rater.py`.

## What failed / not checked
- **Bar 1 (mean ≥ 5.3) and bar 2 (JPM-FF ≥ 4) fail in arm A.** Both were foreseeable once the prior was read, and that is recorded in the protocol before any render. The forms are not the bottleneck: the selection signal is.
- **GS-FF regressed by one attribute in arm A.** The prior's "above the plot" label overrode a drawing that already matched. A prior that is right 70% of the time costs points on the other 30%, so it should not override a filing that already shows its own convention elsewhere. GS shows none for range bars, which is why the rule applied it.
- **Oracle-arm cosmetics** (not part of the score):
  - in JPM-FF O, the broker diamonds are drawn in the column's own colour, so they nearly vanish on the orange column;
  - the metrics table is not aligned under the columns;
  - CITI-PREM O keeps bold values where Citi sets them regular.
- **CITI-FF A:** the moved "Transaction Share Price" tag sits just above the first Assumptions bullet and nearly touches it. The collision check passes.
- **Not checked:**
  - PowerPoint rendering (LibreOffice only);
  - whether the forms help on any page other than these six;
  - whether the owner notices the difference (no board was run);
  - the scorer is not blind, and the second rater is a model, which earlier waves found does not track the owner;
  - the prior is pooled across banks. A bank-level prior for JPM was not possible because the corpus has no other J.P. Morgan filing, and no new filings were fetched.
