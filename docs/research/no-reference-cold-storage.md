# An acquisition review from assumptions alone

Exploratory no-reference track, 22 December 2026. The owner requested ten pages with no deck inspiration. The author chose a fictional cold-storage business, wrote the operating assumptions and composed a standalone PDF, including an illustrative generated cover. No reference deck, example lookup or source slide entered this run. The author had prior experience with the broader research program. This is a manually directed output, without an end-to-end product benchmark or a human preference score.

## What the review caught

- Capacity. Across four sites, 24,000 positions were empty and 18,000 unbilled. The first draft implied that all 18,000 could immediately earn fees. Only the two sites already above their contractual minimums can immediately bill for each additional occupied position. They have 11,000 vacancies. The other two each need 3,000 more positions filled first.
- Scope. A five-year sensitivity had 30 correct cells but a misleading headline. The $16.3m spread applies at 9× exit EBITDA. At 12× it is $19.5m. We attached the multiple to the headline.
- Timing. Separating the value of five years of contractual minimums from renewal at sale produced an intermediate case. At a 12% unlevered pre-tax discount rate the three ceilings were $97.39m, $104.14m and $113.70m. Renewal after sale accounts for $9.56m of the $16.31m difference.
- Legibility. Reviewers flagged nearby ticks and values. We moved the first curve label away from the axis and separated a range label from the scenario name. Every page was rendered and inspected. The final PDF had ten pages and no out-of-page words or word intersections exceeding 18% of the smaller word box. Geometry cannot validate meaning.

## Independent checks

The research coordinator split review between two agents. They used the synthetic assumptions and reviewed rendered pages. The price calculation uses EBITDA less $3m annual maintenance, year-end cash flows, a sale after the fifth year and no change in working capital. To reproduce the three valuations, discount five annual payments of $9.421m, $11.293m and $11.293m respectively. Add 9 times terminal EBITDA of $12.421m, $12.421m and $14.293m respectively discounted five years. No fees, debt or taxes. Operating assumptions are illustrative and the discount rate and exit multiple are not market estimates.

Next test the reviewer with internally correct grids paired with headlines that omit a condition, plus unchanged controls. Separately test whether readers can recover the billing threshold and exit renewal assumptions without access to the source model. Do not pool these results with deal reconstruction studies.

## Compactness revision

The owner found the first draft too sparse. We held the ten-page limit, canvas and cover fixed. Across the nine content pages, the unweighted mean fraction of occupied grid cells rose from 48.0% to 60.2%. To repeat the diagnostic, render each page at 960 × 540 pixels with PyMuPDF in grayscale. Crop the body to (42,72)–(918,487). Set pixels below 215 to 255 and other pixels to 0. Resize to 36 × 18 with Pillow BOX and count cell values above 4. This detects marks including lines, so it cannot score design quality. The combined changes to type size, spacing and analysis prevent isolating a causal effect.

Page 6 rose from 38% to 51% after adding a site comparison. Page 9 rose from 39% to 58% after adding a second occupancy path and a site allocation schedule. Filling Quay first contributes $348 per new position for 4,000 positions. Orchard contributes $324 per new position thereafter. Closing the $3.593m annual earnings gap takes roughly 10,793 positions compared with 15,459 under proportional filling. This assumes transferable demand, immediate occupancy, unchanged fees, 12 moves per new position and no added fixed costs. It does not establish that the demand exists.

While checking the revision we found a loop variable overwrote the valuation factor on pages 5 and 8. Corrected both and checked that the two site contributions of $8.468m and $7.840m reconcile to $16.308m. Before treating higher coverage as desirable, test the original and revised pages for time to locate the price threshold, case and units. No preference data for the revision yet.

## Visual choice after the compactness revision

The owner flagged excessive table use. All nine content pages contained tables in the compact revision. The next pass kept two tables, the operating statement and the contract sensitivity matrix. Site-level minimum ticks now show where billing exceeds usage, the allocation comparison shows the warehouse mix and the bid curves mark each intersection with the return hurdle. Some exact intermediate figures are no longer displayed. The output still relies heavily on horizontal bars.

This is an authored revision. No generator defaults changed. For the next test, ask readers for both the crossover price and an exact intermediate value. Compare accuracy and time on the same questions across versions. Count chart repetition as well as table repetition. Do not use a table quota or coverage score as a preference proxy.
