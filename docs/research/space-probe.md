# Where do large interior gaps occur?

Exploratory image analysis, 22 December 2026. Reuses the [Project Seam reference mapping](seam-cim.md), [visual transfer development set](visual-transfer-probe.md) and [J.P. Morgan IHS packet](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3.htm). No new generation or preference labels.

**The most conspicuous difference is in the financial schedules.** Of all sampled positions where a small rectangle could fit, the median Seam finance page had 27.21% with no strong edge inside. The typical issuer's financial overview or forecast page had 9.44%. The previous redesign actually increased the median gap measure for the whole book.

## Measurement

Use Pillow Lanczos grayscale resampling to 800 × 500, keeping 5–95% of width and 18–90% of height to target the body. At each pixel, take the larger absolute change from the pixel immediately above or to its left. A strong edge changes brightness by at least 35 of 255. Sample overlapping rectangles on a four-pixel stride inside the crop. Count the percentage of placements with zero strong edges. Dimensions below are fractions of the whole page. Uniform dark fills and white backgrounds count equally. This is a gap diagnostic. It does not measure the percentage of page area wasted.

Take the median across pages for each issuer, then the median across issuers. The 770 distinct archived images have a subject and recognized graphic or table tag under the visual census rules. Deduplication uses exact image hashes among eligible pages. The table subset has no other recognized graphic except possible logos. The finance subset uses financial summary and forecast labels. Wide pages have width at least 1.6 times height. These subsets overlap. Seam excludes pages 1–2. Its full-table subset uses 4, 9, 17, 20, 24, 26, 28 and 29. Its finance subset uses 5 and 23–26.

| Sample | Pages | Issuers | 4% × 3% | 8% × 5% | 12% × 8% |
|---|---:|---:|---:|---:|---:|
| Archived exhibits | 770 | 26 | 34.79 | 17.21 | 7.55 |
| Wide exhibits | 99 | 7 | 39.85 | 21.19 | 7.66 |
| Table subset | 335 | 26 | 29.16 | 13.47 | 5.29 |
| Finance subset | 86 | 21 | 22.96 | 9.44 | 2.18 |
| IHS pages 4, 6–8, 10 | 5 | 1 | 22.22 | 9.00 | 1.77 |
| Seam original | 28 | 1 | 45.94 | 24.68 | 8.36 |
| Seam revised | 28 | 1 | 49.05 | 26.52 | 9.75 |
| Seam revised full tables | 8 | 1 | 55.58 | 31.80 | 13.28 |
| Seam revised finance | 5 | 1 | 51.59 | 27.21 | 14.77 |

The middle half of issuer medians for 8% × 5% spans 12.02–22.83% overall and 7.40–11.59% for finance. With contrast threshold 55 the overall comparison is 19.90% versus revised Seam 26.70%. In a follow-up, thin horizontal windows (12.5% × 1.6%) were empty at 53.62% of positions for revised full tables versus 29.27% for archived tables. Tall narrow windows (2% × 10%) gave 28.75% versus 16.05%. The differences run in both directions.

## Reading the images

Visually compared IHS 4, 6–8 and 10 with Seam 5, 17, 23, 24 and 26. IHS 6 uses its width for many peer measures and horizontal groupings. IHS 8 sets two calculations above two smaller schedules. Seam 17 and 26 stretch fewer columns across the sheet. Start by fitting columns to values, aligning numbers and grouping a related calculation in the released area. Smaller type alone can increase empty space. On Seam 5 the four-panel design already has fewer medium gaps (6.05%) than IHS 4 (9.01%).

The three largest scores in revised Seam are 18 (48.55%), 16 (45.27%) and 27 (37.89%). Chart interiors preserve slope and magnitude. For these pages test a smaller chart alongside precise scenario inputs. Do not add gridlines or filler to improve a metric. Contrast, raster quality, photography, faint rules, body cropping, document purpose and adviser reuse confound the measure. The SEC archive contains many valuation pages. One synthetic CIM cannot establish an optimum or a preference model.

## Reproduction

Run `python scripts/space_probe.py` using Python 3.12.16, NumPy 2.3.5 and Pillow 13.0.0 with local EDGAR images and annotations plus the two 1060-pixel Seam renders in corpus/research/seam/second. The ordered input digest was `8d0ba96c5f33df36ceb8bdb9bebe8e061802863a30701290be061de943ff26a0`. The second run added directional windows and the finance comparison. Flat white, gray and black controls gave 100% empty and a high-noise control gave less than 1% on the three principal scales. No production cutoff proposed.
