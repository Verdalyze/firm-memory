# Select the template by publication series and exhibit

Exploratory research on 22 December 2026. The date of an observed change is bounded by the two issues inspected. No internal brand launch dates are known. Match the firm, product and exhibit role before applying the following edition boundaries. For reproduction of a supplied historical template, preserve the historical example.

| Tagged series | Last observed earlier design | First issue for the current treatment | Evidence |
|---|---|---|---|
| hl-cyber-dashboard | Q4 2024 | Q1 2025 | [20 pt Light becomes Semibold](adviser-template-history.md). The blue heading band had already disappeared in Q2 2024. |
| lincoln-chemicals-valuation | Q3 2024 | Q4 2024 | [Portrait becomes widescreen](adviser-template-history.md). The title changes with the canvas. |
| db-fixed-income-ratings-liquidity | July 25, 2024 | October 24, 2024, Q3 | [22 pt bold and a larger canvas](modern-type-pairs.md). Earlier calls that same year used two different regular headings. |
| bip-investor-day-interior | September 2024 | September 2025, Q3 | [Open Sans to SeasonMix](ir-template-history.md), with the later treatment repeated in 2026. |

For library suggestions, the reviewed slide metadata keys are `design_series` and `design_issue`. Use the exact series ID above and an edition in YYYY-Qn format. The mapping uses the first observed edition to avoid inventing a specific day. Each boundary applies to its named series only. A recognized series missing its edition is held out of layout suggestions. Untagged records use filing date for ranking. A publication in a different division provides no automatic cutoff. The current EDGAR set has no reviewed series tags. Outside filings, the measured PDFs stay in the research area. Automatic matching between those pages and EDGAR records remains unvalidated.

`build_library` ranks eligible layouts within role by date with issuer diversity. Archive statistics and analysis remain unchanged. A missing, invalid or future filing date no longer reenters a modern list as a backup. The old frequency order is available with `recent_layouts=False`. This supersedes the fallback described in [the first replay](library-vintage.md). Regression tests cover the four edition boundaries, later uploads, missing issues, future dates and unrelated series.

## A stable control

Morgan Stanley fixed income investor presentations from [2022](https://www.morganstanley.com/content/dam/msdotcom/en/about-us-ir/pdf/Morgan_Stanley_3Q22_Fixed_Income_Investor_Presentation.pdf#page=4), [2023](https://www.morganstanley.com/content/dam/msdotcom/en/about-us-ir/pdf/Morgan_Stanley_3Q23_Fixed_Income_Investor_Presentation.pdf#page=4), [2024](https://www.morganstanley.com/content/dam/msdotcom/en/about-us-ir/pdf/Morgan_Stanley_3Q24_Fixed_Income_Investor_Presentation.pdf#page=4), [2025](https://www.morganstanley.com/content/dam/msdotcom/en/about-us-ir/pdf/Morgan_Stanley_3Q25_Fixed_Income_Investor_Presentation.pdf#page=4) and [2026](https://www.morganstanley.com/content/dam/msdotcom/en/about-us-ir/pdf/Morgan_Stanley_3Q26_Fixed_Income_Investor_Presentation.pdf#page=4) retain the liquidity page at PDF p. 4. All five books have nine qualifying interior pages with Arial Bold 26.7 at x48 normalized to a 960 pt width. Visual inspection of both endpoints confirmed two bar charts above stacked columns and a composition donut. The corresponding 2021 URL returned 404. No new boundary was inferred. This is a fixed income control, with no evidence here about Morgan Stanley M&A mandates.

## Screening current typography

Firecrawl and publisher searches on 22 December used 2026 investor presentation, infrastructure capital markets day, Brookfield investor day and quarterly fixed income presentation. Screened original PDFs with visible issue labels. Excluded transcripts, secondary mirrors and documents without an identifiable edition. The following eight files are a convenience sample, including one adviser study shared across workstreams. The sample contains 515 pages, of which 424 met the text screen. Avoid pooling correlated pages into a measure of preference.

[solaris](https://ir.solaris-energy.com/~/media/Files/S/Solaris-IR/reports-and-presentations/sei-investor-presentation-september-30-2026.pdf), [dhl](https://group.dhl.com/content/dam/deutschepostdhl/en/media-center/investors/documents/presentations/2026/DHL-Group-August-2026-Roadshow-Presentation.pdf), [kalmar](https://www.kalmarglobal.com/4a1652/globalassets/ir/quarterly-reports/2026/kalmar-investor-presentation-july-2026.pdf), [fortis](https://www.fortisinc.com/docs/default-source/investor-presentations/q2-2026-investor-presentation---final.pdf?sfvrsn=1cf5ed07_1), [transunion](https://investors.transunion.com/~/media/Files/T/Transunion-IR-V2/reports-and-presentations/2026-investor-day-presentation.pdf), [yara](https://www.yara.com/siteassets/investors/057-reports-and-presentations/capital-markets-day/2026/yara-capital-markets-day-presentation_2026.pdf), [bip](https://bip.brookfield.com/sites/brookfield-bip-v2/files/Brookfield-BIP-IR-V2/2026/Q2/bip-investor-day-2026-presentation.pdf), [hl](https://cdn.hl.com/pdf/2026/transportation-logistics-tech-update-dec-26.pdf)

| Book | Screened in / total | Dominant title face | Median title pt | Left pt | Body mode pt, median |
|---|---:|---|---:|---:|---:|
| Brookfield Infrastructure | 26/54 | SeasonMix Regular | 32 | 45 | 15.5 |
| DHL | 66/67 | Delivery Bold | 24 | 34 | 13.3 |
| Fortis | 40/42 | Poppins Light | 24 | 26.1 | 12 |
| Houlihan Lokey | 33/42 | Segoe UI Semibold | 20 | 26.3 | 8 |
| Kalmar | 49/57 | Arial Bold | 36 | 43.4 | 17 |
| Solaris | 26/30 | Calibri | 22 | 65.2 | 11.5 |
| TransUnion | 128/154 | Arial Bold | 29 | 53.3 | 16 |
| Yara | 56/69 | Arial Bold | 32 | 52.8 | 13.3 |

Replay with `uv run --no-project --with 'pymupdf>=1.25,<1.27' python scripts/modern_type_probe.py <files.pdf>`. The screen takes the largest text run of at least five characters in the upper 22% of each page, requiring a 15 pt normalized minimum and at least 150 nonpadding characters across the middle. Body size is weighted by character count per page. An embedded graphic, unusually large callout or running header can distort this. Review the original page.

In the five-page Penske study the original 25 pt bold single-page heading gave way to a 22 pt regular headline at x32. A second five-page export used 20 pt bold at the same x. Both used Arial, 10.5 pt median body mode, the same five analyses and the same 20 company marks. Extracted PDF text matched on every page. The regular version was selected for inspection given the request for lighter type. No claim of reviewer preference. The study uses Moelis exhibit 9, printed 55–57, as its financial source. The exhibits are newly composed.
