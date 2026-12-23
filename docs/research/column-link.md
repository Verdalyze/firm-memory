# When a chart needs a second row of evidence

Exploratory engineering study, 23 December 2026. Use compact detail rows when the reader needs another measure for each bar group. Keep an ordinary table when the reader must look up several unrelated fields. This is a design hypothesis. We did not measure human preference or reading speed.

## Source review and revisions

The author inspected the preserved images and extracted records. This study tests a native PowerPoint mechanism in selected exhibits. Keep it separate from blind generation. Full books, scripts and outputs remain local.

- [PJT, Clearwater image 12](https://www.sec.gov/Archives/edgar/data/1866368/000119312526067535/d95008dex99cii.htm). Both forecasts need differences and rates above the year groups. Keep the printed +$0 even though the rounded revenue labels are 730 and 731. The reason for the discrepancy cannot be verified from those labels alone.
- [Citi, Utz image 18](https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxxv.htm). The first pass combined two years and buried the peer medians in notes. The revision separates the years, starts both guides at Post to exclude Ulysses, places firm value above, and adds a derived change row using displayed multiples. The printed medians are supplied inputs. No benchmark population is inferred. In the PDF the first category centers initially differed by 7.46 points across panels. Shortening the change label reduced that to 0.48. This manual repair is sensitive to font metrics. Next test a shared plot rectangle across panels.
- [J.P. Morgan, IHS image 4](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3img004.jpg). Four paired charts carry eight rate rows. Removing these rows loses a comparison on all [19 equal-dollar pairs](raster-transfer.md).

The reconstructions simplify the source furniture, including peer logos, panel typography and case emphasis. The Citi lines can meet bar labels. They are visual diagnostics, unsuitable as finished bank pages.

## Stress test

Run local `corpus/research/column-link/build.py` then `matrix.py` with the repository source on the Python path. Cross the three exhibits with 1600×900 and 1600×1200, above and below, and three conditions (original, reversed value dictionary insertion, longer labels). Inspect each chart group in slide XML. Require exact cell text and at most two EMUs difference in twice the horizontal center against the matching category. All 36 renders passed, 1,056 checks from 88 underlying cells repeated twelve times. These are geometry checks against the supplied data. A valid value assigned to the wrong key still passes.

Inspect the three primary LibreOffice PDF exports separately. Example horizontal centers in points for amount or rate and category were 190.07 and 190.03 for PJT, 156.17 and 156.20 for Citi, 128.45 and 128.48 for IHS. No exhaustive PDF text or overlap assertion. The public synthetic regression suite is `tests/test_aligned_rows.py`. The [reader study](rendered-choice-transfer.md) illustrates why the next check must compare keyed associations to the source.
