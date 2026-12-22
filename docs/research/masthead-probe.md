# Can recurrence distinguish a wordmark from a genuine heading?

Exploratory extension of [the eight raster views](type-shift.md), 22 December 2026. Inputs were the same 45 public history pages, 11 native-checkable ledger pages and one five-page sequence of Lincoln International transaction tables (Q3 2026 chemicals, PDF pp. 7–11). R04, R12 and R14 remain unscored because their native location was unavailable. The five transaction pages are one repeated heading family. The 30 Morgan Stanley cases share one master across five issues. No generation, preference inference or production changes.

**Location agreement counts.** True locations should remain high. False hints should fall. All methods start with the same candidate pool. A match means at least one surviving candidate is within 1.5% of each page dimension of the supplied location.

| Case | Any candidate | Suppress repeats | Conditional suppression | Conditional, shifted | Shifted with search |
|---|---:|---:|---:|---:|---:|
| History intact, 45 | 45 | 45 | 45 | 45 | 45 |
| Ledger intact, 11 | 7 | 5 | 7 | 7 | 7 |
| Lincoln repeated genuine titles, 5 | 5 | 0 | 5 | 5 | 5 |
| False Morgan Stanley hint 7.5% higher, 30 | 30 | 0 | 0 | 30 | 0 |
| False ledger hint 5% higher, 11 | 3 | 1 | 3 | 3 | 3 |

At 960 pixels wide, take a 210-pixel strip from the candidate origin covering 3.5% of page height. Compare grayscale bytes with up to four same-size pages on each side. Suppress repeats if at least three other pages match exactly. Conditional suppression also requires three different lower patches among the repeats and another candidate 4–12% of page height below. Lower patches start 5% down and span 6.5% of the height. Neither condition uses the supplied location. The shift moves only the sibling sampling window one pixel right. The search tests that window and its two neighbors. This last diagnostic includes the correct offset by construction. The results do not establish robustness to scanning, scaling or compression.

I checked the Morgan Stanley 2026 p. 8 wordmark and the repeated Lincoln titles on pp. 8–9 visually. Unconditional suppression also removed valid R08 and R09 locations. The conditional version leaves three false ledger hints in place, so do not trust the surviving candidate automatically. A genuinely repeated title above changing subtitles could satisfy every suppression condition. A useful next test is that page family in a separate book alongside a repeated wordmark with a fixed subtitle. Test a range of offsets without assuming the correct location lies inside the search.

Search on 22 December 2026 for “header footer recognition page association” and “Header and Footer Extraction by Page-Association DOI” located [the original SPIE paper](https://doi.org/10.1117/12.472833). Neighboring-page context is the borrowed idea. The pixel rule and guard above are exploratory choices. No historical typography standard or accuracy number transfers.

Replay on macOS with the [local history files](design-history-replay.md) and [ledger PDFs](type-evidence.md). Output columns are intact, up 7.5%, up 5% and down 5%. Each bit follows the table's arm order. The initial three-arm run preceded the offset check. The first offset check tested a fixed correction. The final three-position search reproduced all 61 rows of that check. Five focused tests passed.

```sh
PYTHONPATH=src:. uv run --offline --no-project --with pymupdf==1.26.7 python -m scripts.masthead_probe
PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/test_type_shift.py tests/test_masthead_probe.py
```
