# Where does the Soho commentary column recur?

Exploratory open-reference audit, 22 December 2026. [Soho's 23% trial](packing-probe.md) closely matches another Morgan Stanley template. **Check the panel's role and side before borrowing its width.** Of 34 comparable pages from ten other issuers, 21 put commentary on the left at 20–26% of body width. Sixteen of those hits are versions of five analyses for Accelerant. Averaging the match fraction within each issuer and then across issuers gives **23.9%**.

## Original images

Accelerant has two rows to separate its recurring template from the exceptions. Numbers in the middle column are local contact-sheet IDs. Widths are approximate percentages of the body allocated to commentary, in ID order. L and R identify its side. Rounded values are for display.

| Issuer | IDs | Side and width | Matches |
|---|---|---|---:|
| Accelerant | 4–5, 7–10, 12–15, 19–21, 23–25 | L 23 on all | 16/16 |
| Accelerant, other layouts | 11, 18 | R 49, L 50 | 0/2 |
| Penske Automotive | 28, 30 | R 42, R 40 | 0/2 |
| Golden Entertainment | 33, 34 | L 50, L 54 | 0/2 |
| Select Medical | 37, 38 | R 38, R 41 | 0/2 |
| Personalis | 41 | R 42 | 0/1 |
| Surgery Partners | 47 | R 26 | 0/1 |
| Priority Technology | 50 | R 41 | 0/1 |
| 5&2 Studios | 59 | R 26 | 0/1 |
| Clearwater Analytics | 81–84 | L 24 on all | 4/4 |
| Distribution Solutions | 107, 110 | L 50, L 25 | 1/2 |

[Accelerant exhibit V](https://www.sec.gov/Archives/edgar/data/1997350/000110465926120740/tm2628180d1_ex99-cv.htm) supplies a useful within-book comparison. Image 26 places commentary beside four management projections. Image 12 gives market themes half the body. Image 19 puts analyst commentary on the right. Across all five sampled Morgan Stanley exhibits for Accelerant, collapsing repeated headings changes 16/18 to 5/7. Both [Soho controls, images 18 and 19](https://www.sec.gov/Archives/edgar/data/1846510/000114036125035726/ny20055352x2_ex16-cii.htm), have the same narrow column. In the original rasters the vertical rule is at 103.03 on a 400-unit page for Soho and 102.55 for all 16 Accelerant matches. In a strip spanning 24–27% of page width, the most consistently shaded pixel column has luminance below 246 throughout 25–63% of height. The two other Accelerant layouts reach only 46% and 33% coverage.

Outside that bank, eight of 16 put commentary on the right. Four of the five left-side matches come from [PJT's Clearwater book](https://www.sec.gov/Archives/edgar/data/1866368/000119312526067535/d95008dex99cii.htm), where the column also holds the title. Removing that issuer lowers the overall issuer mean to 15.4%. [William Blair](https://www.sec.gov/Archives/edgar/data/703604/000119312526377697/d75849dex99cviii.htm) uses a quarter for peer methodology and half for buyout assumptions. Tightening the exploratory tolerance to two percentage points drops its borderline match and gives 20/34 and 18.9% by issuer. Five points gives the same counts as three.

## Sampling and replay

Run `uv run --offline --no-project --with pillow,numpy python scripts/divider_transfer.py` from the checkout with the local EDGAR archive. Two runs gave identical reports using Python 3.13.14, Pillow 13.0.0 and NumPy 2.5.5. The script pins the ordered image digest, prints accession, exhibit and filename for every sampled candidate and writes local grids under corpus/research/divider-transfer. An initial exploratory file glob also caught unrelated Soho exhibits and failed on a missing annotation. The replay uses the two exact filenames.

Exclude the Soho CIK, retain the first path per exact image hash and screen existing layout descriptions of 2,246 images for both sides, prose and an exhibit. Among 362 hits take every standalone Morgan Stanley tag (25), then up to four additional images per CIK in ascending SHA-256 order (85). This deliberately enriches the same adviser. Visually checked all 110 images across 25 CIKs and both controls. Retain a distinct prose panel beside data in the upper body, including groups of charts. Exclude the other 76, including disclaimers, row-specific comments within one table and vertically stacked pages. Mark the outer body edges and rule or gutter midpoint on the 400-unit grid. Divide the commentary span by the distance between outer edges. This midpoint convention approximates allocated space including half the gutter.

The screen can miss eligible pages. One visual reading, approximate unruled boundaries, prior annotation errors, related filings and only one qualifying additional Morgan Stanley issuer limit inference. These are descriptive development measurements. No new generation, human preference evidence or production change. A future trial should compare side and width within the same task on fresh issuers, preserving every note and checking readability and overflow.
