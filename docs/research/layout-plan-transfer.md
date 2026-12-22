# Do comparison examples improve a layout plan?

Exploratory open-reference review, 22 December 2026. The reviewer could locate the evidence needed for **9/9 tasks in each condition**. Each of three transactions tied at 3/3. The [optional examples](layout-examples.md#three-layouts-for-comparisons) prompted more specific instructions about labels and comparisons. They also introduced one visible departure from the source layout. Keep the examples optional. This exercise tested plans only.

## Matched design

I chose three archived public books from different transactions than the examples. One OpenAI agent inspected the source pages, prepared a common evidence ledger and wrote three baseline plans. It then read R17–R19 and wrote the second plans with the same headings and facts. Plans ran 62–67 words. I separately inspected the originals, checked the source hashes and recomputed peer medians.

A second OpenAI agent saw the ledger, tasks and paired plans labelled A and B. The order was randomized within role with Python Random(29). The example was second for forecast and first for the other two. A point required that the plan place the necessary evidence or clearly call for it through the ledger, including relevant basis and units. Omissions outside the three questions were recorded separately. All three chosen pages yielded both plans and both were reviewed. There were no renderings.

| Role and new source, filing image order | Baseline / with example | What changed |
|---|---|---|
| R17 · [Clearwater, PJT 12](https://www.sec.gov/Archives/edgar/data/1866368/000119312526067535/d95008dex99cii.htm) | 3/3 · 3/3 | The second plan fixes case order and specifies signed Street less management differences. It moves growth and margin below the plots. PJT puts them above. |
| R18 · [Bumble, Goldman Sachs and Morgan Stanley 12](https://www.sec.gov/Archives/edgar/data/1830043/000119312526495326/d123773dex99cix.htm) | 3/3 · 3/3 | The second plan offsets coincident labels and matches growth colours to bars. It drops the explicit yellow title band and case key. This wide quarterly page lacks the reference's peer groups and annual compound growth. |
| R19 · [Utz, Citi 18](https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxxv.htm) | 3/3 · 3/3 | The second plan limits median lines to peer columns and states the firm value unit. The first calls them peer medians but leaves the line span and $bn unit implicit. Both periods are forecasts. |

## Source checks and answer keys

**Forecast.** In 2027E management and Street revenue are $1,100m and $1,118m, with pre-SBC adjusted EBITDA of $418m and $409m. The published 2025E revenue difference is +$0m and +0.0% despite displayed bars of $730m and $731m. Keep the published delta visible. Do not calculate it from rounded bars or infer the underlying precision. Organic growth for 2025E uses rebased 2024A and 2025E revenue including full-year Enfusion and Beacon. The 2026E comparison rebases 2025E. Preserve those distinct note anchors and the pre-SBC margin basis. The ledger compressed this distinction into a general rebasing note, so the broad third question could pass even if a specific anchor were lost.

**Unit economics.** In 4Q28 monthly Bumble App revenue per user is $2.71 for management and $2.31 risk-adjusted. Annual growth is −1% and −8%, respectively. The first paired quarter, 2Q26, prints $3.46 and 2% in both cases. The shared ledger let both plans pass even though neither drawing nor label spacing was tested. The exercise tests transfer to a different unit and time basis, leaving the original example's company-level growth calculation untested.

**Peer multiples.** Ulysses consensus firm value divided by CY2026E and CY2027E EBITDA is 8.0x and 7.7x. Excluding Ulysses, the seven peer multiples in source order are 7.3, 7.0, 9.6, 8.1, 7.8, 8.0, 5.7 and then 7.3, 7.1, 9.2, 7.8, 7.8, 7.6, 5.6. The fourth sorted observations confirm 7.8x and 7.6x. Flowers, Marzetti and B&G have stock compensation added back in both periods using the last fiscal year's percentage of sales applied to consensus forecasts. Keep all six anchors. The $bn unit belongs to firm value alone.

## Limits and next test

The reviewer knew the study context and had worked with the Utz exhibit. Wording could reveal treatment. The same author wrote the second plan after the first, so revision time and example access are confounded. This is an adaptive comparison with three deals, one reader and a permissive scoring rule. No inference about banker preference, slide readability or general equivalence follows from the tie.

For a stronger check, use separate authors with equal revision time and give readers only the exported slides. Ask for the direction of the published difference, the two coincident values and the six note anchors. Score any changed source relationship separately. Retain the original rate placement on PJT and the explicit case key on Bumble.

Local replay uses ignored `corpus/research/head-replication/layout/`. The source script and JSON record paths, URLs, page indices and hashes. The facts, control and assisted JSON files preserve the actual writing. Run `python corpus/research/head-replication/layout/blind.py` from repository root to recreate the reviewer packet. Compare against `scores.json`. No blind benchmark, production change or human review.

## Follow-up without the evidence ledger

After the tie, I fixed five checks per deal before rescoring and gave the same checklist to the author and reviewer. Each independently read the six plans without the ledger. All parts of a check had to appear explicitly. Both had seen the source facts previously and the author knew which plan used each example.

| Deal | Five checks in scoring order | Baseline misses | With example misses |
|---|---|---:|---:|
| Clearwater | Case order, $m and pre-SBC basis, rates above plots, published signed differences above bars with direction, dates and rebasing notes | 2 | 1 |
| Bumble | Yellow title band, annual growth above monthly amounts, quarter divider, coloured case key below, offsets for coincident labels | 1 | 2 |
| Utz | Separate target, descending seven peers with $bn, fixed and labelled forecast rows, labelled median lines spanning peers only, keyed adjustment and date | 2 | 0–1 |
| Total | 15 checks per condition | **5** | **3–4** |

The readers agreed on 29/30 decisions. The Utz example plan names the two values and limits the lines to peers, but never says “median.” The author counted that as missing and the reviewer accepted the numeric labels. Require the statistic's name in a handoff and the result is four misses with examples. The original Utz plan names the statistic but leaves the line span implicit. Preserve both details.

The example plans improved explicit coverage on two deals and lost it on Bumble. They gained case order and difference direction on Clearwater at the cost of source placement. Bumble gained a collision instruction but lost the title band and bottom key. These equally weighted checks combine source fidelity with safeguards and were chosen after reading the plans. The modest difference is exploratory. It cannot settle visual preference or accuracy on a rendered page. Local files `strict.py`, `strict.json` and `strict-scores.json` retain the checklist and both readings in A/B order, with 1 for pass.

## Would the tool actually retrieve these examples?

I checked the three JPEG dimensions against the public MCP lookup function in `src/firm_memory/layout_examples.py`. All three are 16:9. Querying by role alone returns one example apiece. Adding the actual canvas changes one result.

| Transaction | Image pixels | Role | Role and wide canvas |
|---|---:|---|---|
| Clearwater | 1200 × 675 | forecast_comparison | R17 |
| Bumble | 1040 × 585 | unit_economics | None |
| Utz | 1200 × 675 | peer_multiples | R19 |

Bumble received R18 manually in the planning exercise. R18 describes a letter-landscape comparison across companies. The live exact lookup would return nothing for that request. Treat Bumble as a test of transferring advice across formats. An exact-match client would encounter that limitation for eight of the 16 roles on a wide canvas. That count describes library coverage, not frequency in client work.

For reuse, split the decision into two questions. Which analytical checks apply to this comparison? Which spatial instructions are compatible with the source page? Even the exact wide match R17 reversed the reference's placement of the rates. An agent should preserve explicit source placement and use examples to fill gaps. The next test should compare example text against just the calculation checks with the same source constraints. No lookup fallback was enabled.
