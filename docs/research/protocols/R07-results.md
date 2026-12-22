# R07. Reading the compact forecast

[Plan](R07.md) frozen before OCR. Open-reference mechanical experiment on Project Seam using the [existing IHS page mapping](../seam-cim.md). One fictional case, one system, no human reading times. Preserve separate pages as the control. A 10.5 point layout passed the original position check while losing nearly half its numbers in OCR at 1280 pixels. Minimum empty space alone would have selected the version with the most position errors.

## Original comparison

Each numeric column reports exact matches out of the same 91 cells. PDF uses native text positions. Image widths use Tesseract. Blank 2026 values are explicit n/a on the common calendar. They are outside the 91. Header counts at 1280 include repeated year labels.

| Layout | PDF | 960 | 1280 | 1920 | Headers 1280 |
|---|---:|---:|---:|---:|---:|
| Original pages 24 and 26 together | 91 | 72 | 83 | 89 | 9/9 |
| 10.5 pt, own years | 91 | 7 | 44 | 86 | 4/18 |
| 10.5 pt, common years | 87 | 20 | 70 | 78 | 18/20 |
| 11.5 pt, own years | 87 | 17 | 43 | 84 | 10/18 |
| 11.5 pt, common years | 79 | 13 | 65 | 75 | 20/20 |

All four single-page variants rendered. All native cells matched the originals by label, year and value. Three variants failed the PDF check. The last cash flow row drifted in both middle arms. In the fourth, a wrapped maintenance label pushed subsequent rows down. At 1280 pixels the effect of common years was +26 cells at 10.5 points and +22 at 11.5, an interaction of −4 cells. These figures include the failed renders. The common calendar added nine n/a entries. Direct text placement recovered eight and seven, respectively. Each original layout placed every year header correctly in PDF.

## Adaptive repair, kept separate

Retain the same 565-unit tables and 27-unit rows. Change left and right cell margins from 9 to 4, top and bottom from 2 to 1, and cash row-label share from 44% or 40% to 48%. Keep the 40% operating label column. These are combined interventions. All four exported layouts now match all 91 figures, all headers and all expected n/a entries at their expected PDF positions.

| Layout | PDF | 960 | 1280 | 1920 | Headers 1280 |
|---|---:|---:|---:|---:|---:|
| 10.5 pt, own years | 91 | 10 | 47 | 88 | 4/18 |
| 10.5 pt, common years | 91 | 11 | 42 | 84 | 10/20 |
| 11.5 pt, own years | 91 | 35 | 79 | 86 | 18/18 |
| 11.5 pt, common years | 91 | 32 | 77 | 87 | 20/20 |

Interaction at 1280 is +3. The small apparent advantage of separate calendars at 11.5 points reverses at 1920. The lower-resolution performance argues for a larger viewing surface or separate schedules when exact machine extraction at small sizes matters. The comparison is sensitive to OCR grouping. For example, adjacent year headers can be merged into one token. A shifted cell can still be readable in context, and a center-point match cannot rule out clipping. These results do not establish how easily a person can trace a particular figure.

## Reproduction

From the root run scripts/r07_readback.py with Python 3.12 and Pillow, then call run(STUDY.with_name("r07b")) in the same module. Inputs are local under corpus/research/seam/second in r07 and r07b PPTX/PDF pairs, and second-output/Project-Seam-Revised. Local authoring files r07.py and r07.mjs use the previously retained compact.mjs source. Repaired authoring file r07b.mjs differs in margins, cash column proportions and destination. LibreOffice 26.8.1.1, Poppler pdftotext and pdftoppm, Tesseract 5.5.2. The score JSON was byte-identical on both reruns. A separate contact sheet read during rerendering encountered an incomplete PNG. Retried after the writer exited and inspected all eight pages. No score was lost. Unit checks cover sign, period swap, missing or duplicated row, benign reordering and simulated rendered drift.

Method context, 22 December 2026. Searched “PubTables 1M GriTS content location structure table extraction paper microsoft research ground truth cells”. [Microsoft's table extraction project](https://github.com/microsoft/table-transformer) distinguishes cell content from location. The local probe uses known native rectangles and exact values, not their learned detector or grid similarity metric. Excluded comparisons with scientific document extraction scores. The reference does not validate OCR as a banker preference measure.

## Independent visual readback after the main test

Post-hoc stress check. Two OpenAI models (GPT-6.3 Astra and GPT-6.2 Astra, high reasoning) each saw each repaired 11.5 point page at 960 pixels wide, with fresh context per image. Four single-image runs, no OCR or access to the original figures. The instruction asked for exact transcription with uncertain cells marked. Compare the multiset of row label, header and signed value using check_transcription(STUDY.with_name("r07b"), page, prefix) for pages 3 and 4 and prefixes blind and second, respectively.

Both models recovered 91/91 financial figures on each layout. Both also recovered all nine explicit n/a cells where present. There were no extra tuples. The same two images yielded 35 and 32 exact figure matches with page-level OCR. The two models independently chose different panel traversal orders on both pages. GPT-6.3 went across each row. GPT-6.2 went down each column. Both paths should remain interpretable. This is one repeated dataset on selected layouts, not four independent deals. These transcriptions have no bearing on reviewer taste or human reading speed.
