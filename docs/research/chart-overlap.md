# When chart instances share a position

Exploratory diagnostic, 23 December 2026. DNB's [second-quarter](https://www.ir.dnb.no/dnbs-second-quarter-results-2026-agenda-and-webcast) and [third-quarter](https://www.ir.dnb.no/dnbs-third-quarter-results-2026-agenda-and-webcast) factbooks each contain 20 chart instances on visible sheets after explicit hiding checks. Each has 19 distinct anchor positions. Both releases come from one issuer. The third-quarter package contains an external hyperlink and remains quarantined for static inspection only.

| [DNB factbook](https://www.ir.dnb.no/press-and-reports/financial-reports) | Instances | Positions | Repeats | Unknown | Numeric matches | Blank positions |
|---|---:|---:|---:|---:|---:|---:|
| Q2 2026 | 20 | 19 | 1 | 0 | 331 | 0 |
| Q3 2026 | 20 | 19 | 1 | 0 | 322 | 9 |

The two instances share the same one-cell anchor and size in drawing 11. Both charts 5 and 6 match the numeric cells at all 21 positions each. A separate check against the worksheet dates found that all seven series in chart 5 lag by two quarters. Chart 6 has seven matching dates. Checking the cache against the referenced cells alone misses a reference to the wrong period. The placement check identifies a pair for review. It cannot decide which period is correct.

An isolated LibreOffice export used new workbooks rebuilt with literal data and the two plots. Reversing their drawing order changed the legible dates and left overprinted marks in both orders. Neither source workbook was opened in Office. Native Excel rendering remains untested. Preserve both instances for review and check dates and scale before using either one.

## Static replay

From the repository root with the local public source cache available, run

```sh
.venv/bin/python -m pytest -q tests/test_workbook_chart_audit.py
.venv/bin/python -m scripts.workbook_chart_audit --visibility --labels \
  corpus/research/vintage-expansion/workbooks/dnb16.xlsx \
  corpus/research/vintage-expansion/workbooks/dnb13.xlsx
```

The first file is Q2. With [visibility checks](chart-visibility.md), each retained instance contributes to exactly one counter. Missing counters mean zero on success.

- `chart_positions` counts each distinct complete direct-frame anchor once per worksheet drawing traversal. One-cell keys contain start marker and extent, two-cell keys contain both markers, and absolute keys contain position and extent. Markers include row, column and both offsets.
- `repeated_placements` counts each further instance with the same key. No instance is discarded.
- `unknown_placements` includes grouped frames and unsupported or incomplete anchors.

Chart IDs, names, ordering and data are irrelevant to this test. Equal coordinates in different drawings are independent. One unit of offset or extent difference prevents a match. The diagnostic cannot establish partial overlap, equivalence across anchor kinds, clipping, intent or final visibility. It reads static XML without recalculation or following external links.

On the [earlier sample](vintage-charts.md), all 33 charts across Nishimatsu and Daiwabo had distinct resolved positions. Three Nihon Kohden workbooks each had 16 distinct positions and one unresolved placement among 17 chart instances. No exact repeat was identified there. This comparison tests transfer of the counter, without measuring recall for all overlaps. Keep the original eligibility exclusions.
