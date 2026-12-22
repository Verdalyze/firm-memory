# One size threshold misses a bank's internal type hierarchy

Exploratory diagnostic on the same 20 [Wave 5 AG](2026-12-23-wave5-ag-integrate.md) real-content specs. This uses the existing native PowerPoint writer with LibreOffice for exports. It does not test Microsoft PowerPoint or a second independent renderer.

At full profile scale and a 95% minimum body size, all nine previous failures were rejected before export under both standard and fallback options. Reopening those archived files in another application cannot recover design choices already lost to the writer. Two effects need separate tests, the file writer's fit policy and the application's handling of existing text.

I crossed a 0.22 em cap on horizontal cell padding with allowing at least two lines of cell text. The same 20 specs ran in all four arms with the default layout option. Counts require a successful draw, minimum type share of 95%, zero reported overflow and zero detected collisions including tables. These are fit checks only. No changes to the frozen experiment.

| Padding | Original wrapping | At least two lines allowed |
|---|---:|---:|
| Original | 11 | 11 |
| Capped | 12 | 12 |

Only the Moelis PAG DCF changed status. For that case I checked the exported PNG against the original and the numbers against the spec. The gap remained 0.0275 below a 0.15 limit. No foreign numbers were reported. The archive and three candidate PDFs shown in the comparison have the same word multiset, which cannot rule out reordered values. On this page a local sweep in increments of 0.02 em passed at 0.20–0.24 and failed at 0.26–0.60. A separate relaxed-floor sweep recovered several intermediate sizes.

| Version | Small grid type | Grid to schedule ink height at threshold 150 | Layout distance |
|---|---:|---:|---:|
| Bank image | Unknown | 18 / 22 | Reference |
| Archive | 8 pt | 16 / 23 | 0.361 |
| 0.44 em | 9 pt | 18 / 23 | 0.354 |
| 0.36 em | 9.5 pt | 19 / 23 | 0.356 |
| 0.22 em | 10.5 pt | 21 / 23 | 0.358 |

I measured median contiguous horizontal ink bands across numeric rows in the main schedule and five rows of the left sensitivity grid at 2200 × 1700. Initial short schedule crops included partial rows, so I widened the body crop to 21–56% of page height and adjusted the grid crop to exclude the column heads. Ink height reflects punctuation, rasterization and font shape as well as type size. The 9.5 pt result is nearest to the reference ratio at grayscale thresholds 100, 150 and 190. The 9 pt result has the smallest overall distance, and the 10.5 pt result passes the minimum. These criteria disagree. The dark headers still differ from the bank. A single case warrants testing a separate size target for sensitivity cells, with a readability floor retained.

Local artifacts live under corpus/research/b2-review. Scripts floor.py, fit.py, sense.py, intermediate.py, scorefit.py and scorelow.py use PYTHONPATH=src:scripts and FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf. Ink measurements and grid crops use ink.py, lowink.py and compare.py. This was an adaptive search on a known failure. No renderer default changed.
