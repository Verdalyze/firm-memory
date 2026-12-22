# DT sample registration: exhibit depth (A) and typography by role (B)

Registered 2026-12-22, before any page was coded. No page in this sample has been counted, measured or read for either investigation. Rules below are frozen: later changes go in a dated amendment at the end and never edit this text. Results are appended and negatives reported.

Data live outside the repo at `firm-memory-dt/` (sibling of the repo): `pdf/` (original exhibit HTML, slide images, and one assembled PDF per book), `pages/` (64 rendered PNGs), `sample.json` (one row per page plus frame, seed and reviewer subsample), `raw/` (EDGAR indexes, candidate lists and the five scripts that produced the sample). `sample.json` sha256 at registration: `2e4d003de14d3859053113badf0ffab879f2f91c2a2198d41a02a457d01cfe1d`.

## 1. Sample frame

- **Source.** Financial-adviser board and special-committee books filed on SEC EDGAR as Schedule 13E-3 exhibits (`EX-99.(c)…` / `EX-16.(c)…`). These were found from the EDGAR quarterly `form.idx` and each filing index, using the repo's `firm_memory.edgar` and `harvest` helpers. EDGAR full-text search (efts) was used as a cross-check. User-Agent `firm-memory-research admin@example.com`, at most 4 requests per second.
- **Excluded up front.** Every accession already in `corpus/edgar` (58 accessions, filed 2025-06-05 to 2026-12-14). These were excluded so that no page here has been seen by earlier work.
- **Advisers.** Only advisers on the 30-firm roster in `docs/research/reference-firms.md`. An exhibit credited to two or more advisers is excluded, because typography and depth cannot be assigned to one house. An exhibit whose adviser is off the roster is excluded.

### What the 2026 frame actually held (deviation)

The brief asked for books filed in 2026, preferably July to December. Outside the corpus, the full 2026 Schedule 13E-3 population (153 accessions) holds only four `(c)` exhibits. Every other 2026 13E-3 accession with a `(c)` exhibit is already in the corpus. The efts check found no additional 2026 filings, and the other 2026 `(c)` exhibits it returned are SC TO-I fund tender offers that are not banker books. The four are:

| Accession | Exhibit | Adviser | Status |
|---|---|---|---|
| 0001104659-26-139701 | (c)(vii), (c)(viii) | Centerview | eligible (one taken, see rules) |
| 0001104659-26-139701 | (c)(xxv) | Moelis | eligible |
| 0001140361-26-049005 | (c)(14) | Chartwell | off roster, excluded |

Because 2026 alone could not meet the targets of 8 to 10 books, at least 6 advisers and at least 2 mid-market advisers, the frame was extended backwards in fixed tiers. Tier 1 was 2026. Tier 2 was 2025 Q1 and Q2, which the corpus does not cover. Tier 3 was 2024 Q3 and Q4. Tier 2 had 10 accessions with `(c)` exhibits and tier 3 had 30. The result is two books filed in 2026, five in the first half of 2025 and one in December 2024. Investigation reports must state that the sample is mostly early-2025 work and not late-2026.

### Book selection rule (deterministic)

1. Walk the frame newest filing first, across tiers in order.
2. For each (adviser, deal) pair, take the sole-credited exhibit with the latest presentation date in that accession. This is usually the fairness-meeting book. Take at most one book per (adviser, deal) pair.
3. First pass: at most one book per adviser. Stop when there are at least 8 books, at least 6 advisers and at least 2 mid-market advisers (Houlihan Lokey, Lincoln, William Blair, Piper Sandler, Raymond James, Stifel/KBW). A second pass, with at most 2 books per adviser, would run only if the first pass ended below 8 books. It did not run.

The first pass stopped at 8 books from 8 advisers, 2 of them mid-market. Joint-credit exhibits skipped along the way:

- AspenTech 0001140361-25-005856 (c)(6), Qatalyst and Citi
- AspenTech (c)(3), (c)(7) and (c)(8) in 0001140361-25-003656

Off-roster advisers skipped: Kroll/Duff & Phelps (Dada Nexus), Solomon (VOXX), Leerink (Surgery Partners), Chartwell (Penske).

### Books and sampled pages

Page numbers are 1-based positions of the slide image in the exhibit. Strata: VG = valuation graphic, NT = numeric table, OP = operating/process/overview.

