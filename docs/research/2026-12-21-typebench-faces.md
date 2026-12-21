# What actually rendered in the editorial study

For this macOS LibreOffice 26.8.1.1 renderer use **Noto Serif with Liberation Sans** for a serif heading over a compact table, or **Rubik** for a sans-serif page. The original Georgia request produced Linux Libertine G. Helvetica Neue produced the same regular face and Frank Ruhl Hofshi for bold. Both requested faces were discoverable by the system font matcher. Check the PDF itself whenever changing machines or renderers.

We used the local Personalis packet, SEC exhibit 99(c)(6), image 21, and its modern reconstruction. The bank page is a raster reference. This test compares requested type and exported type in the reconstruction. It cannot identify the bank's fonts.

## A controlled PowerPoint export

One deck tested 28 requested families on the same five rows. Four rows used the actual heading, date, bold column label and long financing note from the reconstruction. A synthetic fifth row combined currency, estimates, signs, a multiple, a diacritic and superscript digits. LibreOffice exported all 140 rows to PDF. The largest absolute point-size discrepancy was 0.058 pt, despite substantial face substitution. The five requested sizes were 27, 10.5, 9.75, 8.32 and 11.5 pt.

Only ten families retained the requested family for all five rows. They were Liberation Sans and Serif, DejaVu Sans and Serif, Noto Sans and Serif, Rubik, Carlito, Linux Libertine G and Linux Biolinum G. The table reports the maximum absolute difference between PDF advance width and Pillow's requested local face measured at 100 pixels and scaled to points. This includes layout and kerning differences. For some symbols the local baseline may lack glyphs.

| Request | Actual family or families | Maximum drift |
| --- | --- | ---: |
| Rubik | Rubik | 0.52% |
| Noto Serif | Noto Serif | 0.79% |
| Noto Sans | Noto Sans | 1.19% |
| Liberation Sans | Liberation Sans | 1.50% |
| Arial | Liberation Sans | 3.49% |
| Helvetica Neue | Linux Libertine G and Frank Ruhl Hofshi | 13.42% |
| Georgia | Linux Libertine G and Frank Ruhl Hofshi | 13.93% |

Aptos, Aptos Display, Inter, Roboto, Segoe UI and Source Sans 3 also produced the Linux Libertine G and Frank Ruhl Hofshi pair. No matching local font file was available for those width baselines. Arial Narrow, Cambria and Caladea produced unexpected PDF stream order for two superscript characters. Sorting by x position restored the intended non-space sequence in all 140 rows. PDF extraction errors can appear even when placement looks right.

## Full-page verification

Six title/body pairs were tested on the same 100 text boxes without changing geometry. The original Georgia/Arial, Liberation Serif/Liberation Sans, Noto Serif/Rubik, Rubik/Rubik, Noto Serif/Noto Sans and Noto Serif/Liberation Sans all preserved 1,076 non-space characters. The current Personalis and Personalis-Alt renders also preserved all characters and used the expected families. No horizontal or vertical text-box overflow or text-text intersections exceeded 0.5 point. This covers PDF character rectangles, excluding whitespace. It cannot clear collisions with graphics or establish readability. The alternate version was also visually inspected.

These results apply to this LibreOffice installation. A PowerPoint recipient may see different substitutions. Re-export on the receiving environment before approving a template. No fonts are bundled with the repository.

## Reproduction

Requires the local modern Personalis exhibit, python-pptx, Pillow, pdfplumber, fc-match and LibreOffice. The scripts use only local files and write into the ignored studio/typebench/faces directory. Repeat runs replace the derived study files. The full audit expects text-box order and the current two-family source design.

```sh
python -m pytest -q scripts/typebench_faces_test.py
python -m scripts.typebench_faces
python -m scripts.typebench_faces_full
```
