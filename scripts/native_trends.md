# Native operating charts on the Penske page

Open-reference trial on [Moelis, August 18, 2026, printed page 9](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc4.htm), image 10. The generator received the existing 28-page packet, access to the filing images, the reviewed per-unit CSV and the six extracted company marks. The text layer loses the margin observations. We checked those on the source image directly. The time periods, wording of the page and section headings, status of management assumptions, source and dated email note were checked separately. We shortened the assumption wording, identified the source adviser in the footer and omitted adviser marks and confidentiality stamps.

Run from the checkout with the existing local research files, python-pptx 1.0.2, openpyxl, LibreOffice and Poppler. No network or model is involved. The research command replaces its previous native output. No deal files ship with the code.

```sh
d=corpus/research/studio/native
python scripts/native_trends.py
soffice --headless --convert-to pdf --outdir "$d" "$d/Penske.pptx"
pdftoppm -singlefile -scale-to 1056 -png "$d/Penske.pdf" "$d/preview"
python scripts/native_trends_check.py "$d/Penske.pptx"
```

## What changed after rendering

- The first LibreOffice export inherited drop shadows on the heading, callouts and bars behind the section labels. Setting the theme effect reference to zero cleared them. Default internal chart padding pulled the outer groups inward and shifted both baselines down by about seven pixels. Adjusting the two chart frames restored the alignment with logos and periods. At 1056 pixels wide the new baselines land within a pixel of the originals.
- The original 11.0% and 8.5% margin bars measure approximately 124 and 87 pixels. Their relative heights imply a nonzero baseline. The new chart uses zero and retains each actual value and forecast label. This slightly reduces the apparent decline. The lower chart keeps all four periods per company. The half-year observation stays outside the two-year growth calculation.
- The viewer can edit both chart datasets in embedded workbooks. The company names in column C identify repeated periods. The six CAGR ovals are independent PowerPoint shapes checked against 2023 and 2025 data during generation. Recalculate them and review the assumption banner after source edits. Fixed axis maxima are specific to this trial. Retest before changing scale or reusing on a second deal.
- Both chart caches, numeric workbook cells, logo names and 35 visible amounts, rates and margins passed the scripted check. The final LibreOffice rendering was compared with the original image and showed no visible collisions. Microsoft PowerPoint rendering and its Edit Data interface remain untested.

## Can an edited file still be trusted?

On local, trusted inputs run the following diagnostics. The stress script saves simulated mistakes under the native research directory. Never circulate those diagnostic files.

```sh
python scripts/native_stress.py
python scripts/native_consistency.py "$d/Penske.pptx" --penske
mkdir -p "$d/roundtrip"
soffice --headless --convert-to pptx --outdir "$d/roundtrip" "$d/Penske.pptx"
soffice --headless --convert-to pdf --outdir "$d/roundtrip" "$d/roundtrip/Penske.pptx" "$d/perturbed.pptx" "$d/workbook-only.pptx"
python scripts/native_consistency.py "$d/roundtrip/Penske.pptx"
```

The final command **should fail** with two missing workbooks on LibreOffice 26.8.1.1 for macOS. The repeated save replaced spreadsheet references with internal chart data. The rendered slide still displayed the expected amounts. Preserve the original PPTX for distribution and render a PDF directly from it.

The edit trial used python-pptx and openpyxl, followed by save, reload and LibreOffice PDF export. Increasing only the Penske 2025 workbook cell by 100 left the old 4,920 label in the PDF. Updating both cache and workbook through replace_data showed 5,020 but retained the original 8.3% decline annotation. That update also dropped the extra company column. A chart can agree with its embedded workbook while still giving the reader an incorrect conclusion. The Penske profile checks those two extra failure modes. Use the reviewed CSV to regenerate rather than patching one layer.

We repeated cache-only edits and workbook swaps of amounts, category labels and series names on both the operating chart and an in-memory two-series fixture from [Personalis printed page 20](https://www.sec.gov/Archives/edgar/data/1527753/000119312526377066/d81410dex99c6.htm). The second fixture used six visually reviewed company rows of estimated 2026 and 2028 revenue and the existing full packet. It tests data integrity only. All eight cases were caught. Swapping both full columns of revenue in the workbook also produced a failure for both series. Both unaltered files passed.

The generic gate compares top-level chart references, cache points and embedded columns. It flags missing workbooks and declines grouped content, formulas, blanks and unsupported layouts. It cannot identify a coordinated swap across both layers, assess custom label overrides, or certify the source facts. Use on trusted local research data only.

## Editorial alternative

Run `python scripts/native_modern.py` on the reviewed Penske file and repeat the PDF export and checks using Modern.pptx. It reuses both native charts, workbook references, six marks and the source note. The wider layout retains the exhibit heading but removes the separate sector line, dark bands and outlined ovals. Teal identifies the subject and a lighter shade distinguishes the budget from actuals. The upper-right interpretation reports the median annualized decline for the other five dealers from rounded dollars and excludes the subject and interim period. It is our analysis. Management's forward assumptions remain separate.

The first pass placed the opening dollar label close to the growth row. Increasing the lower chart maximum from 6,400 to 7,400 created clear separation. The second PDF passed the numeric check and manual comparison with the bank page. The six revised text labels now work with the Penske consistency profile. The extra narrative is static after generation. Verify it separately after any edits. Banker preference remains untested.

## Separating dealers after critique

Run `python scripts/native_modern.py --revision` for Modern2.pptx, leaving Modern.pptx untouched. At 1440 pixels across, the six four-bar groups have only seven or eight pixels of space between companies. Five thin dividers sit in these gaps and end before the date labels. These independent shapes need another visual check in a different viewer. The growth period now appears above the plot and the forward assumptions sit immediately below the margin chart. The PDF embeds Noto Serif and Liberation Sans. The same linked-workbook and label checks passed on the revised page.
