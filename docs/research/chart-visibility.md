# Which Excel charts have visible hosts and stored values?

Exploratory intake check, 23 December 2026. In the [native chart sample](vintage-charts.md), 23 of 34 workbooks had drawings attached to visible sheets. Only five contained reachable native charts. Requiring a drawing alone would have admitted 18 extra workbooks, including a Toyobo pack with 26 picture objects. A picture could be a logo, table or chart. We did not classify the images.

## Offline check

Run these commands from the checkout with the local issuer files available.

```sh
.venv/bin/python -m pytest -q tests/test_workbook_chart_audit.py
.venv/bin/python -m scripts.workbook_chart_audit --visibility --labels \
  corpus/research/vintage-chart-search/nishi0.xlsx \
  corpus/research/vintage-chart-search/dai0.xlsx
```

The CLI returns one count dictionary per input in order. Absent counters mean zero on successful reads. The optional `--visibility` flag adds two checks. The existing default and `--labels` behavior remain available.

- `hidden_sheet_charts` counts internal chart links on nonvisible worksheet hosts. On visible sheets, `hidden_charts` counts links inside an explicitly hidden graphic frame or enclosing group. Each link is excluded once from the remaining counts. The reader skips the hidden target before checking whether its chart XML exists or parses. Hidden sibling shapes do not hide a chart. Detached ZIP parts have no link to count.
- `formula_positions` counts occurrences of a worksheet formula element in resolved numeric value references (`val` or `yVal`), even if the chart cache fails validation. `cached_formula_positions` counts those with a nonempty stored value. Text and error values can satisfy this presence check. Numeric comparison still requires a numeric cell, finite values and a valid chart cache. An address used twice contributes two positions. Category labels, unsupported references, indirect dependencies and literal series fall outside this count.

## Replay

All 34 file hashes matched the local intake ledger. Internal relationship traversal and direct formula counts agreed with a separate ZIP reader. It reused the existing numeric comparison logic. All 68 output dictionaries from the two legacy modes matched the earlier script at `cee59ee`.

| Source | Files | Retained chart links | Formula positions | Stored formula positions |
|---|---:|---:|---:|---:|
| Nishimatsu, September 2026 | 1 | 31 | 0 | 0 |
| Daiwabo, November 2026 | 1 | 2 | 0 | 0 |
| Nihon Kohden, March 2024 | 1 | 17 | 0 | 0 |
| Other files without external targets | 25 | 0 | 0 | 0 |
| Nihon Kohden, March 2025 and 2026, quarantined | 2 | 34 | 28 | 28 |
| Other files with external targets, quarantined | 4 | 0 | 0 | 0 |

The six quarantined workbooks were inspected locally as XML only. No external target was followed. All 28 direct formula positions came from the March 2025 edition. The September 2026 Nishimatsu file contained 361 worksheet formulas elsewhere. Counting workbook formulas would therefore mischaracterize the plotted values.

Seven workbooks contained hidden sheets. None had a chart on those sheets or a detected hidden chart frame. We tested visibility using altered copies in memory. With both Daiwabo chart parts intact, detaching the drawing left zero reachable links. Hiding the host sheet excluded both. Hiding one chart frame retained the other and its ten matched points.

A second control replaced one nonzero source cell with a formula containing the constant zero and kept the old stored value. All 20 numeric points still matched, with one formula position flagged as cached. Removing its stored value reduced matches to 19. **Matching stored values cannot establish calculation freshness.**

## Limits

The sample includes repeat editions from nine issuers. Nishimatsu supplied 31 of the 33 recent charts without external targets. These observations do not estimate market prevalence. The flag does not certify on-screen visibility, Excel edit permissions, supported formula semantics or safe import. It checks explicit frame and group flags in standard worksheet drawings. Cropping, overlays, hidden rows or columns and chart-only sheets require separate checks.

The strict parser also excluded four local series per Nihon Kohden edition because an unquoted worksheet name contained a Japanese middle dot. Matching the exact declared sheet name and checking only the specific D-to-M ranges recovered 40 matching points per edition in the independent check. The CLI retains its original reference policy. Preserve unsupported cases for review.

Local scripts and counts are under ignored `corpus/research/vintage-editability/` in `check.py`, `adverse.py`, `visibility.py` and their JSON outputs. No issuer files are distributed with this note.