| Adviser | Target | Accession | Exhibit | Filed | VG pages | NT pages | OP pages |
|---|---|---|---|---|---|---|---|
| Centerview Partners | Surgery Partners | 0001104659-26-139701 | EX-16.(C)(VIII) | 2026-12-21 | 7,9,10 | 4,6,28 | 5,23 |
| Moelis | Surgery Partners | 0001104659-26-139701 | EX-16.(C)(XXV) | 2026-12-21 | 10,13,15 | 6,31,32 | 36,38 |
| Morgan Stanley | Walgreens Boots Alliance | 0001193125-25-079623 | EX-99.(C)(15) | 2025-04-14 | 13,31,32 | 8,33,34 | 3,7 |
| PJT Partners | Vacasa | 0001140361-25-009909 | EX-99.(C)(X) | 2025-03-21 | 8,15 | 6,16,20,22 | 5,13 |
| Qatalyst Partners | Aspen Technology | 0001140361-25-003656 | EX-99.(C)(9) | 2025-02-10 | 3,6,11 | 2,19,20 | 9,15 |
| Citi | Aspen Technology | 0001140361-25-003656 | EX-99.(C)(10) | 2025-02-10 | 4,7,10 | 3,8,11 | 5,6 |
| Lincoln International (mid) | NeueHealth | 0001140361-25-002799 | EX-99.(C)(6) | 2025-02-03 | 7,22 | 16,19,23,25 | 20,21 |
| Houlihan Lokey (mid) | Superior Energy Services | 0001193125-24-279926 | EX-99.C(III) | 2024-12-17 | 6,8 | 9,12,16,17 | 5,21 |

**Totals.** 8 books, 8 advisers, 231 pages in the books, 64 sampled: 21 VG, 27 NT and 16 OP.

**Native vs raster.** All 8 books are raster: one JPEG per slide inside the EDGAR HTML, and no filing carried a PDF. None is native. Five books (PJT, Qatalyst, Citi, Lincoln, Houlihan Lokey) also carry the slide text as hidden, unpositioned 1 pt white HTML text. This is recorded as `hidden_html_text`. It is not a positioned text layer and gives no font sizes.

## 2. Page selection rules

**Eligibility.** Every page of a book was assigned to exactly one of the following, from full-book thumbnails, before any coding. The assignment is stored in `raw/sample.py`.

- **Excluded.**
  - Cover (including a back cover with only a logo)
  - Disclaimer
  - Table of contents or agenda
  - Section divider (a title with at most 10 words of body)
  - Glossary or boilerplate appendix
  - Redacted: confidential-treatment black boxes covering 20% or more of the content area by eye. This applied only to Centerview, where 13 pages were excluded. The 20% cutoff was set after seeing that book's thumbnails and is recorded as such.
- **Valuation graphic (VG).** The largest display on the page is a chart whose quantity is a valuation measure: implied price or value, multiple, premium, price target, or share price or multiple history. Football fields, DCF or present-value charts, comps and precedent multiple charts, and premium charts all count.
- **Numeric table (NT).** The largest display is a table of numbers: comps, precedents, sensitivities, cap tables, DCF builds, WACC, or offer-price analyses.
- **Operating/process/overview (OP).** Text panels and diagrams, transaction summaries, process timelines, and charts of operating quantities such as revenue, EBITDA, margins, projections or benchmarking.
- **Ties.** When a page mixes types, the display with the largest area decides.

**Excluded pages per book** (cover/disclaimer/TOC/divider/redacted): Centerview 1/0/1/1/13; Moelis 1/1/0/4/0; Morgan Stanley 1/1/0/3/0; PJT 1/1/1/4/0; Qatalyst 1/1/0/5/0; Citi 1/1/0/0/0; Lincoln 1/2/1/3/0; Houlihan Lokey 2/2/1/6/0.

**Draw.**

- Quota per book is 3 VG, 3 NT and 2 OP, for at most 8 pages.
- If a stratum is short, its unused slots go one at a time to the stratum with the most remaining eligible pages. Ties are broken VG, then NT, then OP.
- Pages within each stratum are drawn with `random.Random(f"20261222|{accession}|{exhibit}|{stratum}").sample(sorted(pages), k)`.
- **Seed: 20261222.**

