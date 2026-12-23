# Which design evidence survives masking?

Exploratory checks, 23 December 2026. Keep original public evidence local. A style comparison can succeed while a document still reveals its text or assigns the wrong style to individual labels. None of these tests validates anonymization, evaluates a generated slide or changes the V02/V03 decisions.

## PDF visibility and removal

We used one mapped operating question per issuer in the [V03 sources](protocols/V03-sources.csv), three 2026 fiscal quarters each. OMV omitted the sequential Energy bridge all three times. The 15 available pages across five issuers yielded 1,024 nonblank native spans, 509 drawn paths and 228 image placements. Tests used temporary in-memory copies without following links.

- Omitting text from a local signature retained all 1,024 font, size, flag, color and box tuples after serialization by construction. Signatures can still reveal structure or lengths.
- Removing native text before extraction left zero extractable characters while retaining all 509 path and 228 image signatures. Median changed pixel area was 3.68% at 1,200 px width, counting a change over 8 in any RGB channel. A copy without intervention had median 0%, though only 6/15 were pixel-identical. Drawing white masks over span boxes added 1,024 paths and changed a median 11.69% of pixels.
- **The Mercedes-Benz Cars EBIT bridge remained readable after native text removal.** On PDF page 8 of Q2 and Q3, OCR still matched 79/79 and 82/82 distinct originally readable native tokens. Q1 retained 0/73. The baseline intersects Tesseract's 1,600 px reading with native words of four or more letters or numbers of two or more digits. A failed OCR match cannot prove erasure. Across all 15 pages, 167/937 baseline token matches remained after text-only removal. White span boxes and boxes with image pixel removal each retained 6/937. Both still showed fragments on the Q3 bridge despite zero matched tokens on that page.
- Two readers independently identified 88 of 98 text traces at zero opacity on each affected Mercedes page. In Q3 these carry 806 of 816 traced characters. The hidden Calibri layer is poor evidence of visible type. Q1 had zero of 57 transparent traces. The PDF producer changed from Adobe PDF Library to PowerPoint and image placements rose from 6 to 91 to 92. A separate trace check across all 49 mapped pages found six earlier Siemens pages with four invisible traces each. Trace counts alone do not establish what is visible.

For local extraction, check opacity, occlusion and rendering contribution before learning font taste. Treat image text as independently sensitive. No modified PDF or workbook from these probes is suitable for sharing.

## Excel occupancy and assignment

Offline XML checks on 18 [V02](protocols/V02-sources.csv) workbooks, three per issuer, evaluated no formulas and followed no links. Match worksheets by original file and ordinal. Of 344 visible sheets, 334 originally contained at least 20 populated visible cells. Score the mean histogram intersection of face, size, color and row-height/column-width evidence against the same sheet. Unsupported sheets score zero. Average sheets within books, then books equally.

| Intervention | Supported of 334 | Mean agreement / 100 |
|---|---:|---:|
| Neutral marker at each populated address | 334 | 100 |
| Clear payloads, keep cell nodes and styles | 0 | 0 |
| Restore markers using original occupancy | 334 | 100 |
| Delete populated nodes | 0 | 0 |
| Delete text-typed cells in first three populated rows | 331 | 95.57 |
| Delete all text-typed cells | 306 | 68.62 |
| Reset style references to default | 334 | 44.40 |
| Shuffle style references within each sheet | 334 | 100 |

Blanking preserved all 59,134 occupied address/style pairs but lost the population signal required for scoring. Even deletion retained all 334 sheet dimension records and 1,407 merged ranges. Text types are proxies for labels and can include cached results. Removing them left 0/12 BASF and 78/78 Mercedes sheets eligible.

Shuffling changed the measured face, size or color at 39,634 addresses (67.0%), including 11,788 of 16,979 text-typed addresses, without disturbing the marginal distributions. A useful assignment test must check local coordinates and roles. Hidden content, shared strings, conditional formatting, number formats, formulas and other package parts remain outside this check.

## Can page evidence separate redesign from new numbers?

We visually mapped 49 same-role pages from six issuers, fiscal Q1 through Q3 of 2024–26. There are 43 adjacent observations within roles, including gaps over annual editions. Before computing distances, we marked eight persistent framing changes on the contact sheets. BASF first changes in 2025Q1, Eni and Mercedes in 2025Q1 and 2026Q1, OMV in 2024Q2, Repsol in 2025Q2 and Siemens in 2026Q1. These are reader labels, with just one earlier example each for BASF and OMV. They establish neither the exact transition date nor publisher intent.

| Evidence | Changes localized with count given / 8 | Detected with issuer held out / 8 | False alerts / 35 |
|---|---:|---:|---:|
| Font, half-point size and weight/slant | 6 | 7 | 7 |
| Native text footprint | 8 | 6 | 8 |
| Image footprint | 7 | 8 | 2 |
| Nontext composite | 7 | 7 | 2 |
| Equal font and nontext weighting | 8 | 7 | 1 |
| Rendered RGB difference | 8 | 8 | 4 |

Column two ranks the largest changes per issuer given the true count. The exploratory follow-up instead chose a threshold on the other five issuers minimizing the sum of false-positive and missed-event rates, preferring the larger threshold on ties. Thresholds use adjacent distance midpoints. Geometry uses Jaccard distance on a 24 × 16 bounding-box grid. The nontext mean combines images, vector boxes and color-tagged fills covering at least 2.5% of the page by bounding box. Font distance is one minus character-weighted histogram intersection. RGB is mean absolute difference at 288 × 162. The visual labels and features come from the same pages. This is a diagnostic, not a blinded validation.

The combined threshold missed BASF and falsely flagged Mercedes 2026Q2. Taking the smaller change to the next two observations lowered combined count-guided hits from eight to seven on 37 comparable transitions. Full-page vector boxes caused ties in all six series. Dropping boxes above 85% of canvas improved vector-only localization to six but reduced the combined result to seven. Keep these as review signals. Do not auto-retire a template from one static change.

## Replay and next test

Ignored local evidence lives under `corpus/research/vintage-masking/`. Run each script from its directory. Start with `excel/probe.py` and `pdf/probe.py` plus `pdf/ocr.py` (PyMuPDF 2.3, Tesseract 5.5.2). Each produced identical results on replay. For the design comparison run `design/measure.py`, `transfer.py`, `visibility.py` and the post-hoc `trimmed.py` with PyMuPDF 1.26.7, Pillow and NumPy. Two runs of measure.py produced identical CSV bytes. The role map SHA-256 is `b1506a0b4540d55208b4e361ba8fea5faf027a7a06fa9b6f08e9d6b4e5e522b7`.

Port the occupancy and style-shuffle controls, invisible-trace check and rendered removal check as synthetic regression tests first. Test a new issuer with independently labeled templates and vary content and exporter separately. Measure address-level role correctness and false redesign alerts before considering any production change.
