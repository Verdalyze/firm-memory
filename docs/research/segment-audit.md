# Priority segment fidelity audit

Exploratory, open reference. One Barclays book for Project Prism, January 2026, SEC accession 0001213900-26-114469, exhibit 99(c)(2). I read the two original images separately from the generation code and pinned their SHA-256 hashes against the local book2 packet. This audit uses the six overlapping periods only, ending with 2027E.

## Which percentage controls?

The schedule on printed page 20 (image 26) lists Merchant Solutions, Payables, Treasury Solutions. The legend on page 21 (image 27) reverses the last two. The checks follow the legend for chart data. Among 36 directly comparable gross profit and adjusted EBITDA labels, three disagree. The schedule gives revenue amounts without a comparable mix row.

| Payables | Schedule | Ring | Segment amount / subtotal before allocations |
|---|---:|---:|---:|
| 2024A gross profit | 7% | 8% | 24 / 328 = 7.32% |
| 2025E gross profit | 8% | 7% | 28 / 374 = 7.49% |
| 2027E adjusted EBITDA | 4% | 5% | 16 / 366 = 4.37% |

The schedule's three shares for those periods sum to 99%, 101% and 99%, respectively. All 18 rings sum to 100%. The differences are consistent with a balancing adjustment. The underlying precision and rounding policy are unknown. Use the printed ring labels for this reproduction and the source amounts for new calculations. In particular, 2027E adjusted EBITDA uses a $366m denominator for mix and a $267m headline after $100m of corporate costs and a $1m residual.

All 54 ring labels are within one percentage point of shares derived from the rounded amounts. The net less the sum of segments and signed allocations is zero for eight totals, negative $1m for eight and positive $1m for two. Replacing the published totals with recomputed sums would change ten centers.

## Reproduce

Run `.venv/bin/python -m scripts.segment_audit` from the checkout with the local packet, source images and `corpus/research/segment-transfer/Priority.pptx` present. An optional path overrides the presentation. The script reads the slide relationships, chart caches and linked ranges in the embedded workbooks directly.

## Results

Both Priority.pptx and Priority-control.pptx passed on 22 December 2026. These are two treatments of the same page. For each file the audit recovered 18 distinct embedded workbooks from the slide's chart relationships. In spatial order it matched all 18 metric and period names, 54 category labels and 54 fractional values in both the caches and the linked cells. It also matched the 18 displayed net totals, row and period labels, legend names, source and acquisition references. The first iteration rejected the pro forma column because it carried a footnote marker. The check now strips the trailing marker when interpreting the period.

Five separate in-memory mutations of Priority.pptx failed as expected. For the first ring I changed workbook cell B2 alone from 0.77 to 0.76, changed the cached value alone to 0.78 and replaced the cached Payables category with a second Merchant Solutions label. The other two checks changed the first displayed total from $756m to $765m and replaced the Project Prism citation. The local originals remained intact.

This is a data and linkage check on the ring page. It does not certify rendered legibility, color mapping, growth and margin annotations, the second slide, or behavior after an edit in Office. The image hashes protect the inputs, while a human transcription error could still affect the key.
