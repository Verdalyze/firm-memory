# Finding the right original from the slide body

The practical question is whether the reconstructed exhibit has recognizable visual structure once the title and footer are mostly cropped out. The comparison uses the 15-page open-reference review in its original order. The reference pool includes every page from its 13 packets, including covers, for a total of 258 pages. Every page image is checked against the packet digest. Personalis has no whole-HTML digest. This is a diagnostic on selected pages with access to the original. Some pages reuse artwork or chart images. There is no blind generation score here.

Run `python -m scripts.studio_recovery` after building the finished review. Queries use the inner 90% of the page width and middle 70% of its height. The numeric comparison uses the full width of that vertical band against the complete filing transcription. Ink and directional edges use the existing 16 by 12 grid and cosine similarity. Layout averages those two. Profile compares row and column gradient projections. Visual adds the color histogram as a third equal vote. Digits uses Jaccard similarity on distinct unsigned numbers including percentages. Joint averages digits and layout. Ties count against the method.

| Signal | First in own packet | First in all 258 | Top five in all 258 |
| --- | ---: | ---: | ---: |
| Ink | 10 | 8 | 9 |
| Edges | 10 | 9 | 10 |
| Gradient profile | 8 | 8 | 8 |
| Layout | 10 | 10 | 10 |
| Color | 10 | 9 | 9 |
| Visual | 11 | 10 | 10 |
| Digits | 14 | 14 | 14 |
| Joint | 15 | 15 | 15 |

The fleet filing transcription misses most financial metrics. Its digits rank was 182. Layout still identified the right image. Conversely the numeric match concealed five weak layout matches. Even the wrong sign or a swapped label can preserve all the digits. Keep evidence retrieval, numerical verification and visual judgment separate. A nearest page always exists when the correct page is absent. Do not automatically approve a candidate.

## Revising two misses

The slide dimensions, placement of the evidence and bank-specific colors changed together in this open-reference intervention. The ink and edge measurement is grayscale. Both new pages moved to first in the full pool on layout alone, bringing the total to 12/15. This is a targeted repair with confounded changes. It does not show that a particular font or a palette caused a gain.

- Penske moved from 113 to 1. The prior version put the margin chart beside a paragraph. Restoring the full-width chart left space in the second chart heading for the difference to the median of five dealers. The editable graphic uses two embedded workbooks. Annual growth and the premium text are separate and must be refreshed when editing data.
- Forian moved from 151 to 1. Restored the source page proportions, column sequence, gray stage funnel and blue heading. Put the lighter target comparison under the table. The reported total drives coverage. The scenario uses gross revenue from the last two stages and the first two weighted rows, avoiding any forced allocation of the $0.1m rounding residual. Required early revenue is $8.5m less $4.9m, or $3.6m. The baseline is $0.4m plus $1.4m. No new opportunities or changes in timing are assumed.
- Three misses remain. IHS adds an overlap analysis, Golden Entertainment moves property images and Surgery Partners rearranges the diligence matrix. Review those tradeoffs manually. The user's preferred builds remain available.

Rebuild the local variants with `python -m scripts.studio_penske` and `python -m scripts.studio_forian`. Export Scenario.pptx with LibreOffice. Pass the two alternate PDFs to the study using the (name, image number) keys for Penske Automotive 10 and Forian 9. Keep experimental outputs separate from the frozen comparison.
