# Check the company before comparing PTS margins

Exploratory open-reference audit, 22 December 2026. **Both pts2 and pts3 preserved all 20 signed values and all 16 peer logo assignments.** The third export brought the growth baselines closer to the original. The two margin panels deliberately use different vertical scales.

## Source and assignments

Read [Penske, Moelis exhibit 7](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc7.htm), image 57, printed page 56. The source uses S&P Capital IQ as of August 21, 2026. Map each column to the printed panel and each row to the actual peer. PTS is green, Ryder is the blue PTS reference, and the last three peers are gray and for reference only.

| Company | Revenue growth CY23A–25A | Revenue growth CY25A–27E | CY26E adjusted EBITDA margin | CY26E net income margin |
|---|---:|---:|---:|---:|
| PTS | (1.6%) | 2.7% | 29.2% | 5.2% |
| Ryder | 3.7% | 5.3% | 21.8% | 4.3% |
| Herc Rentals | 15.5% | 10.7% | 42.1% | 4.7% |
| United Rentals | 6.0% | 9.5% | 45.3% | 17.2% |
| U-Haul | 3.2% | 4.5% | 28.6% | 3.1% |

Herc precedes United on growth and follows United on margins. The negative PTS bar and its parenthesized label fall below the historical zero line. The other 19 labels sit above their bars. Inspected both PDF rasters against the original. The short wordmarks are soft but distinguishable. No sign, clipping or overlap issue seen. The exports use square corners, bolder labels and source attribution in place of the bank footer. The preliminary caveat remains, while privilege and confidentiality markings are absent.

[Exhibit 9](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc9.htm), image 057, has the same title and printed page. Ten values differ, including four projected growth figures and three in each margin panel. Its Capital IQ date is October 9 and it adds a qualification on the available revenue projections. This sibling surfaced first when searching for the zero-padded filename. The audit explicitly selects exhibit 7.

## Render measurements

At 1,500 pixels wide, the reference growth baselines are near y546. The exports move from y565 to y542. The lower baselines stay at y1016 against y1022. Maximum bar-top displacement falls from 21.57 to 10.09 pixels. Maximum horizontal shift stays at 4.13 pixels, width difference at 3.57 pixels and height difference at 5.50 pixels. These compare colored components to the scaled original and include raster rounding.

Every label center is within 0.35 pixels horizontally of its bar. Using the historical maximum to set a common growth scale, neither growth panel deviates by more than 0.90 pixels in either export. Maximum within-panel height residual is 1.25 pixels for margins. At 4.53 and 11.92 pixels per percentage point, the two lower charts make United's 45.3% and 17.2% bars equally tall. Compare printed percentages across panels. The original likewise changes scale, although its two maximum heights differ slightly.

## Replay and controls

Run `uv run --offline --no-project --with pillow,numpy,scipy python scripts/pts_audit.py` with the local originals and PDFs under corpus/research/export-check. The script handles pts2 and, if present, pts3. Poppler 26.11.0, Pillow 13.0.0, NumPy 2.5.5 and SciPy 1.18.1 produced identical reports twice. The comparison key comes from the visible original. No generation data enters the audit.

Extend the [peer-bar check](peer-visual-audit.md) to signed bars using a median baseline, three color masks and percentage word centers from pdftotext. Require one label on the correct side of each detected rectangle. Compare marks under the peer bars with the first reference panel using [logo order matching](../../scripts/logo_order_probe.py). Initial fixed-height crops included the next header in pts2 and prompted two abstentions. Ending before the next panel or footer resolved them. Separate edits to the comparison key reversed the sign, substituted the sibling's Ryder growth and assigned Herc's margin to United. All three were rejected. No independent benchmark or preference test.
