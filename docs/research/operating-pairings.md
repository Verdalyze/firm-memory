# When should two analyses share a page?

Exploratory review of nine selected public deal books, 22 December 2026. The [packing probe](packing-probe.md) left open which analysis should fill any recovered room. **Name the lookup the second panel saves.** A reader can trace borrowing into closing leverage on one page. A reader checking each condition in a merger agreement may need the whole page for those terms.

## What the originals combine

I inspected 84 images and excluded three heavily redacted outreach exhibits and two valuation analyses. One analyst judgment per page, classified by the principal relationship. Multiple independent views count once even in a six-chart display. A single table with grouped rows, embedded graphics or repeated periods remains one lookup. I counted a separately headed narrative or substantial data strip as support when it explains one exhibit. Small insets, labels, notes and inline ratios stay with their parent.

| Question | Different metrics | Same measure or task across groups | Linked steps or evidence | Numeric strip | Commentary | Single | Substantive pairs | Mean share across issuers |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Business and industry | 4 | 3 | 3 | 0 | 3 | 8 | 10/21 | 50.0% |
| Terms and process | 0 | 1 | 2 | 0 | 0 | 12 | 3/15 | 28.3% |
| Operating results and plans | 14 | 2 | 2 | 7 | 5 | 13 | 18/43 | 60.2% |
| All | 18 | 6 | 7 | 7 | 8 | 33 | 31/79 | 47.3% |

The first three columns define a substantive pair. Including strips raises the count to 38/79. Six strips come from one Goldman book. The issuer mean gives equal weight to each deal with an eligible page in that row, including single-page samples. Penske and 5&2 account for 43 of 79 pages. These rates describe selected examples only.

## A drafting rule to test

1. **Compare like units.** Repeat one frame across entities when the reader needs to compare the same quantity. Penske 4–5 aligns US and UK volumes on one page and mix on the next. Pages 11 and 13 each fit six dealer histories, keeping new and used vehicles separate. Confirm definitions and label any scale change.
2. **Explain one outcome with complementary measures.** IHS 3 connects exposure to a customer with exposure to a market and shareholder concentration. Revenue shares and ownership have different denominators. Preserve each basis. Bumble 6 combines revenue and earnings over annual periods. The identical heading on 10 adds gross profit and cash flow in the appendix. Quarterly users and revenue per user each occupy a whole page on 11–12. The number of periods and the reader's task matter even within a template.
3. **Follow a specific link.** Clearwater 10 places a bridge from reported to organic growth below the trend. Utz 5 carries loans from sources into capitalization. In millions, 1,100 + 165 + 1 − 20 gives 1,246 of net debt. The equity note separately reconciles 1,265 + 43 to 1,308. Displayed sources sum to 3,008 against 3,007 printed, possibly rounding. Keep that discrepancy visible pending reconciliation. Utz 4 gives the terms their own page.
4. **Use a smaller companion when it has one job.** For levels plus growth, align the supporting rows to the years and verify the base period. For a bridge, key each explanation to its step as on 5&2 pages 13 and 15. Do not propagate an ambiguous label. On 29 the EBITDA page's growth strip says “Total Revenue”. Check the underlying series before naming it.
5. **Preserve the whole lookup.** Priority 10 compares products, concentration and economics in one segment matrix. Page 26 keeps a detailed schedule intact while 27 compares shares across periods, including two distinct 2025 bases. Bumble 5 keeps ownership, status and actions on one row per workstream. Its short next steps on 7 stand alone. If a proposed combination loses exceptions, splits a row key from its values or silently shifts a year, keep separate pages.

## Source map

One-based image order, including covers. Counts exclude the specified images. The [manual ledger](../../scripts/operating_pairings.py) identifies the role of every image.

| Deal, adviser and book date | Images inspected | Pairs / eligible |
|---|---|---:|
| [5&2, Goldman Sachs, 25 Mar 2025](https://www.sec.gov/Archives/edgar/data/1733443/000110465925125664/tm2534188d1_ex99-cii.htm) | 4–9, 11–16, 20–26, 28–32. Exclude 9 | 3/23 |
| [Accelerant, Morgan Stanley, 27 Jul 2026](https://www.sec.gov/Archives/edgar/data/1997350/000110465926120740/tm2628180d1_ex99-cv.htm) | 4–9. Exclude 8 | 1/5 |
| [Bumble, Goldman Sachs and Morgan Stanley, 5 Jun 2026](https://www.sec.gov/Archives/edgar/data/1830043/000119312526495326/d123773dex99cix.htm) | 3–7, 9–12. Exclude 3 | 2/8 |
| [Clearwater, PJT, 20 Dec 2025](https://www.sec.gov/Archives/edgar/data/1866368/000119312526067535/d95008dex99cii.htm) | 2–3, 10–12, 15–16 | 3/7 |
| [Cool, Evercore, 28 Sep 2025](https://www.sec.gov/Archives/edgar/data/1944057/000114036125040576/ny20057455x1_exc8.htm) | 5–6, 8–11. Exclude 6 | 3/5 |
| [IHS, J.P. Morgan, 16 Feb 2026](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3.htm) | 2–4. Exclude 2 | 2/2 |
| [Penske, Moelis, 18 Aug 2026](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc4.htm) | 4–14, 16–17, 19, 21–24, 26–27 | 13/20 |
| [Priority, Barclays, Jan 2026](https://www.sec.gov/Archives/edgar/data/1653558/000121390026114469/ea030984401ex99-c2.htm) | 10–13, 26–27 | 2/6 |
| [Utz, Citi, 19 Jul 2026](https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxxv.htm) | 4–5, 10 | 2/3 |

## Scope and replay

Selected runs from local archive headings for coverage of different tasks. Four additional candidate books failed complete extraction during screening, including a second Cool book, Bowhead, Mister Car Wash and Surgery Partners. No failed extractions in the nine selected books. Transaction terms and proposal histories can include price and multiple rows. Standalone price analyses are out of scope.

Run `python3 scripts/operating_pairings.py` from the root with the local EDGAR archive. Python 3.15.2 reproduced identical counts and SHA-256 of concatenated sorted-key reference packets on replay, `8efd4ad249d8b054c84f3d8b8709fd39a96ac75d30d804e8a582379b508b94f7`. Packets covering all 247 images stay under ignored corpus/research/operating-pairings. The script tallies annotations and checks the mapped sources. It cannot independently judge the roles. No new model service, rendering or votes.

Public literature search, 22 December 2026, for “Gleicher visual comparison juxtaposition explicit encoding” and “Javed graphical perception multiple time series small multiples”. Used [Gleicher et al.](https://journals.sagepub.com/doi/abs/10.1177/1473871611416549) to distinguish separate views from overlaid series and [Javed et al.](https://www.umiacs.umd.edu/~elm/projects/multilinevis/multilinevis.pdf) for varying display size and comparison task. Excluded interactive systems and secondary summaries. Neither paper establishes page counts for bank books.

The rule was derived after inspection. Template reuse and available space could also explain the patterns. No production change. Test on new transaction families with the same facts and notes rendered together and apart. Time specific lookups and check wrong-year, wrong-basis and missed-condition errors before asking bankers which page to keep.
