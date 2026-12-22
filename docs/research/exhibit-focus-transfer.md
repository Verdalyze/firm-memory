# Do secondary lookups survive a focused question?

Exploratory open-reference follow-up to [the two-book pilot](exhibit-focus-pilot.md). Four different transaction families from the existing operating archive. New to this comparison, familiar to the project. Three books share Moelis design. No evidence about independent preference or general market prevalence. Use existing studio/analysis.json questions 6, 7, 9, 10 with all images and book text available to both arms. The local packet for 9 uses the archived page transcriptions in filing order because the HTML page boundary parser rejected the source. Check against images.

Two OpenAI authors each produce four single-page HTML exhibits in opposite order. Both follow the focused exhibit brief. Add a source inventory and preserve every cell in North 6 and 10, South 7 and 9. This is a crossover within writers, with possible carryover. No answer keys for authors. Compare first exports before editorial changes.

| Source, filing image | Primary answer | Secondary lookup | Qualification |
|---|---|---|---|
| [Goldman Sachs, 21](https://www.sec.gov/Archives/edgar/data/1733443/000110465925125664/tm2534188d1_ex99-cii.htm) | Unidentified share roughly 49% to 95%, 2028 to 2029 | 2026 Amazon $99.1m and other identified $73.7m | Other identified means production begins within 12 months |
| [Moelis, 6](https://www.sec.gov/Archives/edgar/data/1856236/000119312526102445/d51338dex99ciii.htm) | Full year company baseline minus 0.6%, plus 4.2 points to 3.6% | Q3 initiative impact mature 7.2 and ramping 7.8 points | Implementation 4 to 18 months |
| [Moelis, 5](https://www.sec.gov/Archives/edgar/data/1638833/000110465926134396/tm2630555d2_ex16-cxv.htm) | $1bn of $1.075bn or about 93% after 2026 | 2031E total $144m and 2027 vintage $33m | ~$170m under LOI for possible 2026 closings, distinct from modeled spend |
| [Moelis, 5](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc3.htm) | UK 25% vs US 10% premium in 2028E | 2026E non-US volume US 49%, UK 65% | Distinguish actual from projected and identify classification basis |

One point per column, require all components via labels or text. No credit for recalculation. Missing render scores zero. Check review independently against original images, identify factual errors, collision and source visual loss separately. Follow with a data-label swap test. No production promotion from four pairs.

## Results

All 126 underlying page images matched the stored packet hashes at review. Eight first drafts rendered out of eight. Both arms scored 12/12. The source checker reviewed the locked three components on each page. The checker knew the protocol, and the authors saw the page images. This is a ceiling on this instrument. There is no demonstrated improvement from adding a full inventory instruction.

| Case | Focused / full inventory | Source comparison |
|---|---|---|
| Revenue visibility | B 111 / A 111 | Both retained all eight annual totals and 15 components. B labeled totals above the bars. A provided a separate percentage row. |
| Same-store sales | C 111 / D 111 | Both retained 45 values. D spelled out the 4.2-point lift and preserved separate baseline and initiative rows by period. |
| Acquisitions | F 111 / E 111 | F retained the stacked vintage trends with small labels. E replaced them with a readable matrix, losing the visual trend despite preserving the data. |
| Market mix | G 111 / H 111 | Both changed two country panels to paired bars by year. H separated forecast years with a background. Both recorded the source's duplicate Acura classification. |

Two subsequent directed edits sit outside the scores. I combines F's stacks with E's exact-value matrix and aligns years across the spend bars, vintage stacks and rows. J restores the original country panels and adds annual UK minus US premium gaps. The selected set B, D, I, J is an editorial choice. A useful alternative for cross-country comparison remains H. The bank logos are omitted as authorship marks. Sources and qualifications remain on each page. Three of the four sources were from Moelis, so this sample provides limited style diversity.

The exported selection was checked using PDF word centers, column grouping and top-to-bottom order. 23 revenue figures, 45 sales figures, 21 acquisition contributions and 36 market mix shares matched. The sales key comes from the filing text, the others from visual transcription. This does not check every footnote or chart geometry. The acquisitions source prints $109m for 2030 while displayed contributions sum to $110m. Retain the reported total and disclose rounding risk. No pair of text ranges overlapped by more than 3 horizontal and 5 vertical CSS pixels and none fell outside the canvas in ten exports. Small text and chart interference still need visual review.

## Stress tests after scoring

These test whether a revised export changed relative to a prior one. An error already present in both versions can pass.

- On A–H, exchange 15 unequal same-length amounts or percentages and five period pairs per exhibit. Each mutation is a separate Chromium PDF. A bag of recognized numeric and year tokens missed all 160. Checking token centers relative to the centroid within 6 PDF points flagged all 160 and accepted eight unchanged and sixteen translated controls. A stricter 2-point version flagged three 6-pixel translations. This exploratory choice is sensitive to reflow. The comparison allows nearest matches and cannot guarantee uniqueness in crowded areas.
- On A–J, alter only vector shapes. All 85 local fill swaps and 71 height reductions of six CSS pixels preserved extracted text. Comparing rectangle geometry and group membership detected all 156 changes. All ten unmodified and ten globally relabeled palettes retained the same groups. Selection used rectangles 22–125 CSS pixels wide and taller than nine, including table highlights. This is a mechanical intervention, not 156 independent deals or proof of a financial error. The same assignments can still be illegible.
- Direct PDF rectangles yielded no usable marks on seven earlier Moelis Office exports. Recognizing closed four- and five-segment rectangular outlines recovered nine per page. Header-only and side-only changes split the color groups. Uniform replacements preserved them. A change in groups can be intentional.
- Across 632 archived PDFs with matching PowerPoint filenames, 628 remained after file-byte deduplication. All 1,610 pages identified LibreOffice as producer. Native rectangle commands alone found zero pages after removing page backgrounds. The outline path found marks on 1,369 pages. 1,144 had at least two repeated fills. Of the 241 without marks, 210 had only background or unfilled paths, 30 had curved fills and one had another geometry. These are extraction counts, not accuracy or unique transactions. Neither a singleton color swap nor a global remap can be distinguished by grouping alone. A change to lines, logos or text may be invisible to the shape diagnostic.

## Replay

Local materials in ignored corpus/research/focus-transfer include books, prompts, frozen first HTML, revised HTML, full exports and source comparisons. From that directory use Playwright with Chromium headless shell 1260 and PyMuPDF. Run render.py first and next.py revised (existing outputs skipped), review.py, check.py, swap.py and vectors.py. Run archive.py from the repository root using its relative path. The original authors were fresh OpenAI contexts with separate folders by instruction, no enforced filesystem isolation. The coded page order was 6, 7, 9, 10 for North and reversed for South. No outside author received material.

The reusable diagnostic runs with `uv run --no-project --with pymupdf python scripts/exhibit_vectors.py before.pdf after.pdf`. Compare two exports of the same layout only. Treat "no marks" as unsupported. Tests include a synthetic PDF round trip. This is an offline research tool, with no changes to the default renderer or MCP instructions.

### Final geometry readback

Using the selected PDF's filled vector rectangles and the last column in each plot as scale anchor, checked the relative heights of 18 revenue segments, six spend bars, 21 acquisition contributions and 36 vehicle shares. The first model normalized revenue segment sums to printed totals. Its maximum discrepancy of $0.054m exceeded a $0.05m diagnostic cutoff. The revenue plot actually draws the rounded components directly. The vintage plot allocates each published total proportionately, and the mix plots normalize each market-year to 100%. After specifying those distinct conventions all 81 heights agree to within 0.001 in the respective chart units. This is a post hoc consistency check. It cannot test absolute scale and does not resolve underlying rounding differences.

## Reduced-size reading test

An exploratory follow-up after selection. Each of nine fresh OpenAI reader contexts received one pair of rendered JPEGs and the six questions below, with no original files or keys. One pass used 816 × 459, two used 480 × 270. Direct rendering from the PDF with PyMuPDF at width / 960 and JPEG quality 94. Archived locally under readers. No resizing by the reader was requested. The smaller repeat followed an observed difference. Treat the contexts as related model reads, not independent participants.

1. 2031E total and 2027 vintage contribution ($144m and $33m).
2. Increase in 2028 vintage between 2029 and 2031 ($6m).
3. Do displayed 2030 parts add to the reported total? No, $110m vs $109m.
4. UK premium share less US in 2024 and 2027 (18 and 14 percentage points).
5. Smallest gap year (2027).
6. Non-US volume shares for 2026 in US and UK (49% and 65%).

C means fully correct with no stated uncertainty. U includes tentative right or wrong answers and withheld values. W means a wrong answer without stated uncertainty. This coding is retrospective.

| Pair | 816 | 480 first | 480 repeat |
|---|---|---|---|
| E matrix and G paired bars | CCCCCC | CCCUCU | CCCUCC |
| F labels inside stacks and H paired bars | CCCCCC | UUUWCC | UUUWCC |
| I aligned table plus stacks and J gap row | CCCCCC | CCCCCC | CCCCCC |

Both 480 readers of F tentatively reported $32m for the $33m vintage. Both H readers gave 16 rather than 18 points in 2024. Counting tentative numerical guesses as correct where applicable gives 6 and 5 on E/G, 2 and 3 on F/H, and 6 and 6 on I/J. The I/J readers still reported difficulty tracking the small matrix rows. The two tasks favor exact lookups and the gap row directly answers two questions. These tests cannot measure banker preference, speed, real device rendering or the value of the graph for trend reading. Preserve both the display and lookup options for independent testing on different inputs.
