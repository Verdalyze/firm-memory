# Which proposal does the line identify?

Exploratory challenge, 22 December 2026. The [previous five books](head-replication.md) all put the offer at the highest labelled price. Two new pages break that shortcut when the reader asks about a specific bidder or security. **Both Bumble proposals intersect six ranges, but the methods differ.** FONAR's two offer prices fall on opposite sides of the displayed historical range. Checking only the number of intersections misses both errors.

## Source check

One OpenAI reviewer identified roles and visual cues. Another scored selections against the source. I verified the seven originals and calculated inclusive membership from printed endpoints. These are purposeful examples chosen after inspecting candidate descriptions. The reviewers knew the task and had seen some pages during screening. Label reading is manual, with no estimate of automatic extraction accuracy.

Read vertical guides left to right and horizontal guides top to bottom. Exclude axis ticks, isolated diamonds and bar endpoints from the guide candidates. For each question compare the first guide, the largest labelled price and the guide whose full caption identifies the requested role. The table uses filing image numbers and dollars per share.

| Source and image | Guides in visual order | Requested price | Ranges containing it | Changed membership using first / highest |
|---|---|---|---|---|
| [Bumble 9](https://www.sec.gov/Archives/edgar/data/1830043/000119312526495326/d123773dex99cxvi.htm) | 2.55 current, 2.72 unaffected, 5.15 redacted bidder, 6.05 Ithaca | Redacted bidder 5.15 | 6/17 | 10 / 2 |
| Same | Same | Ithaca 6.05 | 6/17 | 10 / 0 |
| [FONAR 6](https://www.sec.gov/Archives/edgar/data/355019/000119312526073346/d60092dex99civ.htm) | 10.50 preferred A, 14.75 average, 15.60 pre-announcement, 19 common/B/C | Preferred A 10.50 | 0/1 | 0 / 0 |
| Same | Same | Common/B/C 19 | 0/1 | 0 / 0 |
| [5&2 Studios 7](https://www.sec.gov/Archives/edgar/data/1733443/000110465925125664/tm2534188d1_ex99-ciii.htm) | 2.72 original, 2.81 revised | Revised 2.81 | 2/2 | 0 / 0 |
| [Guess 18](https://www.sec.gov/Archives/edgar/data/912463/000119312525230454/d10665dex99c1.htm) | 9.70 unaffected, 13.47 close, 16.75 offer | Offer 16.75 | 4/5 | 2 / 0 |
| [CoolCo 30](https://www.sec.gov/Archives/edgar/data/1944057/000114036125040576/ny20057455x1_exc4.htm) | 8.35 proposed, 7.63 current | Proposed 8.35 | 7/9 | 0 / 0 |
| [Accelerant 7](https://www.sec.gov/Archives/edgar/data/1997350/000110465926120740/tm2628180d1_ex99-ciii.htm) | 12.04 current, 20.25 merger | Merger 20.25 | 3/6 | 3 / 0 |
| [Penske 11](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc9.htm) | 195.19 unaffected, 196.16 current, 212 proposal | Proposal 212 | 3/8 | 4 / 0 |

First matched 2/9 questions, highest 7/9 and full captions 9/9. Requiring every question on a page to be correct gives 1/7, 5/7 and 7/7 respectively. We found no case among the five single-target tasks where the highest price failed. Two questions on one page share evidence. None of these rates estimates a population frequency.

## What changed

- **Bumble.** Substituting Ithaca for the redacted bidder loses risk-adjusted precedents and gains management DCF. Neither change is in the grey reference section. A reviewer initially counted five hits each. Checking each row against the image confirmed six each, including management precedents for both. Using the current price changes eight main rows for each proposal across public comparables, discounted equity, DCF and precedents. It also picks up two reference rows, discounted broker targets and street-based discounted equity.
- **FONAR and 5&2.** Preferred A falls below $15.20–$16.30 and common/B/C above it. This checks geometry only. The historical series cannot establish a like-for-like value for different securities. Both 5&2 proposals fall inside DCF and the reference-only comparable companies range. Its transaction diamond is a point.
- **Guess, Accelerant and Penske.** The first line loses Guess DCF and Wall Street targets. A divider alone does not establish reference-only status. Accelerant loses both comparable EBITDA periods and the sum of the parts. Penske gains 2026 P/E, both segment-based EBITDA periods and the explicitly reference-only 52-week range. The 2026 segment high of $211.86 falls just below $212. CoolCo's horizontal offer guide comes first, so no interval changes there.

## Implications for reconstruction

Keep the caption, price, bidder or security class, proposal version and guide together. Bumble uses the same bold gold-bordered treatment on all four guides. FONAR uses red dashed lines for both offers and both historical prices. Their text carries the distinction. Preserve the redaction. At 5&2 the orange and burgundy captions sit below the bars. Guess staggers boxes above them. CoolCo uses italic captions over horizontal guides and splits primary and reference columns with blue and grey headers. Accelerant uses colour-matched dashed boxes and Penske uses offset italic labels for closely spaced lines. Check the exported line against its actual bar endpoints and keep each source's heading case, including Guess's capitals.

## Screen and replay

The local archive manifest contained 385 exhibits. Exclude 60 tied to the previous five issuer identifiers. Of the rest, 138 lacked a matching page JSON and 133 had no title, slide type or chart tag matching the valuation and floating-bar query. That left 107 candidate images in 54 books. We selected seven books across seven issuers for contrasting proposals, share classes, revisions and ordinary guides. The other 47 were outside the purposeful sample. No claim that they lack counterexamples. No selected image hash occurs in the original 48-page study, although some issuers recur.

In ignored `corpus/research/head-replication/`, `screen-log.csv` lists every book and disposition. `find.py` records the exact metadata filter and archived candidates. From repository root run `python corpus/research/head-replication/score.py` against the saved candidates to verify image hashes and reproduce the row sets in cents. `transfer.py` produces review copies with Pillow. The next useful case is a single unambiguous offer below a market guide for the same security and date basis. No production rule changed.
