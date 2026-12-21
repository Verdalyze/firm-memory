# Restoring the three concentration charts

This is a second open-reference treatment of [the same IHS exhibit](native_ihs.md), Project Mango, image 3, printed page 2. The full local packet, page image and reviewed marks are the inputs. The bank used three doughnuts. A previous reconstruction replaced them with bars. This version restores the three charts and adds the possible overlap interval below them.

Run the following with the earlier study's local files prepared.

```sh
d=corpus/research/studio/ihs
python scripts/native_rings.py
soffice --headless --convert-to pdf --outdir "$d" "$d/IHS-Rich.pptx"
python scripts/native_consistency.py "$d/IHS-Rich.pptx"
pdftoppm -singlefile -scale-to 950 -png "$d/IHS-Rich.pdf" "$d/rings-small"
```

We reviewed both 1600 and 950 pixel renderings. The first draft put a leader over Claro's percentage, a small label across the first ring and text against its interior edge. We repositioned the leaders and percentages, reduced the center labels, restored the transaction interpretation and dated all three charts. The 13 historical mark placements are independent editable pictures. Each ring has a separate embedded workbook. All 18 input values agreed with the original, chart caches and workbook cells. The shareholder inputs sum to 99% at displayed precision. The ring distributes angular widths proportionally and retains the printed percentages as annotations.

The foreground labels, leader lines and interval graphic are PowerPoint objects. Changes to workbook figures will require adjusting those annotations and rechecking the rendering. The 21% to 59% range uses the rounded revenue shares only. No ownership share enters the calculation. This study has no blind score or banker preference data.

## Inspect the exported aperture

Run `python -m scripts.studio_slim` after the alignment review. The original PowerPoint requested a 75% hole. The rendered PDF gave approximately 51% on all three rings, making the bands twice as thick as intended. The revision uses a 76% native hole and a smaller outer diameter. It measures the right-hand teal radius in a 3200-pixel raster, starting beyond the center text. When LibreOffice ignores the aperture, an extra white circle is placed behind the center annotation in a PDF-only export copy. The editable PowerPoint keeps native charts with no masks. Use slim/Studies.pdf for the final PDF. Direct re-export through the same LibreOffice version can reproduce the original problem.

Measured outer radii fell from 137 to 122 logical pixels. Colored widths fell from 67 to about 29. Three embedded workbooks were byte-identical and the linked values passed native_consistency. This test is specific to the chart positions and colors of this one deal. The historical eight-page comparison is preserved separately.

The 18-ring matrix is a separate experiment. Run `python -m scripts.studio_compact` with the same local renderer after the composition study. The 60% opening retains space for the percentages printed on each ring. A 76% opening would leave insufficient width. The PDF export copy uses a renderer-specific radius. The primary Compact.pptx uses native charts only. Linked series, categories and values passed the consistency check. The three disagreements with the previous source page are still visible.
