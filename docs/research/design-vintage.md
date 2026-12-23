# What a shorter design history preserves

23 December 2026. Four tests of how accurately one earlier edition anticipates the typography, color records and placement of the next. The four-quarter rule passed the native-format screen for **further testing**. The [rendered replication](rendered-vintage.md) gave much smaller effects once the page dimensions matched. Keep the [reviewed date filter](../reviewed-library.md) optional.

## Scope

The four dated manifests contain 631 different files from 24 publishers in 45 series. The 130 fiscal 2026 targets comprise 45 decks, 45 workbooks, 24 issuer reports and 16 sector reports. The other 501 are older issues kept for testing. The archive includes older or weaker examples on purpose. Inclusion here does not approve them for a firm. No generated deliverables, banker ratings, client materials or opinion on the correctness of calculations. All comparisons are within a single publishing series. Keep investor communications, sector reporting and transaction advice separate.

- [V01](protocols/V01.md) used 424 files. The 56 primary targets had no recorded match in the earlier cache or initial intake. This is a file exposure test. A publisher can already be familiar. We report the two exposed groups separately.
- [V02](protocols/V02.md) used 85 workbooks from six additional publishers. [V03](protocols/V03.md) used 84 presentations from the same six. These are related checks, not 12 independent replications.
- [V04](protocols/V04.md) used 38 quarterly adviser research reports. Lincoln and Houlihan also appear on other topics in V01. Topic and firm can both matter.

Give each usable page or sheet equal weight within a publication. For PDF the four signals describe font and emphasis, half-point size, text color and occupied positions on a 24 by 24 grid. The first three separate top, middle and bottom. Excel uses cell font, size, ink and fill, and row and column dimensions. Similarity is the mean common mass in the four normalized distributions on a 100-point scale. For each target choose the most representative earlier publication by its average agreement with other eligible files, before inspecting target signals. This is a proxy for style fidelity. It can miss a completely misplaced label.

## Primary comparison

Full uses all strictly earlier issues. Four permits only the preceding four fiscal quarters, with gaps. Latest uses the most recent available issue. Random averages 100 equally sized draws from history. Old uses only publications outside the four-quarter window. Gain is Four less Full. Each series has equal weight within its publisher and publishers have equal weight. Intervals are percentiles of 10,000 publisher resamples. The last column drops one publisher at a time. These are descriptive, particularly with three publishers. Rounding uses full precision for differences.

| Set | Files | Publishers | Full | Four | Latest | Random | Old | Gain | 95% interval | Leave one out |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| V01 primary | 56 | 11 | 78.97 | 86.58 | 87.24 | 80.40 | 76.98 | 7.61 | 2.48 to 14.67 | 4.59 to 8.33 |
| V01 intake | 22 | 9 | 81.44 | 84.77 | 88.13 | 80.56 | 79.92 | 3.33 | 0.80 to 7.17 | 1.60 to 3.75 |
| V01 previous | 7 | 4 | 75.32 | 88.27 | 89.47 | 79.23 | 73.24 | 12.95 | 1.20 to 27.89 | 5.11 to 17.18 |
| V02 primary | 18 | 6 | 76.30 | 85.68 | 89.58 | 71.53 | 63.08 | 9.38 | 1.36 to 21.38 | 3.75 to 11.17 |
| V03 primary | 18 | 6 | 54.13 | 75.21 | 84.19 | 53.61 | 42.83 | 21.08 | 4.99 to 40.38 | 12.82 to 25.19 |
| V04 primary | 9 | 3 | 72.20 | 95.38 | 95.79 | 79.33 | 70.79 | 23.18 | 4.27 to 55.98 | 6.78 to 32.63 |

All five columns above covered every assigned target. Full and Four chose different earlier issues in 50/56, 16/18, 16/18 and 9/9 primary cases. Four and Latest differed in 45/56, 14/18, 14/18 and 5/9. The highest mean went to Latest among these five arms on every panel. That was a secondary comparison. It lost to Full on several issuers. Example counts alone cannot explain these results. The equal-size random control underperformed Four on every panel.

| Primary subset | Files | Full | Four | Gain | Share with both predictions |
|---|---:|---:|---:|---:|---:|
| V01 presentations | 17 | 78.70 | 88.31 | 9.61 | 17/17 |
| V01 workbooks | 13 | 76.11 | 79.03 | 2.92 | 13/13 |
| V01 issuer reports | 24 | 81.38 | 85.80 | 4.42 | 24/24 |
| V01 adviser reports | 2 | 70.80 | 90.68 | 19.88 | 2/2 |

