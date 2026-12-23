# What a recurring heading tells us about the next issue

23 December 2026 · Exploratory public-source audit

**All four adjacent-quarter pages retained their headline design. Swapping in the wrong analytical page from the same earlier report also matched four out of four.** The distinction matters for Firm Memory. The publisher's typography can be reusable while the exhibit structure, comparison period and historical figures still need independent checks.

## Questions and evidence

I chose two questions from each earlier report before measuring the later layouts. Each required all listed elements on one page. Page numbers below count the PDF cover as page 1. They were recorded after matching by content. An incomplete candidate contributes no positive match. This was manual inspection with native PDF measurements, without a retrieval model, user preference test or new benchmark labels.

| Source pair | Required relationship | Physical pages | Charts, earlier → later | Approximate chart share of page |
|---|---|---|---|---|
| Lincoln International, Food & Beverage [Q2](https://www.lincolninternational.com/wp-content/uploads/Q2_2026-Food-and-Beverage-Quarterly-Review.pdf) to [Q3](https://www.lincolninternational.com/wp-content/uploads/Q3_2026-Food-and-Beverage-Quarterly-Review.pdf) 2026 | Sector price movements with current valuation and leverage | 6 → 6 | 0 → 0 | 0% → 0%, both dense tables |
| Same Lincoln pair | Median transaction multiples, announced transactions and private equity investments and exits | 9 → 9 | 3 → 3 | 56% → 56% |
| Stifel, Restaurant [September](https://www.stifel.com/Newsletters/InvestmentBanking/BAL/Marketing/Consumer/Restaurant/Newsletter/2026/Restaurant_Quarterly_Q22026.pdf) to [November](https://www.stifel.com/Newsletters/InvestmentBanking/BAL/Marketing/Consumer/Restaurant/Newsletter/2026/Restaurant_Quarterly_Q32026.pdf) 2026 | Restaurant margin histories across operating categories | 6 → 6 | 4 → 4 | 38% → 36% |
| Same Stifel pair | Trailing-year share performance against the S&P 500 with calendar-year returns | 9 → 9 | 1 → 2 | 21% → 52% |

For each main title I inspected the rendered page and extracted the first headline span, excluding folios, logos and smaller captions. Lincoln used Garamond-Bold at 27.96 PDF points in `#003B4C`, with the left origin at 1.88% of width and baseline at 10.87% of height. Stifel used MetaOffc-Bold at 21.96 points in `#003057`, at 4.12% and 6.41%. The four comparisons matched family, weight, size, RGB and both coordinates at reported precision. The within-publication swap used earlier p6 for later p9 and vice versa. Its identical match rate reflects shared styling. The measure excludes headline wording. Each correct pairing retained its wording as well, so changed headline text remains untested in comparable pages.

I counted each independent plot once, including combination charts, and outlined its visible body and axes on 510-pixel-wide renders. I excluded separate legends, titles, tables and commentary. Area estimates sum those rectangles divided by page area. Differences under five percentage points are imprecise. Chart count matched in three of four actual comparisons versus zero of four swaps. With only two publications and deliberately contrasting exhibits, that does not establish a general ranking rule.

The largest change illustrates the limitation. Stifel p9 kept the upper comparison, reordered endpoint labels and replaced a lower IPO profile with a three-year performance chart. The earlier margin page was closer in total chart area to the November performance page than the earlier performance page was. Even the published graphic needs review. In November the lower chart runs from November 2023 to November 2026 but its endpoint caption says “LTM Performance”. The upper chart and inset also use different dining category names. Preserve the visible time axis and flag those conflicts before quoting a return.

## Historical revisions found after inspection

The two Stifel p6 pages (printed 5) share a title, a two-by-two grid, category colors, average callouts, the calendar-quarter basis and a note about equal weights excluding unavailable observations. I extracted percentage labels by position, verified them on both renders and aligned the four shared quarters by date. **Four of 16 displayed observations differ**, across three categories. Values are later minus earlier in basis points.

| Category | Q3 2025 | Q4 2025 | Q1 2026 | Q2 2026 |
|---|---:|---:|---:|---:|
| Fast casual | −70 | 0 | 0 | −50 |
| Quick service | 0 | 0 | 0 | 0 |
| Casual dining | 0 | 0 | 0 | +20 |
| Affordable upscale | +40 | 0 | 0 | 0 |

I compared the restaurant margin definitions on physical p14 (printed 13) of both reports separately from stock and same-store sales indices. Fast casual and affordable upscale descriptions were unchanged. Both quick-service definitions exclude Starbucks, with differences in how the QSR brands are named. The later casual dining definition qualifies GENK by the timing of unit divestitures. Neither the notes nor the charts establish which firms supplied usable data each quarter or why a particular value changed. Stifel cites public filings for the margin charts. I did not reconstruct those underlying peer calculations.

The November fast casual trailing average is shown as 20.2%. The latest four displayed bars, 19.2%, 20.4%, 20.7% and 19.5%, average 19.95%. Rounding both bars and callout to tenths can account for at most 0.10 percentage point under a simple average of the four quarterly values. The 0.25-point gap exceeds that bound. The other seven callouts across both issues are within the bound. Different valid observations or aggregation could explain the gap. Keep the published number and the check distinct. Both issues display 20.2% despite the changed inputs.

## Longer interval and attribution

[Stifel Biopharma, February 9](https://www.stifel.com/newsletters/investmentbanking/bal/marketing/healthcare/biopharma_timopler/2026/BiopharmaMarketUpdate_020926.pdf) and [November 30, 2026](https://www.stifel.com/newsletters/investmentbanking/bal/marketing/healthcare/biopharma_timopler/2026/BiopharmaMarketUpdate_113026.pdf) produced **two incomplete comparisons**, outside the four above. This is a longer interval with intervening publications possible.

- February p15 compares the week's XBI move with Stifel's global biotech tracker. November p15 again covers XBI, but the main plot spans a year. Pages 5 and 58 use other comparisons. Neither the same ticker nor the same page number recovers the required relationship.
- February p34 compares first-day and since-offer IPO returns. November pp23 and 63 discuss issuance volume. No complete counterpart was found.

I reviewed the November report in thumbnails and enlarged selected graphics because native text search missed image content. Smaller details could still have escaped review. November pp58 and 63 present work credited to Bruce Booth's Atlas Venture review inside the Stifel publication. Their white-on-black headings do not establish a Stifel template change. The report publisher and the cited exhibit author need separate records.

## Limits and next test

The local method note preceded target layout measurement. The quarter reconciliation followed the observed discrepancy. The sample deliberately reused two accessible, recurrent adviser series and added one fresh series from an already represented publisher. All complete pairs happen to retain page numbers. A short-gap FinTech predecessor was unavailable at the tested URL. Other dated biotech files were special topics or raster-heavy. No inference about prevalence, template-change dates or design quality follows from these selections.

Next, test issues where the same economic question moves to another page. Hold typography and layout constant while changing only the window, constituent rule or revision date. Measure whether a reader identifies the correct basis and flags historical changes before reusing values. Include unchanged quick-service observations as a control against flagging everything.
