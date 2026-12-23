# Locating a recurring exhibit in a new public deck

23 December 2026. In [V07](protocols/V07.md), **one reviewed historical page led to 23 correct first choices in 24 later presentations**. The full combination scored 22. The prespecified comparison failed. An elaborate vote can dilute strong evidence. No arm is approved to write a firm memory automatically.

## What we tested

Two readers working with the same analytical definitions independently assigned one page in each of the 24 [new presentations](rendered-vintage.md). They agreed on 24/24. The first reader also defined the historical roles. These are model-assisted annotations and no bankers rated the results. The examples are deliberately recurring quarterly disclosures. Every target had a unique match. Presence recall and false acceptance when absent are different questions.

The matcher got one analyst-style description per series and, where assigned, the last eligible pre-2026 example from that series. It could inspect the incoming PDF for the indexing task. It never received a later page label, supporting quote, note or information about which topics were present. Predictions were frozen before the answer sheets were opened. Page indices refer to PDF positions with the cover counted as page 1.

| Evidence | Canada / 15 | Nordic / 9 | Correct / 24 | In first three / 24 | No selection | Wrong selections |
|---|---:|---:|---:|---:|---:|---:|
| Same ordinal | 5 | 3 | 8 | 8 | 3 | 13 |
| Plain task text | 3 | 0 | 3 | 6 | 0 | 21 |
| Prior exhibit text | 15 | 8 | 23 | 24 | 0 | 1 |
| Prior exhibit image grid | 11 | 9 | 20 | 24 | 0 | 4 |
| Combined task and prior text | 12 | 1 | 13 | 21 | 0 | 11 |
| Combined task, prior text and grid | 13 | 9 | 22 | 24 | 0 | 2 |
| Agreement required | 6 | 0 | 6 | 6 | 18 | 0 |

Selection agreement across all three signals left just six cases for review, all Canadian. Its six correct choices cannot establish precision on a missing comparison. Two-way fusion produced one first-rank tie, resolved by PDF order. The image-only approach used a local normalized distribution of visible edges. This did not test sharing or redacting a file.

The three-way combination and prior text alone both found 21 first choices, the combination gained one and lost two. Its paired difference was -4.17 percentage points with publisher resample interval -25.0 to +12.5. The two losses were TD and the win was KONE. Each of the other six issuers tied. Per-panel differences were -13.33 and +11.11 points. All second-reader and agreement-only figures equal the first-reader figures. A separate calculation checked the two ledgers, abstentions, intervals and top-three counts.

## Visually checked disagreements

- In TD's [Q1 p8](https://www.td.com/content/dam/tdcom/canada/about-td/pdf/quarterly-results/2026/q1/2026-q1-results-presentation-en.pdf#page=8) and [Q2 p9](https://www.td.com/content/dam/tdcom/canada/about-td/pdf/quarterly-results/2026/q2/2026-q2-results-presentation-en.pdf#page=9) the combined ranking chose consolidated highlights. These panels use a left narrative, financial schedule at right and the same green lettering as the Canadian business. The requested division is on [Q1 p10](https://www.td.com/content/dam/tdcom/canada/about-td/pdf/quarterly-results/2026/q1/2026-q1-results-presentation-en.pdf#page=10) and [Q2 p10](https://www.td.com/content/dam/tdcom/canada/about-td/pdf/quarterly-results/2026/q2/2026-q2-results-presentation-en.pdf#page=10). Revenue differs by billions. Both the trusted text and the edge grid got the segment right.
- In KONE's [Q1 p9](https://delivery-p157703-e1667111.adobeaemcloud.com/adobe/assets/urn:aaid:aem:99e38051-91ca-4e86-b306-cb4720fcd48b/renditions/original/as/KONE_Q12026_Presentation.pdf#page=9) text matching chose orders received. [Q1 p10](https://delivery-p157703-e1667111.adobeaemcloud.com/adobe/assets/urn:aaid:aem:99e38051-91ca-4e86-b306-cb4720fcd48b/renditions/original/as/KONE_Q12026_Presentation.pdf#page=10) shows sales. Both pair a multiyear column series with a waterfall, a regional inset and a currency adjustment. The correct page keeps installations, service and modernization separate. The combined ranking recovered this case. The task by itself proposed a currency slide.
- On CIBC's [Q2 pp16 and 18](https://www.cibc.com/content/dam/cibc-public-assets/about-cibc/investor-relations/pdfs/quarterly-results/2026/q226presentation-en.pdf#page=16), the image grid switched from Canadian personal and business banking to US commercial banking and wealth management. Both use a reported and adjusted schedule and three small exhibits. Page 18 changes the population and currency.

Store the measured variable, population, comparison period and basis with a reference. Match the analytical question before copying its visual instructions. For a reviewer, a short list with those distinctions is more useful than a single unexplained match. In these data 24/24 true pages appeared in the first three candidates for each of text, geometry and three-way fusion. That leaves the open question of which records to reject.

## Replay

Run `python -m scripts.design_roles MANIFEST MAPPING APPROVED docs/research/protocols/V07-tasks.jsonl NEW_OUTPUT --digest DIGEST` using the [V06](protocols/V06.md) files and environment. APPROVED is a local JSON map from historical source hashes to one-based interior pages for a particular analytical task per series. Reject 2026 keys, unknown hashes or covers. No raw words are written to the prediction file. Use the frozen task and answer digests in [V07](protocols/V07.md). The approved-file SHA-256 prefixes are 3ac78a675266 and 53f8ffece100. The Canadian and industrial prediction prefixes were 753a0e9d58b7 and 6126b27a7bd7 on both runs.

Independent review inputs, target labels, extracted content and predictions remain local. Another checkout will require access to corresponding approved page labels. Publishing a scoring rule does not provide a new blind test of these already inspected pages.
