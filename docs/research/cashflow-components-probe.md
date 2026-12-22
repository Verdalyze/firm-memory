# What can a proxy support below the DCF heading?

**Five operating schedules and three present-value calculations for the explicit forecast period** are feasible on these development cases. No terminal value, enterprise value, share price or sensitivity grid was computed. This 22 December 2026 exploratory replay adds arithmetic checks to the [query audit](cashflow-query-probe.md). The five issuers with supported vectors were eligible. All five ran. Clearwater and Spark remain on hold for the [earlier reasons](cashflow-retrieval-probe.md). No slides, model calls, banker reviews or changes to the original run.

## Operating schedules

Read the raw opinion, sales and adjusted EBITDA lines from the same archived filings as the verified cash flows. Keep each proxy's actual label and basis. The year-by-year revenue or net sales and adjusted EBITDA figures match all 60 comparable bank figures. IHS's proxy calls the measure adjusted EBITDA while the page calls the matching line post-IFRS EBITDA. This correspondence alone does not establish the lease adjustment.

Divide adjusted EBITDA by sales and compute sales growth between consecutive comparable years. Use the 2025 actual where the reviewed table includes it. Skip the first growth rate without a prior year and skip growth from the Utz stub to a full year. Exclude Utz's separately normalized 52-week growth. Score recomputed percentages against the bank transcription at one decimal place.

| Deal | Forecast periods | Margin exact | Growth exact | Both paths possible under rounding |
|---|---:|---:|---:|---|
| Select Medical | 10 | 9/10 | 9/9 | Yes |
| IHS | 5 | 3/5 | 4/4 | Yes |
| KORE | 4 | 1/4 | 1/4 | Yes |
| Mister Car Wash | 5 | 5/5 | 2/5 | No with 2025 actual |
| Utz | 6 | 4/6 | 3/4 | Yes |

Only **41 of 56** percentages reproduce directly. Allowing ±$0.5 million on each input and ±0.05 percentage points on a displayed rate makes 55 of 56 individually possible. For a stricter check, intersect each year's sales range with the sales implied by its EBITDA and margin, then with the previous feasible sales range grown at the disclosed rate. This preserves a common sales denominator across adjacent calculations. Intervals are closed and assume nearest rounding. Feasibility cannot recover unrounded amounts.

**Mister Car Wash, 2026 growth.** Checked the original image. It shows 6.4%. The [proxy's January table](https://www.sec.gov/Archives/edgar/data/1853513/000119312526174850/d88915ddefm14c.htm) includes both 2025E and 2025A. Actuals imply 6.84% with a possible 6.75–6.94% range. The estimate implies 6.34% with a possible 6.24–6.44% range. Testing the estimate after seeing the discrepancy makes the full path feasible. This does not establish the bank's denominator. Hold that cell or show an explicitly labeled calculation from actuals. Do not switch bases silently.

## Cash flow and equity adjustments

- **Select Medical.** Sum NOPAT, signed distributions, depreciation and amortization, working capital changes and capital expenditures from the proxy table. Four of ten periods equal reported UFCF exactly. The other six differ by $1 million.
- **Utz.** Rebuild operating cash flows from adjusted EBITDA and the seven adjustments in note 3. Three of six match exactly. Applying the disclosed Class A ownership to reported operating cash flows reproduces four of six Class A amounts after rounding. All differences are at most $1 million. Keep the disclosed series and record differences. Applying ownership to debt and cash while retaining the full NOL benefit reproduces all three printed adjustments. No firm value or equity value follows from these adjustments alone.
- **Mister Car Wash.** Centerview's opinion gives debt including finance leases and cash as of the discount date. Their difference is $782 million. The fee disclosure is outside this definition. No deduction for advisory fees was assumed.
- **IHS and KORE.** Keep reported UFCF. This replay did not establish complete line-by-line bridges. In particular the IHS post-2030 receivables adjustments fall outside the explicit forecast.

## Forecast cash flows only

Use the two discount-rate endpoints in the same adviser's DCF passage only where that passage specifies mid-year timing. Discount the first full year at 0.5 years and advance one year per cash flow. For each rate, sum the present values of the rounded UFCF row. The input bound is the present value of an error of $0.5 million every year. It assumes exact stated rates and timing.

| Deal | Rates, low then high | Forecast-only PV at those rates, $m | Input bounds, ±$m | Reduction if switched to year-end, $m |
|---|---|---|---|---|
| Select Medical | 10%, 12% | 2,287.5 / 2,092.1 | 3.22 / 2.99 | 106.5 / 115.2 |
| KORE | 14.5%, 16.5% | 143.1 / 138.2 | 1.54 / 1.50 | 9.4 / 10.2 |
| Mister Car Wash | 10%, 12% | 535.0 / 505.9 | 1.99 / 1.91 | 24.9 / 27.9 |

These are supplemental calculations. The original tables do not separately report those forecast-only PV endpoints. The IHS and Utz opinion passages disclose discount rates but lack explicit timing. Neither the IHS memo totals nor the Utz image's mid-year note supplied a missing input.

## Falsification and reproduction

Replacing mid-year with year-end blocked all three calculations. The BofA year-end analysis in the same Mister Car Wash proxy was rejected both alone and mixed with Centerview's passage. Prepending the real adviser fee disclosure left net debt unchanged. Substituting fees for cash or changing the balance date blocked it. Adding the aggregate fee would overstate this defined net debt by $6.5 million. A one-point error in the first margin failed the joint rounding test on each feasible path, including the alternate Mister Car Wash basis.

The first synthetic timing check failed before implementation. During development the IHS heading percentage interrupted amount parsing, Mister Car Wash's trailing CAGR shifted the ratio comparison, and one Utz compensation amount lacked a dollar sign. The replay now isolates the sales line, skips those CAGRs and checks the complete note vector. The manually reviewed line ranges and transcription rules are specific to these known filings. All reference values are used for assessment only. No independent holdout or evidence of better generation.

Run `.venv/bin/python scripts/cashflow_components_probe.py` from the repository root with the ignored archive and Python 3.13.14. Add `--details` to inspect operating rows and ratio bounds locally. Two runs agreed on SHA-256 `0ca75a5a320d956c51e90aa50d085b43ab0259e7006cf89a9d55db3902b09c6c` over task IDs, proxies, transcriptions, operating rows, comparisons, PV calculations and adjustments.
