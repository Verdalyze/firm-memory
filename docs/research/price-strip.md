# When a price label breaks the comparison

23 December 2026. Exploratory regression work after reviewing [AUTO synthesis](2026-12-23-auto-synthesis.md). This is a repair on known failures. It cannot measure preference, authoring accuracy or transfer to a new client. The original run and its scores remain frozen.

## What the reader saw

Two close reference prices repeatedly printed as one token in the implied metrics below a valuation range chart. The chart used actual positions along an axis. The code sized every table column as if all prices were a full tick apart. A separate precheck asked the generator to drop a price when the gap was below 0.4 ticks. The fallback bypassed that protection. A repeated amount inside a line caption also produced such pairs as an offer label containing its own price directly above the same price again.

For each column use the midpoints to its neighbors as limits. Keep the axis point within the cell, keep all values under their own header, preserve centered placement where it fits and add a short leader for a visible shift. Reject indistinguishable printed headers, reversed order and cells that still cannot fit. Leave the economic comparison intact. In native v2 headings and the range-table alternative, move an exactly repeated currency amount into the value line, retaining the currency, date and cash qualifier. Preserve unrecognized and conflicting strings for inspection.

## Test 1 · Fix the chosen layout

The 24 archived plans requested 216 pages and drew 202. This replay takes the 104 range analysis requests, 13 source frames crossed with four house profiles and two canvases. Eight were missing. Of 96 available pages, 75 used a range chart including 61 price strips. A further 21 were range-table alternatives with reference prices. Verify the selected slide against the stored candidate and keep its style, layout and other options unchanged. Apply the same price-cell split to the saved table alternatives. Export both versions through LibreOffice with the delivery font configuration and inspect the slide XML, PDF word boxes and page images.

| Check on the same 96 layouts | Original | Revised |
|---|---:|---:|
| Pages with intersecting boxes in the price rows | 12 | 0 |
| Intersecting pairs | 28 | 0 |
| PDFs where two prices became one token | 11 | 0 |
| Pages with substantial word-box overlap in the PDF | 2 | 0 |
| Pages with a flag in the initial delivery check | 21 | 13 |
| Pages with a flag after the independent [letter-spacing correction](export-fonts.md) | 11 | 0 |

All 12 problem pages were fallbacks from three variants of one Goldman Sachs case. These are dependent redraws. The XML changes removed 187 redundant amounts on 75 pages, 156 on charts and 31 in reference panels. Per-page numeric multiset differences matched only those amounts. Each split retained its qualifier and price. No distinct figure disappeared. We checked all **1,070 printed strip entries** against the expected column and row using PyMuPDF word centers. The closest horizontal gap between neighboring entries on the same row was 4.61 PDF points across 878 adjacent pairs. The drawings use editable shapes, so chart-workbook checks alone cannot catch this issue.

## Test 2 · Let the planner choose again

Start with two empty, separate pixel caches. The historical cache identifier omits renderer code. Rerun candidate generation for all 104 range requests, keep the other 112 archived candidate sets fixed, and rerun the same whole-deck chooser. The control reproduced all 202 prior selections. No other page changed. The counts include the same repeated drafts. The geometry results here come from the planner, without substituting the PDF checks from Test 1.

| Endpoint | Previous renderer | Column and label fixes |
|---|---:|---:|
| Delivered range requests | 96/104 | 98/104 |
| Range fallbacks | 24 | 10 |
| Range charts selected | 75 | 78 |
| Range tables selected | 21 | 20 |
| Range requests with a collision | 12 | 0 |
| All requested pages drawn | 202/216 | 204/216 |
| Decks with all pages | 20/24 | 20/24 |
| Complete decks without a recorded collision or overflow | 14/24 | 20/24 |

Three missing Bumble pages returned. A Golden Entertainment page disappeared on the letter canvas. Removing a repeated price shortened one label, changing the difference in panel heights from 13.9% to 17% and crossing the planner's 15% cutoff. Moving the single offer to its matching metrics header kept the facts but the tested layouts missed the type or whitespace limits. We rejected those variants. Counting net recoveries alone hides this regression. The two empty-cache arms both omitted a comparison basis when converting a reference group to a side table. Treat all these pages as research output.

## Follow-up · Where the comparison went missing

The split layout used a different row builder. It copied the high, low and label into the smaller table, dropping the assumptions. In the affected Morgan Stanley case the reader lost the price bases, discount convention and note references beside the ranges. Appending a note with all five numbers would still leave the associations ambiguous. The revised conversion uses the same row logic as the full range table, with a separate basis column when present. It carries the group name, row identifier, alternative bounds, comments and labelled points. If the fuller table fails to fit, the planner has to try another arrangement.

