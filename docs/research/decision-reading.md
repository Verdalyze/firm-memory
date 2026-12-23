# What chart labels and added analysis actually bought

23 December 2026. Exploratory, after the [AN01 reader freeze](protocols/AN01.md). The main decision test hit its ceiling. We can justify a label for a particular lookup. We have no evidence here for adding commentary to every chart.

## What changed on the page

The owner asked for an original illustrated investment paper using data alone. We used the [Australian Energy Market Operator archive](https://www.aemo.com.au/energy-systems/electricity/national-electricity-market-nem/data-nem/aggregated-data) for an invented South Australian storage acquisition. No adviser template was retrieved. The buyer, terms, controls and schedules were illustrative. Realized market prices and hypothetical dispatch can support a historical scenario only.

Each treatment preserved the same page layout, axes, values, usual series names and surrounding pages. The first added 16 selected point labels across six exhibits, including the caption on a horizontal reference line at the already printed net fee. The second replaced passages describing the facts with an applied comparison or a condition that changes the decision. Some edits also made new facts available. The pages covered exceptional trading days, sales versus costs, capping daily margins, replacing cells, contract terms and an earnout.

We checked the 25 embedded workbooks and chart caches for matching numbers across four exports. Only the new constant reference line added data. All 14 untargeted images were identical at each width. The [export checks](export-labels.md) found no further contacts on the four study versions. Literal series names, mixed plots and custom annotations still required manual checks.

## Paired reads

Sixteen fresh readers each saw three pages. A reader saw no second version of a page. The two widths were 800 and 1,150 pixels. All 48 page readings arrived on the first attempt. Two further readers scored the 192 short answers in opposite orders with arm and size hidden. They agreed on all codes. There were 183 complete answers, five approximate readings within the secondary tolerances and four qualified abstentions. None were scored as invented. These are related model readers. Agreement does not establish human reading speed, design preference or factual reliability in other contexts.

| Edit | Decision | Exact or specified lookup | Second comparison | Correctly declined |
|---|---:|---:|---:|---:|
| Facts and usual labels | 12/12 | 8/12 | 10/12 | 12/12 |
| Selected labels | 12/12 | 12/12 | 10/12 | 12/12 |
| Applied explanation | 12/12 | 11/12 | 12/12 | 12/12 |
| Both edits | 12/12 | 12/12 | 12/12 | 12/12 |

Each cell is six pages read twice. Only the third row changed with width. The lookup there improved from 5/6 to 6/6 at full size. Its extra success was a reader giving explicitly rounded estimates that fell inside the frozen tolerance. The reader could not see both figures to the requested two decimals. Keeping the frozen grade and requiring an explicitly recoverable exact pair in a sensitivity check gives 11 and 10 passes respectively. Allowing the wider prespecified estimate tolerance gives 12/12 in every row.

| Question | Selected label effect | Applied explanation effect | Effect range leaving out one page |
|---|---:|---:|---|
| Primary changed decision | 0 pp | 0 pp | 0 for both |
| Lookup | +20.8 pp | +12.5 pp | +10 to +25, +5 to +15 |
| Second comparison | 0 pp | +16.7 pp | 0, 0 to +20 |
| Unsupported question | 0 pp | 0 pp | 0 for both |

Differences are averages of matched within-page, within-width contrasts over the other edit. Replicates share one transaction. The model reader varies with the presentation. No formal generalization or hypothesis of a universally good density follows.

## Where the gains came from

- Price limits at four and five capped days could be estimated from a line. A reader asked for hundredths of a million needed the exact printed amounts. With labels both readers recovered the pair. Requests for exact figures from a small line chart naturally favor visible labels.
- The two current price limits at the stated degradation rate drove the other lookup misses. The value of extra cells at their replacement date and the difference in bid limits today were already distinguished in both versions.
- The apparent explanation gain came entirely from the cost-versus-sales page. The dates on the scatterplot identified two comparison days. Only the applied passage supplied the separate June counterexample. Four other readers appropriately withheld the requested date and loss. Leaving out that page eliminates the gain. This is an information availability result.
- No main decision improved, including the alternative term, replacement price and earnout threshold. The questions specified which assumption to test. That makes the task easier than independently finding the decisive assumption.

The next comparison should keep every fact and exhibit fixed, change only where the exception is explained, and require a reader to identify a decisive exception without naming it in the question. Check both source coverage and reader recovery. Preserve a clean one-series control.

## Replay

Retained locally in the original delivery workspace. Run `python an01/setup.py` to check worksheets, assignments and image hashes, then `python an01/grade.py` to reproduce the two anonymized packs and `python an01/score.py` for the tables. No model reruns are needed. Input seals are in the plan. Answer digest list `4a2381c59ac9`, assignment `8c9fab11b182`, graders `4b21e4726e9e` and `a2d4d87ad3ee`, long-form marks `b5ccc8383258`, tally `349a9144e4b7`. An initial size comparison attempted to read a file before the reference was rendered. Rendering the reference first verified the 14 controls without changing the study input digest. No responses had been requested then.
