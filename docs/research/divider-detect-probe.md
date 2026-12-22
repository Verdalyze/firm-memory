# Can pixels recover a repeated commentary column?

Exploratory open-reference study, 22 December 2026. **Use the result to shortlist pages for inspection.** A recurring divider is easy to find in one book. The same position elsewhere often marks a cover, a chart boundary or a title. Requiring a gutter and several lines on the left reduced 291 candidates outside Soho to 42. Only 30 of those 42 paired commentary with quantitative evidence. All 30 came from two issuers.

## Learn the position before looking up the marks

Use all 27 original JPEGs from [Morgan Stanley's Soho House exhibit](https://www.sec.gov/Archives/edgar/data/1846510/000114036125035726/ny20055352x2_ex16-cii.htm). In the band from 25% to 63% of page height, find columns where more than 95% of pixels have luminance under 246. Round x to a 400-unit page and let each image vote once per occupied position between 60 and 340. The mode at **103 of 400** drew 17 votes. The next highest count was two. This estimates a page position, not a percentage of usable body width.

On another image, accept a persistent column within 12 units of that mode. The detector sees grayscale pixels only. The height band and luminance come from the [earlier development audit](divider-transfer.md). The new search estimates x across the page without a marked strip. The source was chosen because its template was known. No test adviser, title, layout annotation, manual boundary or page ID enters detection. Annotation availability defines the archive, and the earlier sample used layout descriptions for selection.

## Compare against existing width marks

The primary target is a distinct left commentary panel occupying 20–26% of the body. Of the 110 previously screened images outside Soho, 21 qualified, 13 had a different width or side and 76 lacked the required arrangement.

| Check | Found of 21 | False alarms of 89 |
|---|---:|---:|
| Position only | 20 | 1 |
| Add clear gutter | 20 | 0 |
| Add line count only | 20 | 1 |
| Both | 20 | 0 |

All versions retained the two Soho controls, images 18 and 19. The 20 recovered pages were 16 of 16 at [Accelerant](https://www.sec.gov/Archives/edgar/data/1997350/000110465926120740/tm2628180d1_ex99-cv.htm) and four of four at [PJT's Clearwater](https://www.sec.gov/Archives/edgar/data/1866368/000119312526067535/d95008dex99cii.htm). PJT has a shaded panel edge. The miss was [William Blair's unruled peer methodology](https://www.sec.gov/Archives/edgar/data/703604/000119312526377697/d75849dex99cviii.htm), prior ID 110. Mean recall across the three positive issuers was 67%. Sixteen Accelerant images repeat five analyses. The raw false alarm, [Bumble's financial summary](https://www.sec.gov/Archives/edgar/data/1830043/000119312526495326/d123773dex99cxviii.htm), prior ID 72, has shaded methodology labels at left and commentary at right.

Shifting the learned position by 40 units either way with both checks returned no matches in the 110. Simply fixing the position at 100 recovered the same 20 plus one wrong-side match, ID 50. This weak difference cannot establish that learning beats a quarter-page guess.

## Stress the rule outside the screened sample

Scan the first path per SHA-256 in the entire local annotated archive, including logos, redactions and covers. There were 2,277 images from 31 CIKs. Reviewed all 309 raw flags on contact sheets, enlarging ambiguous examples. Exclude 18 Soho flags. The remaining 291 across 25 CIKs include earlier sample pages. Use a broader question here. Does a distinct narrow left column contain commentary or assumptions beside a quantitative exhibit? Include mixed panels and the wider Bumble process summaries. Exclude an empty column, titles alone, legends, aligned row labels, redacted exhibit placeholders and commentary beside prose alone. These are one reader's development labels, conditional on the raw screen. No estimate of archive recall is possible.

Broad shaded backgrounds dominated the initial false alarms. After inspection test two changes in the same height band. A clear gutter has under 10% shaded pixels from six to two units left of a candidate. A line count requires at least six separate runs of rows where at least 4% of pixels are darker than 180, from 4% of page width to 12 units before the learned position.

| Check | Retained of 34 usable | Other flags | Mean errors per initially flagged issuer |
|---|---:|---:|---:|
| Position only | 34 | 257 | 10.28 |
| Add clear gutter | 30 | 39 | 1.72 |
| Add line count only | 34 | 45 | 1.80 |
| Both | 30 | 12 | 0.64 |

Count missed and irrelevant candidates equally within each CIK. The interaction in mean errors is +7.40, indicating substantial overlap in what the two checks remove. With both, usable / selected changed from 18/33 to 18/22 at Accelerant, 12/35 to 12/15 at Clearwater and 4/32 to 0/0 at Bumble. The other 22 initially flagged issuers went from 0/191 to 0/5. The gutter excludes the tinted Bumble process panel in four related versions (archive IDs 255, 258, 261 and 263). Line count alone retains it, at the cost of inspecting 37 more images. The combined check still accepts peer charts, row labels and a PJT page with analyst quotations instead of a quantitative exhibit.

These results support a review aid only. Check the panel role before transferring spacing. For a decision, label full fresh books including screen negatives, withhold entire transaction families and advisers, compare a fixed quarter against a learned position, and measure reviewer effort as well as misses. No generation, banker votes or production change.

## Replay and method context

Run `uv run --offline --no-project --with pillow,numpy python scripts/divider_detect_probe.py` from the checkout with the original local public archive. The script checks the archive, prior sample and flag order, and prints each flag's path and four decisions. Two runs produced identical stdout using Python 3.13.14, Pillow 13.0.0 and NumPy 2.5.5. Pillow warned about one 134,640,000-pixel image. No inputs were dropped. An early diagnostic comprehension had a syntax error and was corrected before scoring. Synthetic checks covered an intact rule, shifted rule, blank panel, solid fill and removed rule.

Method search on 22 December 2026 used “document image page segmentation whitespace vertical projection profile Breuel” and “template detection document images strip repeated regions”. Selected [Breuel's research summary](https://www.dfki.de/fileadmin/user_upload/import/2000_HighPerfDocLayoutAna.pdf) for whitespace around column separators and [Document Image Analysis, chapter 2](https://cse.usf.edu/~r1k/DocumentImageAnalysis/DIA.pdf#page=84) for projection profiles. These explain the geometric cues. The thresholds and cross-book voting procedure are local hypotheses. No OCR, pretrained layout models or results from scanned-document benchmarks entered the comparison.
