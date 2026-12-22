# Can the original adviser excerpt specify the cash flow search?

**Six complete queries from seven deals, all six correct on the development examples.** One abstention. The original excerpt does not give Clearwater's discount date explicitly. Five searches returned the same verified rows as the [manual query probe](cashflow-retrieval-probe.md). Spark's query is complete but its extract lacks the row. This is a second exploratory audit on the same seven assignments, 22 December 2026.

## Inputs and scoring

The parser gets only normalized original facts and optional bank metadata. “Cutoff” means the date to which the cash flows are discounted. It does not establish when the analyst could have known the projections. A completed query requires an adviser, forecast case, start including any stub, final year, ownership or tax qualifier where relevant, and an explicit present-value date. Only complete queries proceed to retrieval.

The script looks back from the first mention of unlevered free cash flow to the DCF heading. It searches the first 300 characters after the heading for the adviser performing the analysis and the next 360 after the cash flow phrase for the case and period grid. It looks through 1,800 characters after the start of that phrase for the date and basis. It normalizes capitalization and an optional Partners suffix when comparing bank metadata. An inconsistent bank name triggers abstention.

For scoring, use the previous manual queries and newly hand-read present-value dates. The extractor never receives these keys, issuer IDs, proxy tables or bank values. The **downstream** row check still uses reviewed proxy line ranges and the previous transcription key for scoring. Both tests are retrospective and tuned to known wording. There is no independent estimate of accuracy.

| Task | Parsed adviser | Case and period | Explicit cutoff | Row |
|---|---|---|---|---|
| 2 Select Medical | Goldman Sachs | Forecasts, 2026–35 | 2025-12-31 | Exact |
| 5 IHS | J.P. Morgan | February 2026 forecasts, 2026–30 | 2025-12-31 | Exact |
| 11 KORE | Rothschild & Co | February projections, 2026–29 | 2025-12-31 | Exact |
| 16 Spark | Perella Weinberg | Company forecasts, H2 2026 then 2027–31 | 2026-06-30 | No row |
| 22 Clearwater | PJT Partners | Financial forecasts, 2026–30, tax benefits separate | Abstain | Skipped |
| 28 Mister Car Wash | Centerview | January 2026 standalone, 2026–30 | 2025-12-31 | Exact |
| 31 Utz | Citi | Projections, Class A, Q2–Q4 2026 then 2027–31 | 2026-03-29 | Exact |

Each non-date field matched on 7/7. The original bank metadata alone has four exact strings, two spelling or suffix variants and one missing name. Suppressing it produced the same predictions. The parser avoided the terminal and share-count dates at Clearwater and the market data date at Spark. Precision among issued queries was 6/6 with coverage 6/7. Among supplied rows, 5/5 matched with coverage 5/7. These seven transactions are the entire sample.

## Trying to break the result

After the initial implementation, the original examples passed. The first test before implementation stopped at the absent extraction function. All changes below operate on in-memory copies. The two scripts keep their separate versions of the checks.

| Perturbation | Initial behavior | Follow-up |
|---|---|---|
| Replace each explicit discount date with 31 December 2024 | 6/6 accepted the stale date | Check against the start of the forecast grid. All six abstain. |
| Remove the Class A attribution or “separately valued” | Both silently lost their qualifier | Require paired ownership or tax evidence. Both abstain. |
| Replace February with November at IHS or July at KORE | The original source check rejected KORE. It released the February row for the November query at IHS because both vintages occur in the same caption. | Check the case in the explicit approval clause. Both rejected. |
| Change 29 March to 10 March at Utz | The facts parser accepts a different day in the same month. | Compare with the period-end note in the projection table. The inconsistent date is rejected. |
| Change the same Utz day in both excerpt and proxy | — | **Missed.** Two passages in one filing can repeat the same error. |

Removing the heading or period connector and supplying an unrelated adviser each blocked all seven queries. Deleting the valuation dates or inserting a second conflicting date blocked all six previously dated queries. Each mutation is a diagnostic on the same deals.

Keep these rules experimental. The narrow phrases, calendar conventions and window sizes reflect seen data. They can miss other fiscal calendars, an earlier incidental cash flow mention or a different ownership structure. The date consistency check relies on an additional period-end note for the observed quarter stub. A new test should freeze these rules, separate transaction families, include independent dated evidence and count missing or conflicting inputs.

## Reproduction

Run `.venv/bin/python scripts/cashflow_query_probe.py` from the repository root with the ignored archive and Python 3.13.14. Two runs agreed on SHA-256 `b760a25063c1ac8f88efc2d9eb812aba06ac2954fd5125f24792747f76b0735e` over IDs, original facts, bank metadata, extracted queries, dates and returned vectors. The [earlier probe](cashflow-retrieval-probe.md) fingerprints the source materials. No model calls, generation, votes or changes to frozen inputs.
