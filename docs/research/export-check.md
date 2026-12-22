# An extra line of padding can turn into a footnote collision

Exploratory export audit, 22 December 2026. [R07](protocols/R07-results.md) checked financial values, excluding row labels. Extend that test to every cell including labels, headers and blanks. Compare a known single-page PPTX against the actual PDF conversion using Poppler word centers in the planned cell rectangles. Ignore whitespace only. Local use for simple, unmerged native tables, with no personal votes, model calls or production approval.

## What broke

The [earlier native archive](panel-loss-probe.md) includes two GPT native runs on overlapping deals. Of the 55 available renders, 41 pages had tables. All 2,302 cells, including 681 nonlabel body cells with a digit, matched after conversion. Fourteen pages had no eligible table. This is a mechanical comparison, with no guarantee the plan contains the right facts.

Moving to the [Wave L](2026-12-23-wave3-l-fit.md) archive, 14 of 16 pages had tables. The checker reported 12 mismatches in 1,132 cells. All 12 came from the projections table of the same Evercore CoolCo task, variants 1 and 3. The final rule struck through the dated source. The mean design score could hide the defect. In particular, variant 1 had the highest archived style score of the three. The bank original is [page image 29](https://www.sec.gov/Archives/edgar/data/1944057/000114036125040576/ny20057455x1_exc8.htm), whose two charts also expose major evidence omissions. Fixing padding does not resolve those.

The styled renderer subtracted one line from the shortest row to infer margins. With every label wrapped, an extra full line of whitespace went into each row. The fix subtracts the actual line count of the tallest cell in that row before allocating padding. The regression test exercises a different two-row synthetic table with all labels wrapped.

Replayed archived spec.json, profile.json and real.jpg dimensions using compose(...,k=3,min_diff=DISTINCT) and render with the selected options. Ten of the 16 historical variant slots reproduced exactly before the fix, measured by slide XML. Six were unavailable through that composition path and are excluded from the paired test. Afterward eight remained byte-identical and only the two broken variants changed. All 582 cells on the eight table-bearing replays matched the PDF, including the two corrected tables. Visual inspection of the first variant confirmed the rule cleared the source. The original archive is untouched. The dense schedule still needs better hierarchy.

## Challenge the checker

Run from the checkout with PYTHONPATH=src:. and the local OpenAI H25 native archives. Use python -m scripts.export_stress to introduce one change per copy and convert the result with LibreOffice 26.8.1.1. All 206 attempts rendered. Comparing the unchanged source PPTX with the modified PDF flagged 35 sign changes, 35 dropped numbers, 33 distinct header swaps, 21 distinct same-row number swaps and 41 label changes. All 41 leading-space controls passed. Edits use the first eligible simple cell or pair on each page. These are deliberate corruptions on related inputs, not independent detection probabilities. A numeric sign edit adds or removes accounting parentheses. The label test changes the first character.

For a single pair use python -m scripts.table_export source.pptx converted.pdf. Arguments should point to local trusted files produced by the renderer. This script assumes one page, no rotation, and a text-bearing PDF. It reports cell indices only. It cannot detect a wrong number already present in both files, a lost receipt, a clipped glyph with its center still in the cell, or a change solely in a chart or note. Compound relationships and multiline word order require visual review.
