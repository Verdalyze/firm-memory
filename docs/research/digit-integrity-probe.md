# When equal number counts hide broken digits

**Use split thousands as a lead for image review. Keep OCR substitutions out of the transcription.** On a manually inspected subset, 13 of 34 proposed discrepancies were real. All 13 came from the same DoubleDown ownership page. Twenty false alerts came from OCR corruption and one paired two valid but unrelated amounts. This exploratory check reuses the [numeric coverage sample](numeric-coverage-transfer.md) on 22 December 2026. It supplies no independent estimate for a new issuer.

## Real pages

The earlier 80% count threshold leaves 130 of 146 public images without a warning. Each has at least eight distinct OCR numbers. On those 130 the new screen returned 76 candidate pairs on 27 pages across 12 issuers. The screen looks for one inserted space in a comma-grouped OCR amount, an opposite sign, a shifted or lost decimal point, or a single changed digit. It compares distinct tokens of three or more digits, keeps attached currency, percentage or multiple markers for substitutions, and rejects ambiguous pairings. It cannot identify a table cell by position.

I inspected all pairs on the first 11 flagged pages in sample order, the known intact peer series on 134, and the remaining page with a repeated alert in a second OCR pass, 108. This gives 13 pages from nine issuers. The question was whether the image supports the specific proposed correction to the filing text. Other omissions on those pages do not count as evidence for a proposed number change.

| Proposal | All alerts | Inspected | Supported | OCR error | Wrong pairing |
|---|---:|---:|---:|---:|---:|
| Join split digits | 13 | 13 | 13 | 0 | 0 |
| Move or restore decimal | 41 | 9 | 0 | 9 | 0 |
| Replace one digit | 22 | 12 | 0 | 11 | 1 |
| Reverse sign | 0 | 0 | — | — | — |

Precision on those pairs was 38.2%. Only 1/13 reviewed pages had any supported proposal. The other 42 pairs remain ungraded. Even the extreme bounds for the full 76 pairs span 13–55 supported corrections. The original count check generates no alerts by selection, so precision for that check here is undefined. No recall claim follows from reviewing flagged pages alone.

- **67, [DoubleDown image 8](https://www.sec.gov/Archives/edgar/data/1799567/000119312526455784/d469729dex99c2.htm).** The table prints contiguous share and ADS counts. The SEC layer splits both buyer-group numbers and many subsequent rows. Source and OCR counts are 46 and 44. The screen finds 13 distinct splits, missing the smaller management count split as “5 00” because it lacks a thousands comma.
- **1, 20, 61, 63, 76, 81, 82 and 86.** The one-digit disagreements concern a footnote ownership percentage, an IRF sensitivity, a premium endpoint crossed by a rule, a strike-price footnote, valuation labels, peer revenue, a VWAP premium and broker EBITDA. The images support the SEC amounts. Magnified inspection helped distinguish tiny figures and the rule crossing the last digit on 61.
- **16, 66, 76, 82 and 134.** OCR lost decimal points in a price-target table, price axis, return assumption, chart annotations and peer margins. On [134](https://www.sec.gov/Archives/edgar/data/703604/000119312526377697/d75849dex99cviii.htm) the two leading bars read 22.4% and 22.8%. OCR returned 224% and 228%.
- **108, [IHS image 10](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3.htm).** The $8.00 axis tick and $8.50 premium-table header are both visible. Replacing the latter with the former would introduce an error.

**Follow-up.** I required the same pair to appear in a second Tesseract pass on the original JPEG using page segmentation mode 6. Just two pairs survived. One was a true split on 67 and the other the false pairing on 108. This discarded 12/13 confirmed splits. Repeated recognition cannot establish which row or chart a number belongs to.

## Altered copies, scored separately

For each kind of mutation take at most one shared, uniquely spelled, marked amount per eligible page. Require a new token absent from both sets. Alter only the in-memory SEC text and leave the original OCR unchanged. Success requires the exact planted pair. The counts below are conditional on recognition in both sources and availability of a suitable token.

| Mutation | Eligible pages | Count warnings at 80% | Exact pair recovered |
|---|---:|---:|---:|
| Remove a negative sign or parentheses | 6 | 0 | 6 |
| Add negative parentheses | 103 | 0 | 94 |
| Increment the last digit modulo ten | 103 | 0 | 94 |

Nine misses per larger arm remain. The matcher can abstain on collisions and treats equivalent repeated amounts as one entry. Unchanged and reversed-order synthetic sequences both pass, illustrating the ordering blind spot. These trials reuse the same pages. They do not show precision for genuine sign errors. The next test should preserve position and measure split detection on fresh issuers before expanding review.

## Replay

Run `uv run --offline --no-project --with pillow python scripts/digit_integrity_probe.py` from the repository root. The script checks the earlier selection digest and uses its grayscale, 1440-pixel, PSM 11 OCR pass with confidence at least 65. Four single-threaded workers maximum. The second pass uses the same confidence floor only on proposed pages. Python 3.13.14, Pillow 13.0.0, Tesseract 5.5.2. The system Python lacked Pillow. The offline environment ran the initial failing control and all subsequent passes. Two final runs agreed on SHA-256 `d6341539695c37cd7309aca02391821ef584f7944634171cdc620168bc3b1017` for ordered page results, pairs, repeats and planted outcomes. No source text, OCR output or page images were written.
