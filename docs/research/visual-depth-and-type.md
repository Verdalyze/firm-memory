# Visual depth and typography in 2026 adviser material

Exploratory analysis on 22 December 2026. Three related OpenAI agents helped count, challenge and source the work. No second-provider run. The populations below answer different questions. Do not pool pages as independent evidence of client taste.

## Visual count and depth

I took six images per public book from eight books in seven filings. In filing image order retain pages with at least ten numeric matches in the archived transcription, then use Python Random(29).sample separately within each book. Shuffle the 48 selected images with Random(67). This enriches the sample for data displays. Titles, date strings and legal language sometimes include digits. Three pages were text / status rather than quantitative displays.

| Book and filing image source | Eligible / total | Data pages sampled | Multi-view pages | Views |
|---|---:|---:|---:|---:|
| [Barclays](https://www.sec.gov/Archives/edgar/data/1653558/000121390026114469/ea030984401ex99-c2.htm) | 26/33 | 6 | 2 | 13 |
| [Centerview and TD Cowen](https://www.sec.gov/Archives/edgar/data/1527753/000119312526377066/d81410dex99c6.htm) | 21/27 | 5 | 2 | 9 |
| [Houlihan Lokey](https://www.sec.gov/Archives/edgar/data/1997350/000110465926120740/tm2628180d1_ex99-cii.htm) | 37/50 | 6 | 3 | 13 |
| [Jefferies](https://www.sec.gov/Archives/edgar/data/1966287/000121390026123393/ea031294901ex99-cvii.htm) | 14/25 | 5 | 2 | 7 |
| [Moelis](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc3.htm) | 16/24 | 6 | 5 | 13 |
| [Morgan Stanley](https://www.sec.gov/Archives/edgar/data/1997350/000110465926120740/tm2628180d1_ex99-cix.htm) | 23/31 | 5 | 4 | 10 |
| [William Blair](https://www.sec.gov/Archives/edgar/data/703604/000119312526377697/d75849dex99cviii.htm) | 18/32 | 6 | 2 | 9 |
| [J.P. Morgan](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3.htm) | 9/12 | 6 | 5 | 31 |

A view is a separately readable chart, schedule, grid or numeric diagram. Count each repeated plot. Do not count legends, prose, isolated KPI callouts or embedded cell graphics separately. Group common axes and linked calculations into a family. Two separate readings of all 48 thumbnails agreed on 47 view counts and 47 family counts. On image ID 43 the second reader included the final WACC strip as a fourth view. On ID 41 the second reader separated company margin and cross-company gross profit per unit. I retained the second, more granular reading. Both readers had similar instructions and models. This is a robustness check.

Among the 45 pages, 20 have one view, 13 have two and 12 have three or more. 41–42 have one analytical family depending on the reader. The highest count is a cash flow schedule with twelve sensitivity grids. J.P. Morgan alone contributes 31/105 views. Excluding that book leaves 19/39 single-view pages. A blanket one-chart limit would remove useful comparisons. The sample cannot tell us what share of an entire pitch book should be graphical.

### Individual displays

For the second pass each page was assigned to one reader for full-size coding, using the second view count as the grouping guide. Each visual received an index, kind, number of printed values, series or quantitative columns, benchmark or summary flag, direct annotation flag and basis / period flag. Exclude axis ticks, years used as keys, notes and dashes. A visible cell can be a scenario assumption or subtotal. Include printed endpoints on continuous lines, not every sample. Count shared inputs where printed. The ledger contains 3,369 manually counted labels or cells, not distinct audited financial facts. The two first-pass readers agreed on the dominant view's broad value bin only 43/48 times. They initially differed on unlabeled lines. Dense tables and what constitutes a separate driver remain judgment calls.

| Group | Views | Median displayed numbers per view | Middle half | Median series or quantitative columns |
|---|---:|---:|---:|---:|
| All | 105 | 12 | 9–29 | 3 |
| On one-view pages | 20 | 66 | 32.75–101.25 | 6 |
| On two-view pages | 26 | 12 | 8.25–18 | 2 |
| On pages with 3+ views | 59 | 12 | 8.5–15 | 3 |
| Graphics alone on one-view pages | 4 | 10.5 | 7.75–19.25 | 2 |
| Graphics alone on multi-view pages | 27 | 12 | 7–12 | 2 |

The apparent depth difference is heavily confounded by tables. Sixteen of the twenty standalone views are tables, with median 80 values. The other 58 tables have median 12. Across all 105 displays, 54 have benchmarks or summary statistics and 17 have a direct interpretive annotation. Counting ink will underrate unlabelled series and overrate repetitive numbers. The relevant test is a primary comparison, a secondary lookup, and a caveat the reader can recover. See [the smaller-scale reader follow-up](exhibit-focus-transfer.md) and [the research review](visual-type-literature.md).

## Two approaches to typography

**Deal images.** Two readers agreed on the apparent primary heading style of 48 pages after excluding kickers. 42 title case, five sentence case and one mixed. All six exceptions came from one J.P. Morgan book. 24 heavier, 24 regular, all upright. Weight was consistent within each book. Apparent weight cannot establish a CSS weight. Across Tesseract sparse text results at confidence 70 or higher, matching at least two words of the reviewed title in the top fifth gave a median bounding height of 26.8 px at 1280 wide. At least eight numeric tokens were available on 35 pages, with a median box height of 11.1 px. No sampled William Blair page cleared this numeric threshold. OCR boxes are not nominal font sizes.

**Native PDF study.** 336 pages from 12 public 2026 presentations and market reports. Sources in [bank examples](layout-examples.md), [boutiques](boutique-coverage.md), [independents](independent-coverage.md), [Houlihan Lokey](modern-advisers.md) and [type history](design-editions.md). Used the existing rotation- and paint-aware [screen](../../scripts/modern_type_probe.py). 217 passed. Lincoln facilities and PWP October yielded zero. Excluded 27 non-content or suspicious pages such as giant metrics selected as titles. Retained 190 pages from ten publications. Not all retained headings were visually verified. Classification uses reported font names and PDF flags. A bottom band is a proxy for notes. A numeric span needs at least two digits and at most three letters. Printed metrics are normalized to 1280 px wide with aspect preserved. Body mode is weighted by span length after trimming outer whitespace in the 22–89% band. Bottom spans start at 89% or lower and must have at least ten characters and size at most 16 px. Require 20 eligible characters per band. Page summaries use equal page weights, so prolific series dominate.

| Metric | Eligible pages | Median px | Middle half px |
|---|---:|---:|---:|
| Heading em | 190 | 33.38 | 29.28–35.63 |
| Body mode em | 190 | 15.3 | 12.25–17.7 |
| Numeric mode em | 129 | 13.7 | 12–16 |
| Bottom band mode em | 148 | 10.2 | 9.3–12.93 |
| Heading capital ink | 176 | 22 | 20–25 |
| Lowercase ink at body mode | 186 | 8 | 6–9 |
| Digit ink at body mode | 152 | 10 | 8–12 |

Ink approximations use the middle 80% of each rendered glyph width. Estimate background by modal RGB and count the vertical extent of pixels closer than half the background-to-foreground Manhattan distance from the foreground. Exclude contrast below 100 and implausible extents outside 30–88% of em. Selected capitals and lowercase letters avoid descenders. These are visible-height proxies. Hinting, rotation, occlusion and font substitution can change them. The median title-to-body ratio is 2.24. For the 78 pages wider than 1.65 aspect, title and body medians fall to 29.28 and 14.4 px. Per-book values are more useful than one default.

Titles had 108 bold, 26 semibold and 56 other weights. None detected italic or uppercase. In the body, median character share was 5.29% bold, excluding semibold. 38 pages used any italic body text. On those pages the median share was 9.06%. Only 26 pages had a span of five or more letters all in capitals. The 34 pages with italic bottom-band text came exclusively from two books. Treat emphasis as a role and product decision. No evidence here identifies AI authorship.

### Matched typography changes

Used the [existing sales comparison](exhibit-focus-transfer.md), D, a generated page with the original Moelis title. Regular Arial 34 px mixed case took 519.1 px in Chromium, regular uppercase 593.3 px, bold mixed case 543.6 px, bold uppercase 598.9 px and mixed italic regular 518.5 px. Preserve wrapping by measuring the actual font and title.

Across 45 numeric cells, cross 14/18/22 px with upright/italic and 400/700 weight. Render 1280 wide, downsample to 816 and 480. Crop the values, run Tesseract PSM 6, assign to nearest expected cell center and score exact strings including parentheses. After observing repeated missing cells, rerun after tripling the crop dimensions and with yellow fill replaced by white. Same values, cells and positions in each arm. This is adaptive, not a preference experiment.

| Width | Original | White fill | Original enlarged | White fill enlarged |
|---|---:|---:|---:|---:|
| 480 | 0 | 0 | 271 | 267 |
| 816 | 228 | 275 | 463 | 533 |
| 1280 | 463 | 515 | 474 | 540 |

Each cell above is out of 540 repeated readings, not independent examples. The sign changes at 480. Do not remove highlights in the user-facing deck or infer a universal font-size minimum. Keep original design evidence and a separate diagnostic reading when needed. A screen reader, projected deck and printed book require separate evaluation.

## Local replay

In ignored corpus/research/visual-type keep manifest.json, panel sheets, the two reviewer CSVs, individual*.csv, headings*.csv and the raw OCR. Run page_sample.py from repo root, then ocr.py from the study folder. For native measurements use native.py then clean.py. Run summary.py and aggregate.py on the completed reviewer and experiment records. type_trials.py, upsample.py and their 2 variants require Playwright, local Chromium headless shell 1260, Pillow and Tesseract. ledger.py exports both CSVs. book.py builds the report with ReportLab and local Arial. The literature note has a separate search log. No change to production or frozen benchmarks.
