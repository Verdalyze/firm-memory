# Where a spreadsheet style belongs

Exploratory replay, 23 December 2026. The [masking study](vintage-masking.md) showed that moving styles among cells can preserve the entire distribution. We asked whether matching positions would detect this corruption without misclassifying simple spacer insertions. A competing explanation is that absolute addresses already suffice when workbooks have stable structures.

## Paired measurements

Use all 18 fiscal 2026 Q1–Q3 [V02 workbooks](protocols/V02-sources.csv) and their 18 corresponding 2025 editions. Offline XML only. No formulas calculated and no external links opened. Retain visible worksheets with at least 20 populated visible cells. The style tuple consists of font and bold/italic flags, half-point size, ink and fill records. Compare joint tuples as a multiset, at exact addresses or by ordinal among occupied rows and columns. Score twice the matching count divided by combined cell count, in percent. Average sheets within each book, then books equally.

| Change | Sheets | Unpositioned | Address | Occupied rank |
|---|---:|---:|---:|---:|
| Neutral payload marker | 334 | 100 | 100 | 100 |
| Shuffle styles | 334 | 100 | 34.68 | 34.68 |
| Swap top and bottom bands | 334 | 100 | 82.07 | 82.07 |
| Insert empty row | 334 | 100 | 71.05 | 100 |
| Insert empty column | 334 | 100 | 61.27 | 100 |
| Insert both | 334 | 100 | 43.90 | 100 |
| Insert row containing one styled cell | 334 | 99.55 | 70.75 | 75.03 |
| Insert column containing one styled cell | 334 | 99.55 | 61.05 | 63.65 |
| Prior-year same-name worksheet | 245 | 68.06 | 55.91 | 57.91 |

Insertions shift coordinates at the middle occupied axis. The sparse variant copies the first cell's style into the gap on the opposite axis' first occupied line. Blocks swap aligned occupied cells between first and last quarter-sized row bands. One swap changed nothing.

At a diagnostic cutoff below 95, both position methods identified 651/667 nontrivial swaps and shuffles, 97.6% sensitivity. Among 1,337 negatives including markers, empty insertions and the unchanged swap, address matching raised 1,002 false alarms. Occupied rank raised none. Precision in this constructed mix was 39.4% and 100% respectively. The unpositioned method never alerted. At 90, the position methods detected 554 changes, at 100 all 667.

**One occupied cell breaks the apparent robustness.** The separately implemented sparse insertions reproduced rank alerts on 333/334 row cases and 334/334 column cases. These challenge cases and actual revisions were excluded from the synthetic precision calculation. Rank erases blank padding and may miss meaningful changes to breathing room.

## Transfer to real revisions

Exact sheet names within a publisher, series and fiscal quarter paired 245 of 334 current and 340 prior eligible worksheets. All 18 book pairs contributed. Rank improved agreement on 69, tied on 158 and worsened it on 18. Below 95 were 194 rank scores and 193 address scores. Real revisions have no ground-truth equivalence labels.

| Issuer | Paired | Unpositioned | Address | Occupied rank |
|---|---:|---:|---:|---:|
| BASF | 12 | 94.1 | 82.9 | 77.7 |
| Eni | 48 | 92.2 | 71.1 | 76.4 |
| Mercedes-Benz | 71 | 3.2 | 2.8 | 3.1 |
| OMV | 55 | 80.0 | 62.3 | 64.9 |
| Repsol | 32 | 39.2 | 18.7 | 27.6 |
| Siemens | 27 | 99.7 | 97.6 | 97.6 |

Repsol Q2 Operating Indicators (II) changed its third occupied column from F to G. Address agreement was 18.00, rank 93.71. BASF Q3 Balance sheet moved the other way, from 96.65 by address to 69.27 by rank. Mercedes Q2 Stock Market changed a common face from MB Corpo S Text to MB Corpo S Text Office Light. Strict tuple equality penalizes font records even when a human might accept the substitution.

Run `python -m scripts.excel_style_position corpus/research/vintage-position/new-run` and `python -m pytest -q tests/test_excel_style_position.py tests/test_design_vintage.py` in the project environment. Use a new output directory each time. The loader checks the committed V02 CSV digest and each file in the local `corpus/research/vintage-replica/excel/paths.json` map. Pass `--mapping` for a different local map. A replay reproduced all four original JSON files byte for byte. Tests address XML visibility, masking and perturbations. Number formats, borders, conditional rules, formula meaning, rendered geometry and anonymization remain untested. Next, align section boundaries around inserted labels, with an independent penalty for whitespace changes. Keep both position measures diagnostic pending human review of actual revisions.

## Follow-up on a single populated insertion

A separate local probe tried every possible skip when occupied dimensions differed by exactly one row or column. It maximized matching ranked style assignments, keeping all inserted cells in the denominator. On 500 synthetic grids an independent exhaustive calculation agreed on the score and number of tied positions. Both sparse-insertion arms averaged 99.55 with zero alerts among 668. Inserting a sparse axis after shuffling styles still flagged 668/668. Three consecutive inserted axes defeated the one-gap assumption in all 668 cases. On actual revisions, only 64/245 pairs qualified and 41 of those had multiple optimal gap positions. Mean agreement rose from 57.91 to 60.03.

A decisive counterexample limits this approach. Duplicate the middle occupied row or column, then change the first populated cell's style on the original. The algorithm can skip the corrupted original instead of the clean insertion. All 668 cases scored exactly as highly as a clean duplicate, including 649 with a unique optimum. In 138 cases this crossed from below 95 under known correspondence to at least 95. A unique answer cannot establish role identity. Preserve an independent row or column identifier before assigning trust to an alignment. Local exploratory scripts and results remain under `corpus/research/vintage-position/alignment/`.
