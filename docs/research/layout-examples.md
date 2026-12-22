# Public layout examples by task and canvas

Exploratory transfer, 22 December 2026. The current [board-book library](reference-firms.md) covers seven eligible firms. A new optional MCP tool, `layout_examples`, initially added 14 hand-reviewed examples from eight other firms on the same roster. Two further examples come from 2026 transaction books. Their geometry can help answer a design question. They supply neither transaction facts nor evidence of an individual client's taste.

Call with `{"role":"market_overview","canvas":"wide"}` to get a four-part sector comparison beside a methodology column. Omit canvas to see the other market overview organized around four different measures. An unsupported combination returns an empty array. Coordinates and type are on the original PDF page in points. Preserve aspect ratio or recompose and verify. For example, the 612 by 792 peer table needs more vertical space than a widescreen page. Scale point sizes by target width divided by source width only for the same aspect ratio.

The tool reads a small reviewed set of design instructions. It requires no file path, client identity, private store or model call. It returns no source company names, figures, quotations or images. All source IDs resolve below. The template must still suit the evidence. A firm's approved standard takes precedence. The existing `visual_types` counts, independent brief and frozen runs remain separate.

## Evidence ledger

All numbers are PDF page numbers. See the [boutique sources and digests](boutique-coverage.md), [independent advisers](independent-coverage.md) and [font visibility checks](type-visibility.md). Selection prioritized a new analytical relationship in an underrepresented firm. It was not a random sample. Repeated pages from one book do not represent independent votes.

| ID | Source and page | Design decision |
|---|---|---|
| R01 | Lincoln International, Q3 chemicals, 6 | Grouped headings on a widescreen table with 20.3 pt row pitch. |
| R02, R03 | William Blair, November aviation, 6 and 7 | Preserve portrait orientation. Increase pitch for longer transaction names. |
| R04 | Lincoln International, Q3 facilities, 4 | Index method beside a 2 by 2 comparison. Skip invisible font metadata. |
| R05 | Piper Sandler, June investor presentation, 16 | Read the rotated page as landscape. Keep units and ordinal ranks separate. |
| R06, R07 | Evercore, February secondaries, 8 and 4 | Four complementary views or a stock and flow comparison with drivers. |
| R08, R09 | Lazard, July energy study, 8 and 11 | Distinguish conditional ranges and align financing assumptions below their scenarios. |
| R10 | [Deutsche Bank, 29 October, 13](https://investor-relations.db.com/files/documents/quarterly-results/2026/Q3-2026-Fixed-Income-Call.pdf#page=13) | Match absolute headroom trends to ratios and composition. |
| R11 | [JPMorgan, 13 October, 3](https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/quarterly-earnings/2026/3rd-quarter/2b5b9a7e-a968-4985-94ad-5fa949a08d1c.pdf#page=3) | One wider schedule and a narrower explanation with a business line tie-out. |
| R12, R14 | Perella Weinberg, October investor presentation, 9 and 12 | Separate balances from period flows. Display class balances and a signed bridge. |
| R13 | Evercore, Q3 investor presentation, 14 | Linked sector taxonomy with distinct quantitative totals. |
| R15 | [Barclays, January, 20–21](segment-transfer.md) | Six periods on a letter landscape canvas. Separate the reported total from the segment mix denominator. |
| R16 | [Citi, July, 12](utz-transfer.md) | Update ranges across dates on a shared scale. Keep benchmark crossings visible. |

R15 and R16 come from raster sources. Only the aspect ratio was used to classify the canvas. Neither example asserts a font or physical page size.

Firecrawl searches for Q3 2026 sector multiples and infrastructure updates returned several long-form reports. Excluded unrelated annual reports, releases and transcripts. Publisher searches for Q3 2026 investor results and fixed-income calls provided the following source hashes. Page images were inspected beside text coordinates. Stifel's p. 14 is a rejected raster example. A source can be eligible as a publisher yet unsuitable as a slide template.

- R10, `db.pdf`, SHA-256 `d73da7ad3c42d58487ad6587abf7d1ca39eb1f6c08a2efd05ecec8fb77e35407`
- R11, `jp.pdf`, SHA-256 `b310e1fcd9eb8fa27994bda360eb8798772e342184a110c75c4cbad893983f6a`

## Checks and limits

Using the stdio server without an attached board-book library, the 11 roles crossed with five page formats generated 55 calls, with 14 matches and 41 empty results. This measures lookup specificity. A chart can be a good match in format yet have the wrong denominator. Each example therefore includes a verification question. All pages were open to the reviewer. None was added as a training deal. The [holdout audit](coverage-holdout.md) explains why a name screen is insufficient for a blind experiment.

For R14 I visually reviewed [the original p. 12](https://investors.pwpartners.com/static-files/d4d1a9aa-6432-4473-9dda-d662f104c14b#page=12) and transcribed the native totals, components and movements separately. The local PowerPoint replay draws six stacked balances and ten floating movements. The bars anchor to the reported total and reported unit count. Component labels preserve reported values. Two component sums differ by 0.1 million in opposite directions, within rounding precision. The bridge itself reconciles at all five closes. The 2026 partial year stays labeled September. Thin guide lines connect movements, and labels sit outside narrow segments to keep contrast. The new annotation gives the Class A fraction of combined instrument count. It is not a measure of voting rights.

Run `PYTHONPATH=src:. .venv/bin/python -m scripts.capital_bridge /tmp/bridge.pptx` with a fresh path, export to PDF using LibreOffice, then read each PDF using `scripts.r07_readback.words(path,page,0)`. In the vertical interval 0.14 to 0.72, keep single-decimal strings with optional surrounding parentheses. Sort by horizontal bucket `round(35*x)`, then vertical center. All 28 ordered labels matched. Source and replay have different footnote lengths. The summary notes in the replay do not replace the full source definitions. The slide contains editable shapes, without workbook linkage. The test covers one manually mapped case and cannot establish autonomous extraction, visual preference or general transfer.

After adding R15 and R16, an in-process MCP check crossed 13 roles with five formats. Sixteen combinations returned one reviewed example each. The other 49 returned no results. The new queries are `{"role":"segment_mix","canvas":"letter_landscape"}` and `{"role":"valuation_updates","canvas":"wide"}`. The [six-deal audit](layout-transfer-audit.md) used the earlier 14 examples.

## Three layouts for comparisons

| Lookup | Public page in filing order | Detail to preserve |
|---|---|---|
| R17 · forecast_comparison · wide | [J.P. Morgan, IHS, image 4](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3.htm) | Four plots each have a matching rate table. Preserve the case order and accounting basis across both layers. |
| R18 · unit_economics · letter_landscape | [Moelis, PAG, image 9](https://www.sec.gov/Archives/edgar/data/1019849/000114036126045394/ny20083135x2_exc3.htm) | Five margin bars and six company groups answer different questions. Exclude the interim period from annual compound growth. |
| R19 · peer_multiples · wide | [William Blair, DSG, image 21](https://www.sec.gov/Archives/edgar/data/703604/000119312526377697/d75849dex99cviii.htm) | Keep peer order across periods. Exclude the target from the median and preserve which estimates support each price. |

These are visual observations from raster pages. Type guidance describes relative emphasis. Native point sizes are unknown. Crossing 16 roles and five canvases through the lookup function produced 19 single matches and 61 empty results. This verifies retrieval only. Generation defaults are unchanged.