The V01 effect was +4.89 after omitting the two adviser reports. It was +7.33 after omitting the four Goldman and Wells Fargo targets viewed in the supplementary inspection. Excluding six older files with rotation or time concerns left +7.61. V02 gave +3.75 without Repsol. In V03, omitting the two disputed FY2024 Eni and OMV historical covers gave +20.74. Omitting Eni and Mercedes entirely because of earlier source inspection gave +16.94. V04 without Stifel gave +30.12 across two publishers. Three reports alone cannot establish a stable firmwide effect.

### Shorter and longer windows

These are original program scores including zeros for misses. The two-quarter tie correction is recorded below.

| Set | One quarter | Two | Eight | One-quarter availability | One-quarter gain on matched targets |
|---|---:|---:|---:|---:|---:|
| V01 primary | 86.44 | 86.44 | 84.32 | 55/56 | 8.93 |
| V02 | 84.36 | 88.23 | 79.16 | 17/18 | 12.97 |
| V03 | 79.74 | 84.19 | 65.98 | 17/18 | 30.46 |
| V04 | 95.79 | 95.79 | 93.36 | 9/9 | 23.18 |

Two quarters missed the same V01 workbook as one. All remaining two- and eight-quarter primary cases were covered. An edition is not a guaranteed annual publication date. A revised spreadsheet can carry an older fiscal period.

### Gains for each publisher

Each pair gives Four then Latest, relative to Full. An empty cell indicates no primary cases in that panel.

| Publisher | V01 | V02 | V03 | V04 |
|---|---:|---:|---:|---:|
| BASF |  | 0.47 / -2.89 | 0.57 / -1.91 |  |
| Bank of America | 0.56 / 0.12 |  |  |  |
| Barclays | 4.58 / 5.75 |  |  |  |
| Citi | 1.71 / 5.27 |  |  |  |
| Deutsche Bank | 12.49 / 15.64 |  |  |  |
| Eni |  | 1.69 / 2.89 | 22.65 / 40.90 |  |
| Goldman Sachs | 4.21 / 5.38 |  |  |  |
| Houlihan Lokey |  |  |  | 4.27 / 4.80 |
| JPMorgan Chase | 0.45 / -0.14 |  |  |  |
| Lincoln International | 37.90 / 37.90 |  |  | 55.98 / 56.78 |
| Mercedes-Benz Group |  | 12.63 / 35.39 | 36.11 / 49.22 |  |
| OMV |  | 2.54 / 4.44 | 1.36 / 5.93 |  |
| Repsol |  | 37.56 / 44.75 | 62.39 / 62.66 |  |
| Royal Bank of Canada | 16.35 / 15.12 |  |  |  |
| Siemens |  | 1.42 / -4.90 | 3.43 / 23.63 |  |
| Stifel |  |  |  | 9.28 / 9.20 |
| UBS | 1.63 / 1.48 |  |  |  |
| Wells Fargo | 2.01 / 2.13 |  |  |  |
| William Blair | 1.86 / 2.30 |  |  |  |

### What changed

| Set | History | Face and emphasis | Size | Color | Geometry |
|---|---|---:|---:|---:|---:|
| V01 | Full | 76.37 | 74.67 | 81.63 | 83.20 |
| V01 | Four | 90.30 | 82.04 | 87.28 | 86.72 |
| V01 | Latest | 86.86 | 84.48 | 90.43 | 87.17 |
| V02 | Full | 76.22 | 95.01 | 72.53 | 61.44 |
| V02 | Four | 82.13 | 95.98 | 93.02 | 71.61 |
| V02 | Latest | 92.53 | 96.52 | 93.38 | 75.88 |
| V03 | Full | 42.94 | 54.28 | 47.40 | 71.89 |
| V03 | Four | 64.73 | 70.78 | 84.81 | 80.51 |
| V03 | Latest | 77.90 | 85.06 | 89.78 | 84.04 |
| V04 | Full | 63.52 | 62.42 | 82.94 | 79.91 |
| V04 | Four | 97.87 | 92.45 | 96.98 | 94.20 |
| V04 | Latest | 97.93 | 93.52 | 96.84 | 94.86 |

[V04 source register](protocols/V04-sources.csv), page 2 of each comparison verified visually. For Lincoln's 2026Q2 food and beverage review Full chose 2024Q2. It is a 612 by 792 point portrait report with a transaction gallery under the opening commentary. The first 960 by 540 landscape issue in the available sequence is 2024Q4. Four chose 2025Q4, whose right-hand contents column and compact commentary fit the 2026 design. The newer issues use Arial extensively in place of TT Norms. For Houlihan 2026Q1, the 2024Q3 page had three time-series panels including a leveraged loan comparison. The newer 2025Q1 and 2025Q4 choices and target have two. Segoe UI remains prominent. For Stifel 2026Q3, the September 2024, June 2026 and September 2026 choices retained the portrait frame. The two later issues differ in the number of credentials above the team directory. The November target's seven entries resemble September on that page even though June won narrowly on file-level agreement. A page-level change is not proof of a new house style.

