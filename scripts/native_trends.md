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
