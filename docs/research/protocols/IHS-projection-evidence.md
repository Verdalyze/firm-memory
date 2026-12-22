# IHS Towers | What the rounded bars hide

Independent evidence check for the [operating chart trial](IHS-chart-transfer.md), 22 December 2026. Exploratory, open reference, one transaction. This checks the bank inputs. The renderer, workbook and exported page need separate checks.

## Basis and controls

[J.P. Morgan's 12-image Project Mango book](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3.htm) is dated 16 February 2026. [Image 4, printed page 3](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3img004.jpg) compares management estimates as of 2 February with Street consensus. No separate Street cut-off appears on the page. Fiscal years end 31 December. Preserve 2025E through 2030E, including the estimate suffix for 2025.

I read the green and grey pairs and the two rate rows visually, then matched all 16 six-value series against the filing text. The local ledger `corpus/research/exchange/business/audit.json` holds 48 dollar labels in billions and 48 rates in percentage points. Each array orders revenue, EBITDA, EBITDAaL and unlevered free cash flow (UFCF), then management and Street, then chronological year. The ledger SHA-256 is `59d4adf84b07cd3b0879c970b2fc70162ee61f5930df46649af20480f6028ff0`.

[Image 7, printed page 6](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3img007.jpg) supplies management figures in millions. Read the six December estimate columns and exclude terminal value. Divide by 1,000 and round to one decimal. All 24 management amounts match. Street has no equivalent full schedule in this book. Equal labels can conceal different heights, especially across all six revenue pairs. Avoid reverse engineering unreported precision from pixels.

| Rate check using page 6 amounts | Denominator | Matches at 0.1 percentage point |
|---|---|---|
| Annual revenue growth | Previous year revenue, starting with $1,655m for 2024A | 6/6 |
| Post-IFRS EBITDA margin before stock compensation | Same-year revenue | 4/6 |
| Pre-IFRS EBITDAaL margin before stock compensation | Same-year revenue | 5/6 |
| UFCF conversion | Post-IFRS EBITDA before stock compensation | 6/6 |

All 18 growth and margin rates printed on page 6 match page 3. Recomputing from whole millions yields 60.3% and 60.9% for 2029E and 2030E EBITDA margins versus 60.4% and 61.0% printed, and 50.5% versus 50.6% for 2025E EBITDAaL. Allowing each numerator and denominator ±$0.5m gives upper bounds of 60.369%, 60.981% and 50.592%. Each can round to the bank's figure. Preserve the printed rates. As negative controls, dividing UFCF by EBITDAaL or by post-IFRS EBITDA after subtracting stock compensation reproduces zero of six conversion rates in either case.

## Where the differences matter

- **Leases change the comparison.** In 2030E management leads Street by 3.1 percentage points on post-IFRS EBITDA margin and trails by 0.3 points after leases. Management deducts $177m from $1,367m to reach $1,190m. The corresponding margin reductions are 7.9 points for management and 4.5 for Street. The implied difference warrants checking broker lease treatment before attributing it to operating performance.
- **Sale proceeds affect the trend.** From 2027E to 2028E management UFCF inches from $517m to $518m while EBITDA rises from $1,122m to $1,195m. Conversion falls from 46.1% to 43.3%. Removing only Rwanda cash receipts ($55m and $18m) leaves $462m and $500m, or 41.2% and 41.8%. This mechanical sensitivity omits any tax or operating adjustments. It does not establish recurring cash flow.
- **The two cash series use different definitions.** Management starts with pre-IFRS NOPAT, adds depreciation and amortization, impairment and other noncash charges, deducts both capex categories, includes the signed working-capital cash contribution and adds Rwanda proceeds. Page 6 places $23m in 2026E with a blank in 2025E. Summing the displayed rows gives UFCF within $1m each year. The bank describes Street as EBITDAaL less taxes, capex and the change in working capital. Both conversion rows use post-IFRS pre-stock-compensation EBITDA. The 2027E management lead of 4.3 points cannot be assigned to operating efficiency from these data.