On the 17 saved inputs with supporting ranges, every one of the 45 reference rows had a basis. Five had alternative ranges, six held markers, three had badge identifiers and two contained comments. An enumeration of the default side and lower arrangements yielded 116 proposals with 296 row appearances. Reading the structured alternatives back recovered the original basis and endpoints for all 296. This is a content check on layout specifications. It cannot establish that a viewer can read a small number.

A third run with a fresh cache reselected 99 of 104 range pages. Relative to the previous arm, five selected slide specifications changed, including a previously missing Goldman Sachs case. With the other inputs fixed the count was 205 of 216 pages, 35 fallbacks and the same 20 complete decks without recorded collisions or overflow. The affected Morgan Stanley reference table retained all five basis cells and passed both the XML and PDF checks. Its generated headline, residual source conflict and spread-out price strip still matter. No automatic acceptance. Selection digest prefix `13a5245b7647`.

## Check the source scope

Page positions count physical images from the beginning of the exhibit. The historical drafts came from evidence supplied to earlier tasks. This deterministic replay has access to the mapped references. Keep its results separate from any blind generation study.

- Bumble, [12 October book](https://www.sec.gov/Archives/edgar/data/1830043/000119312526495326/d123773dex99cxviii.htm), Morgan Stanley image 4 and Goldman Sachs image 5. The [printed Morgan Stanley exhibit](https://www.sec.gov/Archives/edgar/data/1830043/000119312526495326/g123773g33q33.jpg) distinguishes the October 9 current close of $2.54 and the June 24 pre-leak close of $2.72. At $6.05 the rounded premiums are 138% and 122%. The [committee proxy](https://www.sec.gov/Archives/edgar/data/1830043/000119312526502443/d138441ddefm14c.htm) also uses an unaffected description for the October basis. Preserve the speaker, date and comparison jointly. Five Morgan Stanley drafts already use the October price as unaffected. A geometry repair cannot resolve the source conflict.
- Surgery Partners, [Centerview image 6](https://www.sec.gov/Archives/edgar/data/1638833/000110465926134396/tm2630555d2_ex16-cxxvi.htm) and [Moelis image 7](https://www.sec.gov/Archives/edgar/data/1638833/000110465926134396/tm2630555d2_ex16-cxxv.htm). The Moelis book is image-only. Its target transcription was checked against the image. No full-book text claim.
- Golden Entertainment, [Macquarie image 6](https://www.sec.gov/Archives/edgar/data/1071255/000119312525310152/d63318dex99c5.htm). The implied $30 consideration includes a share component. A repeated figure can be removed only if its date and other terms remain available.

The [reference check](../../scripts/reference_book.py) returned identical lists of currency, percentage and multiple discrepancies before and after on all 96 pages. The unchanged differences include missing text-layer content, alternate number formats and scope differences. A date, speaker or bidder switch may change no numeric token. Twenty of the 96 headings contained the earlier mask's generic adviser wording. The unmasked draft names the original adviser. Exclude those substitutions when attributing writing errors to the generating model.

## Time spent fitting text

The search for an arrangement of one three-panel precedent page tried 999 arrangements before deduplication. A nine-second sample spent 6.5 seconds in repeated text-width estimates. The renderer now reuses the sum of font advances for a given string and face during a single render. Size, bold adjustments and scale are still applied at each measurement. The temporary dictionary holds at most 8,192 short strings, stays local to the rendering context and is released on success or error.

In a separate timing check we rendered 159 fixed candidates with the optimization disabled, enabled, enabled and disabled, repeating this order three times. The set included 80 layouts of the same [Evercore transaction page](https://www.sec.gov/Archives/edgar/data/1944057/000114036125040576/ny20057455x1_exc8.htm) at two sizes, 39 Citi, 14 Morgan Stanley and 26 J.P. Morgan layouts. Every repeat returned the same 108 slide XML hashes and 51 fit failures with identical messages and options. Total measured process CPU fell from 13.78 to 7.17 seconds across six repetitions per arm. This measures the geometry step on this machine. It excludes conversion, model time and most search overhead. Local timing record `467efe1896d2`.

## Reproduction

Retained locally under `corpus/research/price-strip/`. The plan digest begins `b6f381cfb4e5`, saved candidates `a5969d940aaa`, fixed replay script `08e3796eed92`, 96-row result `b191d71a9b34`, independent readback script `2dba79cae023`, reference check `e2dc4fd080c0`. An additional rendering after tightening currency and precision guards reproduced the same slide XML on all 96. The full selection script `40de6ca74355` used the same request digest `5dc0fc955b36` for both arms, saved plans `fa9333fe5f8e` and `b8a445415a23`. The control used the pre-change renderer from `4f00539` with identical synthesis scripts. Keep the original exhibits, prompts, slides and extracted text local.
