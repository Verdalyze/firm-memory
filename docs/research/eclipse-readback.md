# When the export moves the rows

One forecast, repeated exports, 22 December 2026. The period columns were stable but PowerPoint's stored row boxes and the PDF's baselines diverged. The first version's last cash flow label sat above the text below it with almost no gap. Reducing the specified row heights made a naive transcription check substantially worse even after the visible contact was fixed.

Using the [single-table diagnostic](../../scripts/label_readback.py), compare the same PDF words in two ways. Keep the native x boundaries. For y use either native boxes or the midpoints between successive unique rendered row labels. Match each visible amount exactly, signed and formatted, to its own native row and year. Exclude empty cells and headings. The 102 amounts are 16 rows of six and six growth rates. In both first and revised PowerPoints the ordered list matches the financial tokens in [William Blair page 14](https://www.sec.gov/Archives/edgar/data/703604/000119312526377697/d75849dex99cviii.htm), from revenue through unlevered free cash flow.

| Export | Native rectangles | Rendered labels |
|---|---:|---:|
| First | 90/102 | 102/102 |
| Reviewer revision | 38/102 | 102/102 |
| Grouped, centered, tighter margin (grid3) | 38/102 | 102/102 |
| Narrow labels (grid, grid2) | 32/102 each | abstain on both |

The last two attempts wrap labels. Abstention sends these to review. All rows must have a unique, single-line label in order. The code never uses an expected amount to locate a row. A synthetic amount swap still fails both changed cells. The fixed-box score remains useful as a warning about displacement. Matching text alone cannot prove visibility through overlays or acceptable typography. These are related exports of one table, with no independent estimate of generalization. Keep R07 results frozen.

Run from the repository root with Poppler installed. Supply the common file stem of a local PowerPoint and PDF pair.

```python
from pathlib import Path
from scripts.r07_readback import assign, cells, words
from scripts.label_readback import align_rows

stem = Path("corpus/research/one-slide/first/first")
native = list(cells(stem, 1, include_labels=True))
pdf = list(words(stem, 1, 0))
for boxes in (native, align_rows(native, pdf)):
    observed = [r for r in assign(boxes, pdf) if r[0] == "value" and r[3]]
    print(sum(r[3] == r[4] for r in observed), len(observed))
```