## Integrity and extraction

The original run and the separate [audit](protocols/V01-audit.md) use original bytes checked against the four SHA-256 registers. There were no failed files in the original runs. Native units used over attempted were 4,390/4,621 V01 presentation pages, 3,886/3,941 issuer pages, 615/686 sector pages, 3,279/3,463 worksheets, then 1,665/1,700 V02 sheets, 1,625/1,744 V03 pages and 587/597 V04 pages. Eight William Blair issues had only filename period evidence in the file audit. Retain them as lower confidence. Archives can be revised.

The floating-point tie check changed no Full, Four, Latest or random choice. It changed two-quarter choices for Erste, Mercedes and OMV, and an eight-quarter choice for Deutsche Bank. The corrected V02 two-quarter score was 89.58. An independent calculation using 100 minus 50 times the L1 distance confirmed the corrected choices including every random draw. Across the corrected and display-check runs the arithmetic audit verified 3,728 arm scores and 49,862 individual nominations within 0.0000000001 points. A normalization change can alter the encoded keys of every book while leaving relative scores stable.

| Four less Full | Corrected ties | Visible text or populated cells | Orientation or palette | Both | Both covered |
|---|---:|---:|---:|---:|---:|
| V01 | 7.615 | 7.594 | 7.616 | 7.596 | 56/56 |
| V02 | 9.384 | 9.181 | 9.376 | 9.170 | 18/18 |
| V03 | 21.083 | 16.568 | 21.083 | 16.568 | 17/18 |
| V04 | 23.178 | 23.212 | 23.178 | 23.212 | 9/9 |

V03 and V04 had no rotated analyzed pages. Orientation alone is unchanged by construction. The combined V03 result was +17.35 on 17 complete pairs and +18.00 omitting Mercedes. In that series, 2025Q4 and 2026Q3 lost every eligible page when hidden text was removed. In 2026Q2 only one page out of 24 qualified. Keeping that one page as a whole-book standard would be risky.

Across 11,589 attempted PDF pages, 127 were rotated and 280 in 33 documents had unpainted or zero-opacity text. The latter contained 58,359 of the 18,526,320 nonspace span characters. On 69 pages with at least 50 characters, all in three Mercedes presentations, hidden text accounted for at least 90%. [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/textpage.html) exposes opacity and paint flags. They cannot establish whether a later opaque object covers the glyph. Use displayed axes after applying the rotation matrix. See the [separate redaction failure](vintage-masking.md).

All 222 workbooks had a theme. Of these, 34 supplied an indexed palette and 87 contained conditional formatting markers. We resolved six-digit RGB and explicit alpha variants, theme base and tint, custom or standard indexed values. We ignored blank shared and inline text, zero-height rows and hidden defaults, retaining formulas as occupied positions. This removed 12 eligible V01 sheets and none in V02. Three V02 Four selections changed. These are stored style records. Rich text, conditional rendering and calculated results remain out of scope. See [Microsoft's hidden-by-default field](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.spreadsheet.sheetformatproperties?view=openxml-3.0.1), [openpyxl's color handling](https://openpyxl.readthedocs.io/en/stable/styles.html) and [the position check](vintage-position.md).

## Replay

Use Python 3.13.14, PyMuPDF 1.26.7 and openpyxl 3.1.5 for the optional palette check. Each [V01](protocols/V01.md), [V02](protocols/V02.md), [V03](protocols/V03.md) and [V04](protocols/V04.md) plan gives source URLs and an immutable manifest hash. Build a local JSON object mapping each source hash to an original local filename relative to that JSON. A changed original will fail verification. Set `PYTHONPATH=src:.`. Run `python -m scripts.design_vintage MANIFEST MAPPING NEW_DIRECTORY --digest DIGEST`. To reproduce pre-correction V01 and V02 add `--original-ties`. Use `--check painted --check content` and `--check orient --check palette` separately and together. Unchanged control extractions matched all four original profile files byte for byte.

Two complete runs from original files gave the same hashes for each artifact and every sensitivity. SHA-256 prefixes for original profiles, predictions and summary follow in that order.

| Set | Profiles | Predictions | Summary |
|---|---|---|---|
| V01 | cfaa54c03d79 | b2f4363fb18f | 0fb606e7c258 |
| V02 | b67cd4bb2b0c | 0638aa120abd | a73b3f5aa4ad |
| V03 | fbc0c9538535 | d42fee9a0c86 | 8204932b0f47 |
| V04 | 7fbd36a84ecb | d15d7228ffc9 | 47bf87c1b202 |
