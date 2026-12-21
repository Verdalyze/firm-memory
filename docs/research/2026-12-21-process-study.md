# Reading a process funnel across multiple rounds

This is an open-reference AvidXchange case. The generating agent saw all ten pages of the [May 5 process overview](https://www.sec.gov/Archives/edgar/data/1858257/000114036125022856/ny20049415x2_exc23.htm) and reproduced image 9, printed page 9. Page 3 identifies FT Partners and Barclays as advisers. The cover carries no adviser mark. We made no inference about sole authorship. The June filing date differs from the May analysis date.

## The reconciliation changed the slide

The filing text lists totals out of order. Read from the image, the five rows show 18, 10, 6, 3 and 1. Each of the first four reconciles to sponsor plus strategic counts. The last row switches to proposals. Its one sponsor and one strategic participant submitted a joint bid. The original final bullet repeats the name TPG for both roles. The footnote, both marks and pages 3 and 8 support identifying Corpay as the minority investor. Both new slides correct that attribution. The original stays untouched.

Stage totals fall by eight, four and three. These are differences in counts across all rounds. New bidders appeared during the process, so the gaps cannot identify individual withdrawals. Nine parties demonstrated enough interest for data room access. That count cannot replace the ten under NDA. TPG's four indications still count as a single lead bidder. Adding them to the two other leads would double the lead count. Two other leads ultimately withdrew.

The sale-process chronology has unresolved date differences. For example, the chart on page 7 and the narrative on pages 3 and 8 give different timing for second-round activity. The exhibit makes no claim about the exact date or later transaction outcome.

## Design test

The first PowerPoint version had inherited shadow effects, a heading touching its rule and awkward final words stranded on separate lines. We removed theme effects, adjusted title and row type, raised the right header and rewrapped the text. The faithful version uses solid separators and arrows in place of dashes and gradients. A discreet source line explains the correction. Both marks come from the 700 by 394 pixel public source. They soften under enlargement.

The editorial alternative uses bar lengths for the four comparable stages, prints the count differences, and isolates the final proposal beside the historical marks. A first pass left the relationship between the color key and segments ambiguous. The second pass uses explicit color samples. This version shortens process definitions and omits the details of discussions with management. Use the faithful variant when those details matter. All bars and text are PowerPoint shapes. They are editable but lack a linked chart workbook.

LibreOffice exported each version as one page. Each PDF was reviewed beside the original. No text clipping or overlap was visible. Dollar-token review showed no changes. Three incorrect-count fixtures failed reconciliation as intended. The check assumes verified participant counts and one confirmed joint bid. It cannot infer a consortium or detect a simultaneous error in inputs and totals. This is one case without a banker preference score.

## Local reproduction

The scripts are case-specific experiments. Source files, transcriptions, crops and outputs stay outside Git. Use the archived filing at the path in scripts/process_study.py. The generic parser rejected the print layout. The custom parser checks image order and records hashes. It uses the native text on pages 1–3 and 9–10. In the local output directory supply transcribed.json with verified page strings keyed by 4 through 8 as JSON strings. The native layer there is absent or limited to a redaction marker. Use visible content only and retain all redactions. The source images remain authoritative for line charts.

Create the packet with process_study.packet() and save it as packet.json in the output directory. Review and crop the marks there using scripts/reference_marks.py. The TPG and Corpay bounds are [98,332,142,354] and [143,332,200,354]. Use lowercase IDs and a marks subdirectory. Run scripts/process_study.py and scripts/process_study_modern.py with python-pptx. Export Process.pptx and Modern.pptx to PDFs of the same names in that directory. Run scripts/process_study_review.py with pypdfium2, pypdf and ReportLab to regenerate both comparison pages.

## Second editorial test

Modern2 restores the highly active post-NDA threshold and the requirement to submit an indication as lead bidder. The interpretation now follows the three private equity bidders through two withdrawals to a single remaining proposal. TPG's four submissions remain separate from the party count. The ten-page source contains no sharper alternative marks, so both are scaled down. Their original limits remain visible.

The revised study uses Noto Serif and Liberation Sans. The exported PDF embeds both families. The editable file requires the fonts on the recipient's machine for identical line breaks. After local export we checked the source comparison, dollar tokens, stage labels and text fit again. Use Modern2.pptx and Modern2.pdf for the editorial comparison. The original experiment remains at commit 4635e30.
