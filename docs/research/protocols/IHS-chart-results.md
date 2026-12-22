# IHS Towers | Operating forecast transfer

Local, open-reference design study using the [J.P. Morgan Project Mango book](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3.htm), 16 February 2026, image 4 (printed page 3). The first native layout used wide touching bars. The revision reserves the row-label column before placing each plot and separates bars within each pair. Both layouts were rendered again under the same Arial environment. No blind comparison or default change.

| Mean absolute difference at 1333 × 749 | Earlier | Revised |
| --- | ---: | ---: |
| Bar center, px | 29.06 | 0.02 |
| Width, px | 10.38 | 0.04 |
| Within-pair gap, px | 5.92 | 0.08 |
| Baseline, px | 1.25 | 0.25 |
| Height, px | 2.88 | 2.15 |
| RGB distance | 0.11 | 0.11 |

All 48 bars detected in order in both renders. Colors use #35815A and #7F7F7F. The revised headline is 24.5 pt regular, the subtitle 12 pt italic, the shared legend 8 pt italic and the panel heads 11 pt bold. The PDF embeds ArialMT, Arial-ItalicMT, Arial-BoldMT and Arial-BoldItalicMT. These are visual matches to the JPEG, whose original fonts are unknown. The heading and subtitle widths still differ slightly. The logo uses a downsampled crop from the same book’s cover with a faint white rectangle against the gray footer.

The native amounts and separate editable rate tables match the image ledger (48 each). Management amounts match printed page 6 at page 3 precision. Equal rounded amounts can hide unequal source heights. The chart preserves the printed billions and does not backsolve broker values. Editing amounts will not update separate rates. Notes distinguish the two cash flow definitions and preserve the post-IFRS, pre-SBC conversion denominator. Chart cache checks cover names, categories and values against each workbook. A three-year stress render preserved the layout and widened the bars, so the apparent match for six years does not establish transfer to other forecast lengths.

Run `python -B -m scripts.operating_grid` from the root with the local presentation runtime, Pillow, NumPy, reportlab, openpyxl, python-pptx for inspection, sips, soffice and pdftoppm. Requires the local studio IHS packet, archived book and independent audit.json. Source, Earlier, Revised and Short exports live under `corpus/research/exchange/business`. Compare there with `python -m scripts.ihs_geometry` from the root, passing the original image and candidate PNG. The estimates describe a single tuned page in LibreOffice. PowerPoint desktop rendering was not verified.
