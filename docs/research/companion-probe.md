# Can a brief predict when exhibits share a page?

Exploratory replay, 22 December 2026. **Keep the choice with the analyst.** Across nine public books, neither the subject nor similar titles predicted pairing probabilities as well as a flat 50% guess. A narrower rule found after inspecting the misses did better on average. It failed on operating comparisons at Penske. A useful question for the brief is whether the reader needs to compare two series at a glance or follow a common row through an entire schedule.

## First pass

Used all 79 eligible pages from [the nine-book ledger and source map](operating-pairings.md). Three redacted pages and two valuation pages stayed excluded. The 31 positives combine distinct metrics, repeat the analysis across groups or link complementary evidence. Notes, numeric strips and one continuous schedule count as negatives. This predicts an observed editorial choice, with no evidence here about banker preference or the accuracy of a redesign.

Held out one entire issuer at a time. Each method scored every eligible page. The primary score is mean squared error of the estimated probability against 0 or 1, averaged within issuer then across the nine issuers. Lower is better. The secondary score calls a pair above 50% and resolves ties to single. The constant 50% prediction therefore also gives the accuracy of always choosing single.

| Estimate | Squared error | Accuracy |
|---|---:|---:|
| Constant 50% | 0.2500 | 52.7% |
| Pair rate at other issuers | 0.2678 | 32.2% |
| Same broad subject | 0.2662 | 52.2% |
| Similar title | 0.3174 | 56.5% |
| Equal average of subject and title | 0.2692 | 56.5% |

The rate gives equal weight to each contributing issuer. Its poor classification accuracy reflects the unstable threshold. Holding out a book with few pairs can push the remaining average above half and reverse the prediction for that entire book. Subject restricts the rate to business, deal process and terms, or operations.

Title retrieval adapts the [cross-deal visual probe](visual-transfer-probe.md). Compare sets of lowercase words after removing stopwords, project names and explicit form cues. Use Jaccard overlap, averaging tied best pages per issuer and taking up to five issuers with positive overlap plus any ties at fifth. Fall back to the other-issuer rate if unsupported. Eighteen titles had no match and 14 had only one contributing issuer. Accelerant 6 and Bumble 7 each retrieved the other and were both wrong. The first separates two buyer groups. The second lists four actions.

## Follow-up after seeing the errors

Clearwater 12 uses two panels for revenue and adjusted EBITDA. Image 16 carries the detailed comparison in one schedule. Split operations into two groups using the heading. Put a page in the new group if it mentions forecast, forecasts, financial, projections or budget and omits detail and detailed. Use the same issuer-balanced rate within the resulting groups. All nine books informed this choice. Only the rates were fitted outside each held-out book.

Nine of the 12 flagged pages were paired. Across **all 79 pages**, splitting the subject lowered error to **0.2313** with **63.7%** accuracy. Averaging that estimate with title retrieval gave 0.2456 and 64.1%. The table shows each issuer's squared errors.

| Held out | Pairs | Rate | Subject | Title | Subject + title | Split | Split + title |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5&2 | 3/23 | .2621 | .4217 | .3276 | .3347 | .2268 | .2284 |
| Accelerant | 1/5 | .2545 | .1700 | .2619 | .2056 | .1700 | .2056 |
| Bumble | 2/8 | .2506 | .1899 | .3055 | .2201 | .0896 | .1716 |
| Clearwater | 3/7 | .2474 | .2045 | .4269 | .2999 | .0822 | .2003 |
| Cool | 3/5 | .2603 | .2512 | .6000 | .3816 | .2512 | .3816 |
| IHS | 2/2 | .3512 | .3029 | .1756 | .2122 | .2403 | .1966 |
| Penske | 13/20 | .2671 | .2602 | .2575 | .2395 | .4818 | .3267 |
| Priority | 2/6 | .2470 | .3116 | .2329 | .2598 | .2979 | .2502 |
| Utz | 2/3 | .2696 | .2835 | .2685 | .2693 | .2417 | .2498 |

### Where it breaks

- **Penske.** The split assigned 3.3% to each of 11 operating exhibits outside the new group. Seven were paired, including margin and profit per vehicle on 10 and 12. It gave 90% to 23, a budget comparison with supporting commentary.
- **Priority.** The split gave 80% to 11, 12, 13 and 27. Pages 11 and 13 each need a single row structure across periods and measures despite summary language. Page 12 compares revenue and adjusted EBITDA separately. Check the intended row lookup before proposing two charts.
- **Wording and labels.** Ignoring the detail qualifier raised split error to .2618. Counting strips as pairs raised it to .2520. Both lost to the constant forecast.
- **Composition.** Excluding every book with an overlapping adviser from each training pool gave .2290 for the split. Only Bumble overlaps, with 5&2 and Accelerant. Keeping just the earliest occurrence per issuer of each masked title left 74 pages and gave .2316. That discards distinct pages including three paired Cool industry exhibits, making title retrieval look stronger at .2585.
- **Small sample.** Removing each issuer in turn and refitting the remaining eight folds put split error between .2127 and .2609. Removing either Bumble or Clearwater erased its advantage over .25. This range measures sensitivity to sample composition. Shared training books, prior inspection and a single visual coding limit inference.

## Replay and boundaries

Run `python3 scripts/operating_pairings.py` if the local reference packets need preparing, then `python3 scripts/companion_probe.py` with the archived EDGAR images and annotations. The [script](../../scripts/companion_probe.py) pins a combined digest of the packets, titles and labels, verifies image hashes and checks for distinct CIKs and duplicate images. Python 3.15.2 gave identical reports on replay. Reversing input order and flipping every outcome in the held-out book left all predictions unchanged.

Reviewed all 79 title areas against the archived title annotations. They sometimes include section headings or omit subtitles. No page body, number, layout description, chart count or outcome from the held-out book entered the estimates. The subject is the ledger's broad question assigned retrospectively from the originals, a proxy for an analyst-supplied brief. The headings also come from finished books. Repeated templates and common adviser conventions may remain. No new rendering, model calls or reviews. A prospective test needs fresh families and the task, comparison groups and intended lookups recorded before viewing the original.

Public method search on 22 December 2026 used “Roberts cross validation strategies hierarchical structure blocked validation Ecography 2017” and “Brier verification forecasts expressed in terms probability original 1950”. Used [Roberts et al.](https://uni-freiburg.de/enr-biometry/wp-content/uploads/sites/386/Roberts_et_al-2017-Ecography.pdf) for grouped assessment and the binary single-event convention of [Brier's probability score](https://journals.ametsoc.org/doi/10.1175/1520-0493%281950%29078%3C0001%3AVOFEIT%3E2.0.CO%3B2). Both are journal articles. Excluded tutorials and secondary summaries. The heading rule is a local hypothesis.
