# Native charts in issuer workbooks

Exploratory screening, 23 December 2026. **Two 2026 workbooks supply 33 native charts with no external relationship targets.** These issuers are outside the adviser roster. Use them to test chart mechanics, without inferring bank style, editing fidelity or client preferences.

## Selection and exclusions

Searches for financial highlights, quarterly data, fact books and Excel supplements on first-party investor relations sites yielded 34 unique XLSX files across nine issuers, including older controls. A second reader verified each SHA-256 and found no matching workbook bytes elsewhere in the local corpus. KONE already supplied presentation PDFs, so its workbooks are not an independent publisher. Revisions or re-exports can evade byte deduplication.

Five files had native charts. The 29 without chart parts comprised ten prior Nishimatsu editions from March 2024 to June 2026, eight ITOCHU, three KONE, three Subaru, two Sumitomo Electric, two Sega Sammy and one Toyobo. A workbook without native charts may simply contain tables. The series were selected for accessibility. Counts do not estimate market frequency.

| 2026 issue | Native charts on visible sheets | Of which bar and line | Treatment |
|---|---:|---:|---|
| [Nishimatsu Construction, September interim](https://www.nishimatsu.co.jp/eng/ir/library/xlsx/factbook-September2026.xlsx) | 31 | 13 | Test alongside its [companion PDF](https://www.nishimatsu.co.jp/eng/ir/library/pdf/factbook-September2026.pdf#page=21) |
| [Daiwabo Holdings, November 11 update](https://www.daiwabo-holdings.com/en/ir/finance/data/main/0/teaserItems1/02/link/3107_Download%20IR%20Materials_20261111.xlsx) | 2 | 0 | Simple bar-chart control |
| [Nihon Kohden, year ended March](https://www.nihonkohden.co.jp/ir/library/factbook.html) | 17 | 12 | Quarantine for static XML checks only |

Nihon Kohden's 2025 and 2026 files each contain an external workbook link part and two external relationship targets. Its 2024 control has 17 charts and no such targets. The reporting year does not establish an upload date. No external relationships were followed and no workbook was executed or recalculated. Absence of external targets is a limited screen, not a safety certification.

## Reproduction and decision checks

Use the [Nishimatsu archive](https://www.nishimatsu.co.jp/eng/ir/library/factbook.html) and [Daiwabo data page](https://www.daiwabo-holdings.com/en/ir/finance/data.html). The XLSX digests are respectively `ad2307157d440d1bae59d0ac203d6da59552df777ef9a79e57493befa0b1c73f` and `e2170a0da403e23edccf47dcfcde0422b9a69d1bb438be17f1383867e13acf55`. The local ledger and inspection scripts remain under ignored `corpus/research/vintage-chart-search/`. To repeat on original bytes, open ZIP entries as data, follow only internal workbook → visible worksheet → drawing → chart relationships, and count distinct plot types in each plot area. Then compare cached numeric value points by index with stored numeric worksheet cells. Retain source order across ranges. Use relative and absolute tolerance 1e−9.

- Nishimatsu has 13 combinations, 15 bar charts and three pies. **79 of 88 numeric value references are unions of discontiguous cells.** All 326 cached numeric points agreed with stored values. On PDF p21, printed p19, the middle chart groups September half years separately from March full years. Profit for September 2026 is 176 in units of ¥100 million. Sales of 2,191 imply 8.03% on the displayed numbers versus 8.1% as printed. Preserve the source margin and flag the precision gap. The March 2027 value is a forecast.
- Daiwabo supplied 20 matched numeric points and four blank trailing positions. A blank is distinct from a plotted zero.
- The quarantined 2026 control exposed two parser failures. Requiring quoted worksheet names missed 48 value references. Reading shared-string IDs as numeric values created four false mismatches, including a region label and a dash. After type checks, 534 comparable numeric points agreed. Two additional series contain literal zeroes instead of references.

## Static reconstruction check

Run `python -m scripts.workbook_chart_audit FIRST.xlsx SECOND.xlsx` from the project environment. The order here is Nishimatsu then Daiwabo. The command emits aggregate counts in file order. It reads linked chart parts statically and does not evaluate formulas or follow external relationship targets. Use the two screened sources. This check is neither a package sanitizer nor a safety certificate for opening a file.

The script recovered 31 and 2 chart objects, 18 and 0 with multiple plots, 88 and 2 numeric series, 326 and 20 matching numeric values, and four trailing blanks on the second book. Independent XML review matched plot kind, series index, order and axis identities. All referenced axis IDs resolved. One changed numeric cell per workbook and, separately, a changed chart cache each led to one discrepancy in that workbook. A successful process exit indicates that the report was produced. Check the counts for stale or unsupported data.

Thirteen mixed-type charts understate the complexity. Five more Nishimatsu charts use two bar plots with separate left and right axes. Nine series lack their own category element. [Physical page 26](https://www.nishimatsu.co.jp/eng/ir/library/pdf/factbook-September2026.pdf#page=26) contains one pie displaying the first of two distinct cached series on chart 19. Chart 23 stores the same series twice and [page 27](https://www.nishimatsu.co.jp/eng/ir/library/pdf/factbook-September2026.pdf#page=27) shows one pie. Do not use the series count as the visible chart count. Category inheritance, secondary-axis scales, forecast styling, recalculation correctness, rendering quality and editability still require separate tests.
