# Bowhead | Recovering the missing dividend discount assumptions

Exploratory, open-reference reconstruction of printed page 20 of [KBW's July 30, 2026 Project Trident presentation](https://www.sec.gov/Archives/edgar/data/2002473/000114036126034886/ny20080231x2_ex-c12.htm). This selected failure from the [omission audit](H25-omission-audit.md) illustrates why the evidence available to the analyst matters. It cannot measure a model or renderer improvement.

## Two input budgets

The first native H25-GPT output used the [proxy excerpt](https://www.sec.gov/Archives/edgar/data/2002473/000114036126039513/ny20080231x9_defm14a.htm), house instructions and a general slide type. The draft summarized assumptions and per-share values. None of the ten rounded annual amounts occurred even as a digit substring in the 32,164-character task excerpt. A proxy-only draft should flag missing forecasts. Supplying the actual bank page changes both information and layout guidance.

The revised slide uses the complete 30-image exhibit, including the text layer where present. The final page contains only a logo, transcribed manually. Printed pages 20 and 27 carry the wrong folios in extracted text, 19 and 26. The reconstruction follows the visible pages. It uses the full KBW lockup from the image and Carlito as a close available typeface. The page contains two indented schedules and assumptions. Adding a chart or a large summary table here would change its purpose.

Printed page 25 confirms all ten rounded figures on page 20. Earnings use adjusted net income, which page 27 reconciles to projected net income. Equity uses year-end GAAP equity before purchase accounting. Average equity from the return calculation would change the terminal basis. For example, 2031 uses $526.2 million of total equity, while average equity is $508.2 million.

## Separate analytical check of printed page 21

Assume December 31, 2026 as time zero, year-end 2027–2031 dividends of $200.6m, $33.2m, $65.6m, $96.5m and $121.1m, and a terminal payout at the end of 2031 of $526.2m times the listed multiple. Discount each cash flow by its year from time zero. Divide the sum by 34.698212 million diluted shares, the share count in the notes to pages 25 and 27. Timing and reuse of the EPS denominator are reconstruction assumptions. No original spreadsheet was available.

| Calculation, one change per row | Matches to the displayed cent out of 25 |
|---|---:|
| Year-end reconstruction | 20 |
| Dividends half a year earlier, same terminal date | 0 |
| Rounded terminal equity of $526m | 4 |
| Rounded diluted shares of 34.7m | 21 |
| Adjusted earnings substituted for dividends | 0 |

Both extremes match, $26.54 at 11.5% and 1.75x and $41.29 at 7.5% and 2.75x. At 2.25x and 8.5%, 9.5%, 10.5% and 11.5%, the reconstructed prices are $0.01 below the filed amounts. At 9.5% and 2.00x the reconstruction is $0.01 above. The rounded share count happens to improve the count by one cell. That result alone cannot identify the share precision used by KBW.

Holding the discount rate fixed makes modeled value linear in the terminal multiple. The 2.25x column should therefore be the midpoint of the adjacent columns before display rounding. In each of the last four rows the displayed midpoint is one cent above the mean of its two displayed neighbors. At 9.5% the two neighbors average $33.34 and the filed midpoint reads $33.35. The underlying precision, exact share basis and spreadsheet formulas remain unknown. Preserve the filed values and ask for the workbook before drawing a conclusion about the residuals.

## Reproduction and controls

Run `python -m scripts.exchange_bowhead` in the local Codex runtime Python environment with its bundled Node runtime, Presentations helper, macOS sips, LibreOffice and the ignored historical corpus. The script writes the book packet, 25-cell comparison, source and earlier PDFs, revised PowerPoint and PDF under `corpus/research/exchange/bowhead`. Only the KBW logo is a picture on the revised slide. Master typography and original file structure cannot be recovered from the JPEG.

The source and earlier PDF image streams matched the original JPEG hashes. I inspected the exported slide alongside the filed page, checked every year and value in both native tables and in the PDF, and verified that first and last amount changes in a disposable package propagated through LibreOffice. The checks rejected a swapped earnings pair, a changed equity endpoint and independent mutations of the evidence for equity, dividends, share count and the minimum per-share value. Microsoft PowerPoint itself was not tested. No historical scores or slides changed.
