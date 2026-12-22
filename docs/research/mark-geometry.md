# Does a gray bar survive template extraction?

Exploratory open-reference audit, 22 December 2026. One deal, one 1200 × 675 JPEG, seven rows and two date panels from [Citi’s July 19 Utz book, p. 12](https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxxv.htm). The [prior replay](utz-transfer.md) verified printed prices and left physical bar lengths unchecked. Here we test whether the original intervals can be located from pixels. There is no new generation or blind score.

I visually recorded left and exclusive right edges before measuring pixels, independent of the replay script and price values. The same reviewer chose the grid and detector. Each arm gets the same two panel bounds and seven manually specified row centers. The key never sets the search width. A hit requires both edges within three original pixels. Gray-inclusive masking selects mean RGB below 205. The alternative requires channel spread over 45. Both retain the longest run at least four pixels wide. The second factor replaces a single centerline with 65% vertical support across a central strip and bridges gaps up to two pixels. Projection and gap repair are bundled. The secondary stress condition uses a Lanczos thumbnail at 600 × 338. In a subsequent negative control the scoring key blanks each true span plus two source pixels at either side in the sampled strip, leaving nearby text.

| Mask | Sampling | Original hits / 14 | Thumbnail hits / 14 | False detections without bars, original / thumbnail |
|---|---|---:|---:|---:|
| Saturated | Center | 6 | 6 | 0 / 0 |
| Saturated | Vertical | 6 | 6 | 0 / 0 |
| Gray-inclusive | Center | 14 | 12 | 12 / 12 |
| Gray-inclusive | Vertical | 14 | 14 | 0 / 0 |

All eight arms were scored twice identically. Saturation misses all eight gray bars. The hit interaction is zero at original size and +2 bars at half size. The combined detector’s worst endpoint error is one source pixel. Both thumbnail centerline errors occur on the narrow premiums row. It returns [212,226) and [542,560) where the key reads [246,259) and [520,535). The price text can win even when the desired fill is present. The negative control exposes the same weakness at full resolution, where intact hits alone would have hidden it.

**Agent implication.** Keep reviewed panel bounds, row centers and scale with the template. Record the source hash, per-row detection and abstentions with each observation. Preserve pricing, date association and bar geometry as separate checks. An interval’s location alone cannot establish its financial meaning. Test on unrelated grids, lighter fills and thin bars before adopting this in memory. There is one independent page and no estimate of cross-deal performance.

Literature check on 22 December 2026, query “ChartOCR data extraction charts key points Microsoft Research WACV”. Selected the [ChartOCR author abstract](https://www.microsoft.com/en-us/research/publication/chartocr-data-extraction-from-charts-images-via-a-deep-hybrid-framework/) for its discussion of chart-style variation and hybrid extraction. Excluded secondary summaries. The thresholds here are local heuristics. No published model or accuracy carried over.

Reproduce with Pillow 13.0.0 and the local full 21-page Utz packet. The script verifies the original image against the packet and a pinned SHA-256. Output includes paired positions, misses and worst errors per bar.

```sh
uv run --no-project --with pillow==13.0.0 python scripts/mark_geometry.py
PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/test_mark_geometry.py
```