**Rendering.**

- Each slide JPEG is wrapped as a PDF page 11 in wide, at native pixels divided by 11 dpi (sips), and the pages are joined into `pdf/<accession>-<exhibit>.pdf` (pdfunite).
- Sampled pages are rendered with `pdftoppm -r 200`, giving 2200 px wide PNGs at `pages/<accession>-<exhibit>-pNN.png`.
- Because the sources are raster, this is a resample of the source JPEG. Source widths run from 820 px (Houlihan Lokey) to 6600 px (PJT) and are recorded per page as `source_px_width`. Analyses must report effects by source resolution where it could matter, especially for B.
- Originals (exhibit HTML and JPEGs) are kept for OCR diagnosis.

## 3. Counting rules, investigation A (exhibit depth)

These rules are fixed before coding. One coder codes all 64 pages. A blind reviewer re-codes a subsample (section 5).

**Content area.** The page minus the running header band (logo, confidentiality line, section tab), the title block (title and subtitle), and the footer band (source line, notes, page number, firm footer). Areas are axis-aligned bounding boxes measured in pixels on the 2200 px PNG.

**Exhibit.** A visually bounded display that answers one analytical question. Bounded means a rule, box, fill, header bar or whitespace gutter at least 2 times the body line height separates it from neighbours. Types:

- **graph:** chart with axes, bars, lines, ranges or pie
- **table:** a grid of at least 2 rows by 2 columns of values with row or column labels
- **text panel:** bullets or prose under its own heading or label bar
- **diagram:** boxes or arrows showing structure, flow or a timeline without a quantitative axis

A heading-less text block that only annotates a neighbouring exhibit belongs to that exhibit and is not counted separately.

**Distinct analytical questions.** State each exhibit's question as "What is X across Y?", for example "What is TEV/EBITDA across the peers?" Two adjacent displays are one exhibit if they answer the same question for the same entities and one only re-expresses the other: a chart plus its data table, or the same values as bars and as labels. They are two exhibits if the metric, the entity set or the time basis differs, for example a CY24 multiple panel next to a CY25 multiple panel. Small multiples of the same metric across different entities form one exhibit. Small multiples of different metrics are one exhibit per metric. Count per page: the number of exhibits, the number of distinct questions, and the type of each exhibit.

**Per exhibit, record:**

- **Meaningful comparisons.** The number of distinct pairwise or ordinal judgements the display is built to support: one per comparison series against a reference (e.g. "current vs. offer"), plus one per ranked set (bars sorted by value = 1). Count at most 1 for "all bars against each other" in an unsorted bar set.
- **Series.** The number of distinct data series. In a graph, each legend entry or colour-coded set. In a table, each numeric column (row headers excluded).
- **Secondary lookups.** The number of values the reader must take from somewhere else on the page, or outside the exhibit, to interpret this one: a footnote target, a legend away from the data, a value in another exhibit referred to by text or marker. Each distinct cross-referenced value or legend counts 1.
- **Benchmarks and reference lines.** The number of lines, bands, markers or highlighted rows that encode a reference value: offer price, median, current price, percentile band.
- **Qualifications.** The number of footnote markers (superscripts or symbols) inside the exhibit, plus the number of in-exhibit caveat texts ("For reference only", "Illustrative", "Preliminary", or a dashed "not relied upon" box).
- **Area.** The bounding box area as a share of the content area.

**Primary exhibit.** The one exhibit whose bounding box covers at least 60% of the content area.

**Hypothesis A1: "a bank page has one primary exhibit."** A page is a counterexample if any of these hold:

- (a) No exhibit reaches 60% of the content area.
- (b) Two or more exhibits each reach at least 30% and answer different questions.
- (c) The 60% exhibit exists but at least one other exhibit answering a different question covers at least 25% of the content area.

Report the counterexample rate overall, by stratum and by adviser, with an exact binomial 95% confidence interval. A1 is called supported if the counterexample rate is below 20% with the upper confidence bound below 35%. It is called rejected if the rate is at or above 35%. Anything else is inconclusive.

## 4. Counting rules, investigation B (typography by role)

**Roles.**

