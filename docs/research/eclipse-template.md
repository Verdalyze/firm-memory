# ECLIPSE | What stays fixed across the July 2026 book?

Exploratory source audit, 22 December 2026. I checked the exhibit and 32 JPEG hashes against the local layout-transfer-audit/8.json manifest for [William Blair’s July 15 special committee materials](https://www.sec.gov/Archives/edgar/data/703604/000119312526377697/d75849dex99cviii.htm). I measured the originals independently, without seeing the new slide. Page 14 is an additional observation outside the manifest’s original targets of 8 and 18. No generated output is scored here.

## What an agent can reuse

The frame repeats across all 22 content pages (2–3, 5–6, 8–9, 11–14, 16, 18–22, 24–26, 28, 30 and 32). The cover and nine dividers use other layouts. Coordinates below are inclusive, from the top left of the 820 × 461 originals. Ink means mean RGB below 160. Measurements describe raster bounds, with no assumption about font family or point size.

| Element | Repeatable observation | Transfer implication |
| --- | --- | --- |
| Left wedge | x 0–22, y 20–73 | Keep separate from title text |
| Navy title | First ink x 32–33, y 28–29 | Align the first line. Page 2 extends to y 65 |
| Confidentiality text | x 712–774, y 11–19 | Reserve the upper right independently of title length |
| Footer rule | All 820 pixels dark at y 423 on every content page | Extend through the margins |
| Right footer | x 650–784 or 786, y 435–451 | Reserve room for the page number |

I scanned for at least 750 dark pixels on one row at y 420–427, then inspected the matching pages in windows x 0–25 and 28–679 at y 15–74, x 697–788 at y 5–25 and x 647–788 at y 430–454. The rule identifies this page family by construction. The other anchors independently agree. A single book cannot establish which details persist across clients or redesigns.

## The forecast grid belongs to the exhibit

On p. 14 the title ink spans y 28–47. The first table ink starts at y 94, leaving 46 clear rows under the title within the table width. The bottom blue band ends around y 400, about 22 clear rows above the rule. The table occupies approximately 92% of page width.

- The six revenue amounts center at x 215, 303, 391, 479, 568 and 656. The growth rate centers at 743. The historical heading is green, estimates blue and growth black.
- Across 16 rows, annual numeric ink is 6–8 px tall. Most rows advance 17 px, with a 21 px step after revenue growth. Total labels start at x 34–35 and supporting labels at x 40. Percentage labels are italic. Source and note ink is 4–5 px high with 7 px line spacing.
- Five pale bands highlight revenue, adjusted EBITDA, EBIT, after-tax operating profit and unlevered free cash flow. They stop around x 699 before the growth column. EBITDA itself is bold on white. Rules at y 314 and 383 span x 32–699. A blanket rule for highlighting every bold row would misclassify EBITDA and shade the growth column.

On p. 25 transaction values align right, rows advance about 14 px, horizontal separators recur and a dashed box groups statistics. On p. 28 the assumptions and sensitivity sections have separate rules at y 97. The last dark body pixel is at y 283, leaving 139 rows before the footer rule within the measured body and lower margin. For this book, retrieve column alignment, emphasis and spacing by exhibit function. Retain the common header and footer anchors across functions.

## Why dark area alone misleads

I measured x 32–787 and y 80–416 on each page. The second measure divides each scanline into 12 strips of 63 pixels and counts strips with at least one dark pixel, out of 4,044. It tests how far marks spread without weighting every filled pixel equally.

| Page | Ink share | Occupied strips |
| --- | ---: | ---: |
| 13 | 10.90% | 749 |
| 14 | 4.17% | 1,158 |
| 19 | 23.47% | 1,842 |
| 25 | 6.71% | 1,159 |
| 28 | 5.22% | 765 |

Page 25 has 61% more dark area than p. 14 despite almost identical strip counts. That near tie is fragile. At thresholds 128 and 192 the counts for p. 14 versus p. 25 are 1,021 versus 937 and 1,256 versus 1,306. At 18 strips per row and threshold 160 they are 1,177 versus 1,373. Both measures count rules and fills. Neither measures analytical depth.

For a subsequent transfer test, hold out whole books, compare frame-only retrieval with frame plus exhibit-specific alignment, and independently check omitted rows, units, labels, footnotes and collisions. Keep the original measurements descriptive until that comparison is run.
