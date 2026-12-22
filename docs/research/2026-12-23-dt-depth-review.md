# DT investigation A (exhibit depth): independent reviewer report

This report reviews `docs/research/2026-12-23-dt-depth.md` (commit d314900, branch `worktree-wf_16aca6da-56c-2`). That branch is not in this worktree, so this is a separate file and not an appended section. It applies the reviewer rule in section 5 of `docs/research/protocols/DT-sample.md` (commit 39af947).

**What was done, in order.**

1. Read the protocol and `firm-memory-dt/sample.json`; the sha256 matches the registration (`2e4d003d…dfe1d`).
2. Took the registered subsample, `random.Random("20261222|reviewer").sample(page_ids, 16)` (seed 20261222). Re-running the draw gives the same 16 pages as `reviewer_subsample` in `sample.json`; only the list order differs. It holds 6 VG, 5 NT and 5 OP pages.
3. Coded those 16 pages from the 2200 px PNGs under rule A. Codes are in `firm-memory-dt/depth-review-codes.json`, outside the repo.
4. Only then opened `depth-codes.json` and the write-up.

Areas were read by eye, as the investigator did, not measured in pixels. Qualifications count every footnote marker, so a marker that appears twice counts twice.

## Agreement

Pages: 16. Exhibits could be paired on 15 pages, giving 25 exhibit pairs. The 16th page, Centerview p5, was split differently (see disagreement 1).

| Measure | Level | Exact agreement | Within ±1 | Kappa | Protocol flag |
|---|---|---|---|---|---|
| Exhibits per page | page | 94% (15/16) | – | 0.90 | ok |
| Distinct questions per page | page | 75% (12/16) | – | 0.62 | ok (convention issue, see below) |
| Primary exhibit present | page | 94% | – | 0.82 | ok |
| **A1 counterexample** | page | **88% (14/16)** | – | **0.73** | ok |
| Exhibit type | exhibit | 100% (25/25) | – | 1.00 | ok |
| Comparisons | exhibit | **64%** | 80% | 0.53 | **unreliable (<70%)** |
| Series | exhibit | 84% | 96% | 0.80 | ok |
| Secondary lookups | exhibit | 84% | 96% | 0.79 | ok |
| Benchmarks | exhibit | 76% | 84% | 0.64 | ok, marginal |
| Qualifications | exhibit | 88% | 96% | 0.85 | ok |
| Area share | exhibit | 21/25 within 5 points; mean absolute difference 2.0 points (max 6.2) | | | – |

On the subsample, the A1 counterexample rate is the same for both coders: 6/16 (38%). The two coders disagree on two pages, but the disagreements run in opposite directions and cancel.

## Every disagreement, and who I think is right after a second look

Pages are identified by accession, exhibit and 1-based page number.

1. **Centerview, 0001104659-26-139701 EX-16.(C)(VIII), p5 (OP).**
   - Investigator: 1 text exhibit, which passes A1.
   - Reviewer: 4 rule-separated bidder panels (34/14/30/20%), which fails A1 under clauses (a) and (b).
   - Verdict: **the investigator is more defensible.** The rule's small-multiples clause ("same metric across different entities form one exhibit") fits a chronology told bidder by bidder. But the rule was written for charts, and this page flips A1 on a convention.
2. **Moelis, 0001104659-26-139701 EX-16.(C)(XXV), p13 (VG).**
   - Investigator: the stats table is 29% of the content area, so clause (c) fires and the page fails.
   - Reviewer: 23%, so the page passes.
   - Cause: whether the shared header bar belongs to the table. The investigator's own note calls it a boundary judgement.
   - Verdict: **reviewer, weakly.** The bar titles both the table and the chart, so it should not be counted in the table's box. This is another page where a convention decides A1.
3. **Comparisons, 9 of 25 exhibits.** Most of these disagreements come from one rule ambiguity, so this is a fault in the rule more than in either coder.
   - Premium and reference-price tables:
     - Citi 0001140361-25-003656 EX-99.(C)(10) p3: investigator 8, reviewer 4.
     - Qatalyst EX-99.(C)(9) p2: investigator 11, reviewer 3.
     - Morgan Stanley 0001193125-25-079623 EX-99.(C)(15) p31 inset table: investigator 4, reviewer 1.
   - Cause: the investigator counts one comparison per reference price; I counted one per comparison series. "One per comparison series against a reference" supports both readings.
   - Other gaps:
     - Lincoln 0001140361-25-002799 EX-99.(C)(6) p16 (2 vs 4), p19 (1 vs 2) and p23 (0 vs 1).
     - Centerview p10 graph (2 vs 3) and Moelis p13 graph (1 vs 2): whether "bars unsorted vs each other" counts.
     - Qatalyst p3 football field (1 vs 3).
   - Verdict: undecidable under the rule as written. The measure should be treated as unreliable.
4. **Series.**
   - Centerview p10, deals-as-columns table: investigator 14, reviewer 2. **The investigator follows the rule's letter** ("each numeric column"); I followed the rule's intent (one series per metric row).
   - Citi p4 graph (3 vs 2) and Morgan Stanley p31 two graphs (2 vs 1): whether an event-marker set or the VWAP lines count as a series. Either reading is defensible.
5. **Lookups.**
   - Lincoln p23: investigator 2, reviewer 4. I counted the abbreviation glosses in the footer as legends away from the data; I would keep my reading.
   - Centerview p10 graph (4 vs 3), Lincoln p19 (3 vs 2) and Citi p4 (5 vs 4): off by one, with no clear winner.