- **Title:** the largest heading in the title block.
- **Subtitle / secondary label:** the subtitle line, panel header bars, axis titles, and table group headers above the column header row.
- **Chart text:** data labels, axis tick labels and legend inside a graph.
- **Table body:** non-total data cells and row labels.
- **Table header:** the column header row or rows directly above the body.
- **Subtotal / total rows:** rows labelled total, subtotal, mean, median, percentile, implied value, or set apart by a rule or fill.
- **Notes / footnotes:** numbered or symbol-keyed notes.
- **Source line:** the "Source:" text.

Code one instance per role per page: the first in reading order, top-left to bottom-right. Leave a role blank if it is absent.

**Measures per instance.**

- **Case:** upper, title or sentence (mixed or other if none applies).
- **Slant:** upright or italic.
- **Weight:** regular or bold, judged against the page's table-body weight. Code 3 levels only (light, regular, bold) when the difference is unmistakable.
- **Point size.** For native PDFs this would come from `pdftotext -bbox` and `pdffonts`. **All books here are raster, so no native point sizes exist.** The estimate used instead is cap height in px at 1600 px width × (792 pt / 1600 px) / 0.70. It is reported only as an estimate, with the 0.70 cap-height ratio stated.
- **Visible cap height and digit height** in px. Measure on the page resampled to exactly 1600 px wide (`sips --resampleWidth 1600` from the 2200 px PNG). Cap height is the median pixel height of the flat-topped capitals H, E, T, I, L or F in the instance. Digit height is the median height of lining figures 0–9 (not 4 or 7 alone if others exist). Measure as an ink bounding box with dark pixels at grey value 128 or below. Use the integer median of up to 5 glyphs. Write "n/a" if no qualifying glyph exists.
- **Colour:** dark/neutral or accent (record hex if easy). This is descriptive only.

**Downscaled lookup test.** For each NT page, and each VG page with value labels, register N = 6 values before any downscaled view is opened:

- 3 emphasized cells (bold, filled, boxed, total row, or coloured differently from body) and 3 non-emphasized body cells.
- Choose them with `random.Random(f"20261222|lookup|{page_id}")` from the full list of numeric cells in each class, read on the 2200 px original. For the five books with hidden HTML text, check the values against that text.
- A page with no emphasized cell, or fewer than 3 cells in a class, uses what it has. It is reported with that n.

Then resample the page to 480 px wide and give it with the row and column labels of each registered cell to a reader who has not seen the original. The primary reader is a fresh model session. Tesseract OCR on the 480 px image is a secondary, mechanical reader. Score exact string match (digits, sign and decimal point, ignoring "$", "x" and "%"). Compare emphasized and non-emphasized accuracy with a paired test by page (McNemar on cell pairs within page, plus a page-level sign test). Report a negative or null result as found. Use the 2200 px and original JPEG files only to diagnose OCR or reader failures, never to rescore.

## 5. Reviewer rule

A separate reviewer who has not seen the primary coding re-codes a random 25% subsample: 16 of the 64 pages, drawn once now with `random.Random("20261222|reviewer").sample(page_ids, 16)` and stored in `sample.json` as `reviewer_subsample`. The draw holds 6 VG, 5 NT and 5 OP pages. The reviewer receives these rules and the PNGs only.

Agreement is reported per measure:

- **Counts** (exhibits, questions, comparisons, series, lookups, benchmarks, qualifications): exact agreement rate, plus Cohen's or Fleiss' kappa where categories allow.
- **Ordinal and pixel measures** (weight levels, cap and digit height in px): agreement within ±1.
- **Categorical measures** (exhibit type, case, slant, primary-exhibit yes/no, A1 counterexample yes/no): exact agreement and kappa.

Disagreements are reported, not resolved into the primary data. Any measure with exact agreement below 70% (counts) or within-1 agreement below 80% (ordinal) is flagged as unreliable in the results.

## 6. Known limits at registration

- 6 of 8 books predate 2026, and the two 2026 books come from one deal.
- Every book is raster, so B has no native point sizes, and source resolution varies about eightfold.
- Strata come from one coder's thumbnail judgement. VG has only 2 eligible pages in three books.
- The Centerview book lost 13 of 31 pages to redaction.
- Coverage is Moelis, Centerview, Morgan Stanley, PJT, Qatalyst, Citi, Lincoln and Houlihan Lokey. No Goldman Sachs, JPMorgan, BofA, Evercore or Lazard book was available outside the corpus in the frame.
