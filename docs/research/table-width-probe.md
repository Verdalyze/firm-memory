# Numeric table spacing in Project Seam

Exploratory visual audit, 22 December 2026. The strongest difference was space between successive rows. A blanket rule narrowing every table would miss that difference.

## Results

Medians across tables with equal weight per panel. Each entry compares the original bank sample with the revised Seam deck.

| Measure | All, 16 vs 10 | Three to five columns, 9 vs 8 |
|---|---:|---:|
| Width as share of page width | 74.6% vs 54.0% | 53.2% vs 52.1% |
| Row pitch as share of page height | 2.86% vs 6.31% | 3.24% vs 6.31% |
| Row pitch as share of page width | 2.11% vs 3.55% | 2.43% vs 3.55% |
| Average column width as share of page width | 14.9% vs 13.5% | 16.6% vs 13.5% |
| Largest internal horizontal gap as share of table | 29.0% vs 31.5% | 30.9% vs 33.5% |
| Horizontal positions containing ink | 23.5% vs 26.0% | 21.7% vs 26.0% |
| Vertical fraction of pitch carrying ink | 45.7% vs 27.6% | 39.8% vs 27.6% |

The sampled table pitches ranged from 1.65% to 4.63% of page height in the originals and 4.86% to 7.35% in Seam. The difference shrinks when normalized to width because many of the references use taller paper. The two wide-format originals alone give 2.84% of height. Seam page 22 uses only 54% of the width but has the tallest rows. Page 23 has a 38% internal blank stretch despite using only 54% of page width. Start by tightening rows, then inspect individual long gaps between a label and its value. A legitimate long label elsewhere may explain that gap.

At unchanged ink height, moving from 27.6% to 39.8% vertical occupancy implies roughly 69% of current row pitch. Test that factor against original pitch on single-line financial rows, with a clipping check and minimum text size. Check column gaps separately. Reuse recovered space for a relevant companion exhibit only when the evidence supports it. This is a proposed trial. No human preference or readability gain has been measured.

## Reproduction and limits

Run `python scripts/table_width_probe.py` with NumPy and Pillow from the checkout. The BANK list identifies the preserved EDGAR page images. The local EDGAR manifest links each filename to its filing URL. For a repeated Bumble exhibit the first manifest match is accession 0001193125-26-495326. Examples include [Select Medical, image 2](https://www.sec.gov/Archives/edgar/data/1320414/000110465926043531/tm2611660d2_ex99-cxiii.htm) and [IHS, image 2](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3.htm). Use the revised PowerPoint and its 1,060-pixel PDF renders in the local Seam second pass, pages 3, 13, 15, 17, 19, 21, 22, 23, 24 and 26.

Selection followed a visual screen of up to three early pages with more than 70 digits from each available image-based research packet. Chose 16 numeric panels from 13 issuers where at least three successive rows were legible and approximately evenly spaced. Excluded one additional panel during inspection because a note covered the data area. Reviewed the crops and row centres visually. On originals the measured span follows panel edges, including the label column, with an approximate boundary where rules end or fill changes. Row pitch uses first and last centres of a contiguous sequence divided by the number of intervals. Seam uses exact native table coordinates and median row pitch. Exclude headers and the initial customer-name row on page 19. The sample covers 109 original and 69 generated rows.

Each row band spans 88% of pitch. Use luminance below 150, suppress lines with over 65% dark coverage horizontally and over 85% vertically, then project onto both axes. Measure the longest blank run between occupied positions, excluding outer margins. Count vertical pixels with more than 1.8% horizontal coverage. Use panel medians. Varying the threshold from 120 through 180 leaves median vertical occupancy higher in originals at every setting. Thin rules, symbols, fills, compression, approximate row centres and resolution can all affect these proxies. The largest blank run may span a missing value. The vertical fraction combines type size and leading. Neither statistic measures cell padding directly.

This convenience sample compares different subject matter and different output formats. The restricted comparison controls only a broad column count. Tables sharing issuers are dependent, and Seam represents a single fictional deck. Treat this as diagnosis of a specific design issue, without generalizing it to every bank or inferring authorship.