6. **Benchmarks.**
   - Lincoln p19, premium quartile table: investigator 3, reviewer 0. **The investigator is right:** the median rows encode reference values.
   - Lincoln p23: investigator 0, reviewer 2. **Reviewer:** two filled total rows.
   - Citi p3: investigator 2, reviewer 5. **Reviewer:** it has a boxed reference column, a "for reference" row and filled implied-value rows.
   - Citi p4: investigator 5, reviewer 8. Undecidable: are the price call-outs benchmarks?
   - Qatalyst p2 (2 vs 3) and Moelis p13 table (1 vs 0): off by one.
7. **Qualifications.**
   - Moelis p36: investigator 1, reviewer 0. **The investigator is right** if the subtitle's footnote is counted against the panel.
   - Morgan Stanley p7: investigator 1, reviewer 0. I see no marker.
   - Citi p4 graph: investigator 5, reviewer 3. I count three markers in the plot area.
8. **Questions per page.** The investigator coded 3, 2 and 2 questions on single-grid pages (Citi p3, Qatalyst p2 and Centerview p7); I coded 1 each. This is the investigator's declared deviation 3. It does not affect A1, which runs on exhibits, but it accounts for most of the gap between 2.09 exhibits and 2.23 questions per page.

**Process note.** `depth-codes.json` carries a `reviewer_subsample: true` flag on each of the 16 pages. So the primary coder knew which pages would be checked. Agreement on these 16 may therefore be somewhat better than on the other 48.

## Do the headline claims hold?

1. **A1 rejected (31/64 = 48%, CI 36–61%): holds.**
   - Both coders give 38% on the subsample, and A1 agreement is 88% (kappa 0.73).
   - Assume about 1 page in 8 is miscoded in the direction that removes a counterexample, and none in the other direction. That would bring 31 down to about 27/64 = 42%, still above the 35% line.
   - Two cautions:
     - (i) The ±3-point area check tests area noise only. It does not test boundary conventions: splitting a page into small multiples, and assigning a shared header bar. Those flipped both of the disagreeing pages.
     - (ii) The registered content area includes white space. So a short table on an emptier page fails clause (a) with no second question at all (Lincoln p23 at about 40%). The rejection is of A1 as registered. It is weaker evidence against "one primary message per page."
   - The by-stratum rates hold less firmly than the overall rate. OP's 69% rests mostly on how text panels are split, and that is the least reliable part of the split rule.
2. **2.09 exhibits and 2.23 questions per page: holds for exhibits** (94% agreement, kappa 0.90). The figure for questions depends on the investigator's multi-question convention, and so does "40 pages ask at least two questions" (6 of those 40 rest on it).
3. **Mix of 47 graphs, 58 tables, 28 text panels and 1 diagram: holds.** Type agreement is 100%.
4. **Graphs and tables reach the same depth by different routes: does not hold as stated.**
   - "Graphs carry more comparisons" rests on the one measure that fails the protocol's reliability bar (64% exact, kappa 0.53). The disagreements also fall unevenly: they hit premium tables hardest.
   - "Tables carry about twice the series" is mostly the deals-as-columns counting rule. The investigator half-admits this, and it is the reason series is dropped from the index.
   - The table edge on lookups and qualifications rests on reliable measures and plausibly holds.
   - "Total depth does not differ" uses an index defined after the data existed, and p = 0.57 means no difference was detected, not that there is none.
   - On the 25 paired exhibits the two coders' index means agree closely: graphs 10.0 vs 10.4, tables 11.5 vs 10.7. So the index itself replicates. The split by component does not.
5. **The stratum gap is a type effect: plausible but exploratory, and the p-values are overstated.**
   - The tests treat 134 exhibits as independent, when they are clustered in 64 pages and 8 books.
   - Part of the result is close to circular: text panels carry no series and almost no markers by construction. So "OP looks shallow because OP is text" restates the coding more than it discovers anything.
6. **Within tables, stratum matters (11.1 vs 4.9): the direction holds.**
   - On my own codes for the subsample: NT tables average 13.7 (n = 6) and VG tables 6.3 (n = 4).
   - The investigator's NT means are inflated by the per-reference comparison count. On Qatalyst p2, for example, the investigator's index is 30 and mine is 23.
   - The p = 0.01 has the same clustering problem as claim 5.

**Generator recommendation (chart above an aligned table).** I saw one of the 5 cited pages in my subsample, Centerview p10. It does show the chart on top and the table below, one column per bar. I did not check the other four or the code references.

## Summary

- **Hold:**
  - A1 rejected, both overall and against the registered rule.
  - Pages are mostly multi-exhibit (exhibit counts).
  - The exhibit-type mix.
  - Tables carry more lookups and qualifications.
  - The direction of NT tables being deeper than VG tables.
- **Do not hold as stated:**
  - Graphs carry more comparisons (unreliable measure).
  - Tables carry twice the series (a counting-rule artifact).
  - Total depth is equal and the stratum gap disappears: post-hoc, the clustering is ignored, and part of it is circular. Report these as exploratory.
- **Rule fixes for any re-run** (to be registered as an amendment, not edited into the frozen text):
  - define comparisons per reference value or per series;
  - count series per metric, not per printed column;
  - say whether a shared header bar belongs to an exhibit;
  - say whether a sequence of text panels split by entity counts as one set of small multiples.
