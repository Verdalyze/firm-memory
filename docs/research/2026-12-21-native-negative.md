# A positive bar can hide a negative return

On LibreOffice 26.8.1.1 for macOS ARM, explicitly setting `series.invert_if_negative = False` on **every series** preserved all signs in this clustered bar and column test. When exporting a mixed-sign chart, inspect the rendered output as well as the underlying workbook. Restrict the recommendation to this tested path until other renderers are checked.

## Evidence

The source was the [CoolCo Evercore response, September 11, 2025](https://www.sec.gov/Archives/edgar/data/1944057/000114036125040576/ny20057455x1_exc9.htm), image 4, printed page 3. We used the existing 10-page public packet and reviewed the original page, including an enlarged crop of the return. The displayed share price loss was 9.4%. The final Fleet workbook agreed. One earlier diagnostic fixture used 13.4% and is excluded. This is an open-reference software test. The stress slides have fictitious names and deliberately changed values for independent measurement.

The matrix covers horizontal bars and vertical columns, one through three series, unique and repeated category names, automatic crossing and explicit zero crossing, minus-sign and accounting formats. Each series contains both signs. The values have distinct absolute magnitudes so repeated labels do not determine the answer. The first-only setting applies to charts with two or more series. There are 176 synthetic charts, 1,472 observations and 176 embedded workbook comparisons.

| Inversion setting | Correct losses | Correct gains |
| --- | ---: | ---: |
| Omitted on every series | 0 / 144 | 240 / 240 |
| True on every series | 0 / 144 | 240 / 240 |
| False on the first series alone | 32 / 128 | 192 / 192 |
| False on every series | 144 / 144 | 240 / 240 |

All caches agreed with their workbooks. In the failed cases both bar direction and text sign were wrong, and labels were on the gain side. Switching format or crossing style did not repair the sign. The partial fix only repaired the first series. On slides 152 and 160, for example, the second series contains a 69.6% loss. The first rendering shows a gain to the right of zero. With explicit false on every series, the rendering displays (69.6%) to the left.

The test reads PDF word coordinates and independently locates the magenta zero axis in 72 dpi rasterizations. It samples the assigned series color along each label's bar center line. A passing observation has a signed label, direction and outside-end position consistent with its value. The diagnostic stops on missing labels or unmatched colors. It does not certify other chart families, unlabeled bars, arbitrary scales or Office clients.

## Run locally

Use python-pptx, Pillow, NumPy, openpyxl, LibreOffice and Poppler. The report is written to the ignored negative study folder. Future versions should be assessed against the printed totals. The check requires the all-false treatment to succeed but allows future repairs to the other cases.

```sh
d=corpus/research/studio/negative
python scripts/native_negative.py build
soffice --headless --convert-to pdf --outdir "$d" "$d/Stress.pptx"
pdftoppm -r 72 -png "$d/Stress.pdf" "$d/p"
python scripts/native_negative.py inspect
python scripts/native_consistency.py "$d/Stress.pptx"
```

## Offline warning

Run `firm-memory check-visuals exhibit.pptx` before export. A nonzero `negative_points_at_risk` count triggers exit 1 for human inspection. The command reads cached numerical points in clustered bar and column series without an explicit false inversion setting. In the 176-slide test the count matched the number of sign or bar failures on each slide, 384 points overall. This is an in-sample check on this renderer. It cannot infer sign errors from a missing cache or from unrecognized chart types. It does not rewrite the source deck.
