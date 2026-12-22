# Which chart omissions escape a count check?

Exploratory transfer audit, 22 December 2026. On **146 additional public chart images across 22 issuers**, the [existing count check](reference-density.md) flagged nine pages from five issuers. All nine had visible information missing from the SEC transcription. Raising the review threshold from half to four fifths of the OCR count identified seven more omissions. That requires 78% more reviews in this sample. Keep the existing warning for now and test the additional review queue prospectively.

## Where the numbers went

IDs refer to the [replay script](../../scripts/numeric_coverage_transfer.py). Image numbers count from one including the cover. Each count pair gives distinct numbers in SEC text / local OCR. I reviewed the sample thumbnails, then compared full charts and the SEC text for every warning through the 80% threshold.

| IDs | Original images | Counts | Visible information missing from text |
|---|---|---|---|
| 28, 30, 32 | Tile Shop [iii, 11–12](https://www.sec.gov/Archives/edgar/data/1552800/000114036125037401/ny20055980x2_ex-ciii.htm) and [ii, 11](https://www.sec.gov/Archives/edgar/data/1552800/000114036125037401/ny20055980x2_ex-cii.htm) | 1/21, 1/14, 3/13 | Method bars, historical points and value table. The two versions have different multiples. |
| 49, 109 | [Bright Scholar 10](https://www.sec.gov/Archives/edgar/data/1696355/000121390025102147/ea026176901ex99-c1_bright.htm) and [LakeShore 9](https://www.sec.gov/Archives/edgar/data/1946399/000121390025115118/ea026690601ex99-c2_lake.htm) | 12/29, 16/49 | The trading summary table survives on both Kroll pages. Dated event annotations on the price chart disappear. |
| 68 | [DoubleDown 20](https://www.sec.gov/Archives/edgar/data/1799567/000119312526455784/d469729dex99c2.htm) | 3/19 | All four valuation ranges and the offer marker. |
| 69, 74, 75 | Bumble [xviii, 5 and 4](https://www.sec.gov/Archives/edgar/data/1830043/000119312526495326/d123773dex99cxviii.htm) and [ix, 11](https://www.sec.gov/Archives/edgar/data/1830043/000119312526495326/d123773dex99cix.htm) | 20/51, 15/41, 5/18 | Price-range endpoints and much of the monthly active user series. |

### Misses at the default threshold

- **ID 11, [Golden Entertainment exhibit 3, image 3](https://www.sec.gov/Archives/edgar/data/1071255/000119312525310152/d63318dex99c3.htm).** At 24/48 it passes exactly. The capitalization table survives while the dividend, revenue and EBITDA bars lose their values. ID 13, [exhibit 5, image 6](https://www.sec.gov/Archives/edgar/data/1071255/000119312525310152/d63318dex99c5.htm), retains assumptions and offer notes at 33/49 but loses the displayed valuation endpoints.
- **IDs 70–73, Bumble.** [X, 4](https://www.sec.gov/Archives/edgar/data/1830043/000119312526495326/d123773dex99cx.htm), [IX, 10 and 12](https://www.sec.gov/Archives/edgar/data/1830043/000119312526495326/d123773dex99cix.htm), and [XII, 3](https://www.sec.gov/Archives/edgar/data/1830043/000119312526495326/d123773dex99cxii.htm) score 30/38, 22/34, 18/30 and 16/28. Years and quarters count even where the trajectories are incomplete. The ARPU page retains only five explicit dollar amounts for a 24-quarter display with two forecast cases.
- **ID 4, [Penske 18](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc9.htm).** At 38/50, growth and margin annotations mask the absence of the revenue bar amounts.

Even 80% misses ID 67, DoubleDown image 8. The ownership table separates digits within the buyer group's share and ADS counts. The breaks inflate the number of tokens to 46 against 44 in OCR. Conversely, at 25/23, ID 134 [Distribution Solutions 20](https://www.sec.gov/Archives/edgar/data/703604/000119312526377697/d75849dex99cviii.htm) retains both peer-margin series, although the text order alone does not identify the companies under the bars. An eight-number synthetic control remained unflagged after changing one sign, permuting values or replacing one amount. Truncation to three values triggered review.

## Threshold sensitivity

Flag if source count is strictly below the stated fraction of OCR count. Abstain when OCR has fewer than the minimum. Denominators include abstentions.

| OCR minimum | Abstain | Below 1/3 | Below 1/2 | Below 2/3 | Below 4/5 |
|---|---:|---:|---:|---:|---:|
| 8 | 0 | 6 | 9 | 13 | 16 |
| 12 | 3 | 6 | 9 | 13 | 16 |
| 16 | 9 | 4 | 7 | 11 | 14 |

At eight, the corresponding issuer-mean warning shares were 8.4%, 14.3%, 16.8% and 18.6%. Two single-image issuers both triggered. Removing one issuer at a time puts the half threshold at 10.2–14.9% and four fifths at 14.7–19.4%. Raising the floor to 16 moves Tile Shop IDs 30 and 32 into abstention. Four of the seven extra warnings at 80% come from Bumble. This is review workload, with incomplete verification of unflagged pages. Neither sensitivity nor specificity is established.

## Selection and replay

Exclude CoolCo, then use the visual census tags for charts other than standalone tables, logos, sensitivity grids and timelines. Embedded range marks and mixed pages qualify. Exclude prior [body-scale](body-scale-probe.md) images and repeated hashes, taking the first path in sorted order. Of 606 candidates, 49 were prior or duplicate and 109 lacked an available matched page in a completely parsed filing. Of 448 eligible images take up to eight per CIK by ascending SHA-256. The script pins the selection and reports original paths, page numbers and counts. Sibling revisions remain grouped by issuer. The 146 selected images all had OCR results.

Run `uv run --offline --no-project --with pillow python scripts/numeric_coverage_transfer.py` from the root with the local EDGAR archive. Python 3.13.14, Pillow 13.0.0 and Tesseract 5.5.2. Four single-threaded workers, grayscale at 1440 px high, PSM 11, confidence at least 65. Two passes agreed on the ordered result digest `c84e65f0ef86ed5ca4a1d17015d8328cb0b31b5642056f957ed55bf802b68de6`. No extracted text saved, no new generation or voting.

Public method search, 22 December 2026, “GriTS grid table similarity content structure table extraction evaluation”. [GriTS](https://www.microsoft.com/en-us/research/publication/grits-grid-table-similarity-metric-for-table-structure-recognition/) evaluates cell structure, location and content. It informs the caution about identity. No table metric or secondary tutorial was used to set a chart threshold. The next test should verify prespecified chart labels, signed values, periods and notes on fresh issuers, including pages below the OCR floor.
