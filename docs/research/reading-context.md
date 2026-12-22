# Can we check small labels without changing the design?

Exploratory study, 22 December 2026. A decimal can disappear in two matching OCR reads. At 480 pixels wide, two reads agreed on $1001 where the page says $100.1. At three larger widths combined, we recovered 124 of 125 labels and flagged the remaining 0.5 for review. This is a diagnostic for exported pages. It does not measure human reading or justify shrinking type.

## Setup

Use the [four operating exhibits](exhibit-focus-transfer.md) in their original order. We first verified the 125 ground-truth positions against the PDF. The counts are 23, 45, 21 and 36. Each render starts from the PDF at the stated page width. Tesseract 5.5.2 uses page segmentation mode 6. Match token centers to the nearest known box within its half-width and half-height plus one pixel, then join tokens left to right. Require exact strings including signs, currency and punctuation. A blank abstains. Known locations make this easier than extraction from an unfamiliar page.

The first 96 runs cross four pages, three widths, native or 3× Lanczos enlargement, and four views. Views are the full page, one crop around the numeric region, individual boxes laid out on a sheet, and a sheet with dark tiles inverted. A further 56 runs add seven widths for the enlarged full page and region. No source typography changed.

## What agreed and what failed

Each pair below gives exact and incorrect nonempty reads out of 125. For agreement keep only identical nonempty page and region reads. The remainder abstain.

| Page width | Native page | Enlarged page | Enlarged region | Agreement | Abstentions after agreement |
|---:|---:|---:|---:|---:|---:|
| 480 | 0 / 0 | 27 / 90 | 30 / 95 | 21 / 39 | 65 |
| 640 | untested | 104 / 21 | 91 / 26 | 85 / 6 | 34 |
| 720 | untested | 112 / 8 | 114 / 3 | 102 / 0 | 23 |
| 816 | 30 / 85 | 121 / 4 | 114 / 3 | 110 / 0 | 15 |
| 960 | untested | 120 / 4 | 113 / 3 | 108 / 0 | 17 |
| 1024 | untested | 120 / 5 | 116 / 1 | 111 / 0 | 14 |
| 1280 | 105 / 16 | 108 / 7 | 115 / 2 | 98 / 0 | 27 |
| 1440 | untested | 111 / 7 | 116 / 1 | 102 / 0 | 23 |
| 1600 | untested | 112 / 7 | 117 / 0 | 104 / 0 | 21 |
| 1920 | untested | 104 / 9 | 114 / 2 | 93 / 0 | 32 |

At 1280, taking a unique plurality with at least three votes across all eight variants gave 119 exact and four wrong. All four errors lost a decimal point. Even three agreeing variants can share a systematic error.

## Change scale before voting

For each triple of widths use six reads, enlarged page and region at each width. Require a unique most frequent nonempty answer with at least three votes. Across all 120 triples, 28 accepted at least one incorrect string. Restricting to the 56 triples drawn from 720 pixels and up gave 121–124 exact and zero incorrect per triple. Those triples reuse the same labels. The lower bound was selected after seeing the data and is not a safe resolution threshold.

At 816, 1280 and 1920 the four pages yielded 23/23, 45/45, 20/21 and 36/36. The acquisition page's 0.5 abstained. In practice keep native values and positions when available. Check uncertain marks against the source and separately check the associated row, date and units. A correct number can still be attached to the [wrong price line](head-replication.md).

Local reproduction from the ignored directory `corpus/research/reading-context/` uses `uv run --no-project --with pymupdf --with pillow python read.py` and the same command for `widths.py`. Then run `python3 summarize.py`, `python3 vote.py` and `python3 sweep.py`. To repeat the sensitivity check on those cached reads, run the following from the same directory.

```python
from itertools import combinations
exec(open("sweep.py").read().split("for w in widths:")[0])
for pool in (widths, widths[2:]):
    results = []
    for triple in combinations(pool, 3):
        views = [sum([D[i,w,m,3] for i in range(4)], [])
                 for w in triple for m in ("page", "region")]
        results.append(score(combine(views, 3)))
    print(len(results), min(results), max(results), sum(b > 0 for a,b in results))
```

Next test a fixed triple on unseen raster pages with independently marked boxes and signed values. Score dropped decimals, sign errors and abstentions separately. No production rule changed.
