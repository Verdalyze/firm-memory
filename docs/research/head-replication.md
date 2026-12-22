# Can a reader trace the right price and the right input?

Exploratory replication, 22 December 2026. On four valuation summaries, choosing another price line already on the page changed **15 of 28** answers to “Does this range include the offer?” In the Baldwin book, the wrong price still produces two hits. Both are different rows. A review that only counts bars or checks for missing numbers would miss this failure.

## Matched pages

We extended [the original count](visual-depth-and-type.md) with five other transaction families from 2026 filings. After excluding the original accessions, we screened archived titles and deliberately chose books covering all four roles. Image numbers below follow filing order, including covers. Filing year can differ from presentation year. All 20 hashes were distinct and absent from the earlier 48. This is development data, potentially seen elsewhere in the project.

Two OpenAI researchers separately coded structure and type on the same 20 images. I inspected all 20 and independently checked the summary endpoints and marked inputs. The first pass exposed a classification error. PJT supplies betas on the selected page, so only four pages show a final weighted average cost of capital (WACC). We retained the input page and excluded it from output comparisons. We then traced range membership and marked inputs. No new slides, preference votes or blind scores.

| Filed book | Summary / peers / transactions / WACC | Offer per share | Ranges containing offer | After removing explicit reference-only rows | Changed answers with alternate line |
|---|---|---:|---:|---:|---:|
| [Bowhead · KBW](https://www.sec.gov/Archives/edgar/data/2002473/000114036126034886/ny20080231x2_ex-c12.htm) | 13 / 15 / 18 / 28 | $34.00 | 4/6 | 4/6 | No second line |
| [Baldwin · PWP](https://www.sec.gov/Archives/edgar/data/1781755/000114036126039675/ny20082659x2_ex99-c6.htm) | 10 / 18 / 17 / 12 | $32.50 | 2/8 | 1/6 | 4/8 at $17.33 |
| [Clearwater · PJT](https://www.sec.gov/Archives/edgar/data/1866368/000119312526067535/d95008dex99cii.htm) | 5 / 24 / 25 / 31 | $24.55 | 7/8 | 3/4 | 5/8 at $16.69 |
| [Mister Car Wash · BofA](https://www.sec.gov/Archives/edgar/data/1853513/000119312526142359/d847314dex99c6.htm) | 13 / 14 / 16 / 19 | $7.00 | 4/5 | 2/3 | 3/5 at $4.79 |
| [Utz · Citi](https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxxv.htm) | 11 / 18 / 19 / 15 | $14.25 | 3/7 | 1/4 | 3/7 at $7.21 |

Use the printed interval inclusive of endpoints. For the deliberate substitution, select the unaffected price where shown, otherwise current price. Hold all ranges fixed. The equal-book mean share of changed answers was 53.8% across four eligible books. This measures exposure to a wrong label, not observed reader error. In Baldwin, the transaction price hits discounted cash flow and analyst targets. The unaffected price hits 2027 EBITDA comparables and the 52-week trading range instead.

Across five books the mean fraction containing the offer was 60.4% before and 50.0% after excluding rows explicitly marked “For Reference Only.” All 14 misses had the offer above the high endpoint. Retain the scope marker and the displayed range together. In BofA the analyst input range of $5.25–$11.00 becomes $4.65–$9.80 after discounting. Using the raw inputs would silently change the comparison basis.

## Where structure and emphasis carry meaning

Each summary compares five to eight ranges against one to three labelled prices. Peer and transaction exhibits each split into three tables and two chart pages. Only Citi charted both. A single shared range chart may support more decisions than several separate panels.

The WACC pages have 3, 2, 1, 1 and 3 schedules in table order. In two of four completed calculations, pairs of dashed boxes identify which inputs to carry across schedules.

- KBW links the selected subgroup median unlevered beta of 0.62 and the eighth-decile size premium of 0.77% to the calculation. Other cells also contain those digits. The red circle highlights cost of equity at 9.5%. The final WACC is **9.0%**.
- Citi carries the subject company's 7.8% long-term yield and 0.61 unlevered asset beta into its calculation. The peer medians are 6.6% and 0.45. PWP shows two schedules without equivalent paired marks. BofA gives sources beside one schedule.

All 20 main headings appear upright and in title case. Apparent weight stayed constant within each book, heavier in KBW and PWP and lighter in the other three. PJT wraps its peer heading across three lines and sets the metric separately in blue italic. PWP uses capitals inside the WACC exhibit. A single rule for every heading level would lose both distinctions.

Tesseract PSM 11 at confidence 70 or higher recovered at least eight numeric tokens with tops between 20% and 89% of page height on 17 pages. At 1,280 pixels of normalized width, median numeric word-box heights for summary versus WACC were 13.96 vs 9.89 for KBW, 10.08 vs 9.31 for PWP and 10.67 vs 8.53 for Citi. BofA lacked sufficient tokens on all three detail pages. The direction therefore holds in three or four of four output pairs. PJT's input-only comparison was 10.67 vs 9.60. Resolution, glyph mix and omissions affect these measurements. They cannot establish font sizes or readability thresholds.

## Next test and local replay

On new books, give reviewers intact and label-swapped versions in randomized order. Score exact method, period, price line and reference status together. Include a same-number distractor for linked inputs and a highlighted intermediate result. Record false alarms on intact pages. Preserve existing defaults pending evidence from that test. See the [prior methods review](visual-type-literature.md) for related reading tasks.

Local evidence stays under ignored `corpus/research/head-replication/`. From the repository root run `python corpus/research/head-replication/verify.py` against the saved sample. It checks the hashes and repeats the interval and alternate-price calculations in cents. Compare with `depth/ranges.csv` and `depth/structure.csv`. For typography run `uv run --offline --no-project --with pillow python corpus/research/head-replication/type/read.py` from the root, then `python calc.py` from the type directory. Existing TSV files are reused. The source table above fixes the sample if the archive grows.

## Follow-up challenge on the same pages

Both reviewers independently applied the same shortcuts and agreed on every selection. Taking the leftmost vertical price line or topmost horizontal line found the offer on **2/5** summaries. KBW had only one line and BofA placed the offer at the top. The other choices were Baldwin’s $17.33 and Clearwater’s $16.69 unaffected prices and Utz’s $7.21 current price. Taking the highest labelled guide succeeded on **5/5**. This sample has no case where a competing guide exceeds the offer. Seek one before trusting that shortcut.

On completed WACC calculations, taking the first individually circled or dashed-box percentage from the top of the calculation panel yielded **0/2 correct and two abstentions**. It selected KBW’s 0.77% size premium and Citi’s 7.8% yield. Neither PWP nor BofA had a qualifying outline. Taking the largest percentage in the same panel, excluding adjacent grids and prose, missed all four outputs. It picked tax rates of 21% and 26%, then leverage ratios of 28.9% and 81.8%, respectively for KBW, PWP, BofA and Citi. These are deliberate failures tested after viewing the sources. The reviewers knew the answers. Treat them as checks on the rules, without inferring how often readers make these mistakes.
