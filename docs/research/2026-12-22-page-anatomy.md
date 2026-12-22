# Page anatomy: real set-R pages vs generated candidates (2026-12-22)

Question: where exactly are the generated pages "far away" from real bank pages?

Method: the codebook (`docs/research/protocols/page-anatomy-codebook.md`, 26 items, frozen and
committed before any page was coded) was applied by eye to 98 page images:

- 35 real set-R pages (`corpus/bench/set-r.txt`)
- 35 Claude Sonnet HTML candidates (`runs/claude-sonnet-5-5-xbank-v3b-20261221235209`)
- 28 GPT native candidates (`h25-chatgpt/.../gpt-6.1-sol-xbank-v3b-native-20261221180321`; 7 tasks
  have no render: 5 football fields, 1 comps, 1 DCF)

Records: `corpus/research/anatomy/coding.jsonl` (gitignored). Tables:
`python scripts/page_anatomy.py corpus/research/anatomy/coding.jsonl`. GPT comparisons use the
28 real pages that have a GPT render ("real subset"), so the slide-type mix matches.

## 1. Headline

The distance is mostly analytical depth, not chrome. On the pages where the gap is largest
(DCF, football field), real pages show the working numbers behind the range: the year-by-year
cash-flow build, the sensitivity grids, and a strip of implied EV, multiples and premiums per
row. The candidates show the range and replace the working with prose tables of methods and
assumptions. Real pages carry a median of 70 numbers. Claude pages carry 45 and GPT pages 25.
On DCF pages the medians are 245 (real), 20 (Claude) and 12 (GPT).

Much of this is input-bound. The task `facts` are proxy-statement excerpts of the fairness-opinion
summary, and they do not contain the projection tables. GPT prints `n.a.` in place of the missing
values (16 of 28 pages have visible `n.a.` cells; on 11 of those whole tables or grids are `n.a.`).
Claude drops the table and writes methodology prose instead. Better rendering cannot close
this gap. The generator has to be fed the "Certain Financial Projections" section of the proxy
and peer and deal metrics.

## 2. Prevalence per element (share of pages)

| element | real (35) | Claude (35) | real subset (28) | GPT (28) |
|---|---|---|---|---|
| chart present | 40% | 66% | 32% | 25% |
| implied-output strip | 54% | 54% | 46% | 25% |
| methodology/assumption column | 31% | **83%** | 21% | **68%** |
| sensitivity grid | 20% | 0% | 25% | 11% (all empty `n.a.`) |
| grouped (spanning) headers | 54% | 20% | 57% | 0% |
| summary rows (mean/median) | 23% | 34% | 29% | 46% |
| letter/number badges, section tracker | 29% | 0% | 29% | 0% |
| callouts (boxed/arrowed values) | 23% | 3% | 18% | 0% |
| reference lines on chart | 37% | 60% | 29% | 21% |
| alternative/dashed ranges | 11% | 0% | 11% | 0% |
| point markers (diamonds, ticks) | 14% | 6% | 7% | 0% |
| bar-end value labels | 40% | 60% | 32% | 25% |
| subtitle | 63% | 100% | 64% | 100% |
| source line | 83% | 97% | 82% | 100% |
| 4+ footnotes | 60% | 71% | 61% | 82% |
| > 60 numbers on page | 51% | 23% | 54% | 7% |
| low whitespace (< 10% empty block) | 60% | 74% | 54% | 11% |
| multi-hue palette (3+ hues) | 29% | 0% | 18% | 0% |
| bank logo/name | 91% | 0% | 93% | 100% (fictitious firm) |

Density (median / mean): numbers 70/112 real vs 45/51 Claude vs 25/29 GPT; panels 3/2.7 vs
3/2.3 vs 1/1.6; table rows 6/10 vs 5/6 vs 9/8; footnotes 5/4.7 vs 4/4.6 vs 4/4.4; title
words 4/4.6 vs 3/3.2 vs 4/4.1. On the same task, the real page has on average 61 more numbers
than the Claude page and 83 more than the GPT page.
Footnote counts are at parity. The candidates do not lack notes. They lack numbers.

Layout mix: real pages are table-led (15 table, 11 chart+table, 4 table+text, 2 text, 2 chart,
1 multi-chart). Claude favours chart+table (15) and puts a football-field bar on pages that have
none in the real deck: DCF, DDM, comps and premiums pages. GPT is table (21) or bare chart (7).

### By slide type (real | Claude | GPT; numbers median, share with implied strip / sensitivity / ref line)

| type | real | Claude | GPT |
|---|---|---|---|
| DCF (8/8/7) | 245 nums; impl 100%, sens 88%, ref 0% | 20; 25%, 0%, 75% | 12; 14%, 43% empty, 0% |
| football field (11/11/6) | 60; impl 55%, ref 100% | 45; 18%, 91% | 30; 0%, 83% |
| precedents (8/8/8) | 68; impl 12% | 68; 100% | 45; 38% |
| trading comps (5/5/4) | 55; impl 60% | 45; 100% | 28; 50% |

Precedents and comps are the closest families. Claude's precedent tables match the real deal
lists row for row (tasks 7, 14, 17, 34). On those pages the candidates even add an "implied
value per share" block that the real page puts elsewhere.

## 3. Ten largest systematic differences

Score = |gap| x visibility (1-3, fixed in the script before ranking), with the gap averaged over
Claude and GPT. Branding is excluded because the candidates are unbranded by design.

| # | difference | real | Claude | GPT | kind | score |
|---|---|---|---|---|---|---|
| 1 | DCF page shows the year-by-year UFCF build (revenue to UFCF, >100 numbers) | 100% | 0% | 0% | content | 3.00 |
| 2 | DCF page has 3x3 to 5x5 sensitivity grids (price, implied multiple, TV % of EV) | 88% | 0% | 43% (`n.a.` only) | content | 2.17 |
| 3 | Number density > 60 per page | 51% | 23% | 7% | content+design | 1.12 |
| 4 | Football field has alternative ranges or point markers (broker diamonds, dashed "illustrative" boxes, VWAP marks) | 64% | 18% | 0% | content | 1.12 |
| 5 | Football field has an implied-output strip (implied EV, multiple or premium per row or axis) | 55% | 18% | 0% | content | 1.05 |
| 6 | Methodology/assumption tables standing in for numbers (candidates over-use them) | 31% | 83% | 68% | content (inverse) | 0.98 |
| 7 | Grouped two-level column headers | 54% | 20% | 0% | design | 0.91 |
| 8 | Precedent page as a bar chart with median lines and logos (GS, BofA) | 25% | 0% | 0% | content/design | 0.50 |
| 9 | Multi-hue palette that colour-codes methodology families | 29% | 0% | 0% | design | 0.46 |
| 10 | Callouts and badges (boxed offer value, A/B/C letters, section tracker) | 23% / 29% | 3% / 0% | 0% / 0% | design | 0.38 / 0.29 |

Close behind: GPT whitespace. 46% of GPT pages leave over a quarter of the content area empty,
against 11% of real pages. Each GPT page uses one template whatever the content, so a two-bar
football field fills the page and a six-row table leaves half of it blank.

### Content/analytical depth vs design

- Content (items 1, 2, 4, 5, 6, 8 and most of 3): missing comparisons and working. These are
  the DCF build and grids, implied multiples and premiums beside each range, broker-by-broker
  targets, the "with/without synergies" dashed ranges, peer-table breadth and the rationale
  bullets. Real KORE comps show 10 metric columns, Claude 2 and GPT 2. Real MS comps carry
  bullets on why 10.25x-11.25x was chosen. Most of this needs inputs the tasks do not supply
  today.
- Design (items 7, 9, 10 and the whitespace gap): two-level headers, colour coding of method
  families, letter badges tied to a summary page, boxed callouts, and density (real pages run
  xs-size text over 60% of the page with low whitespace). Claude matches density and whitespace
  well. GPT does not.
- Rendering defects (not a codebook item, noted while coding): 14 of 35 Claude pages have a
  visible defect. Ten have content that overflows into the notes or off the page (tasks 1, 3,
  11, 17, 19, 25, 26, 27, 28, 29), three have colliding labels (4, 10, 20), and one has agent
  chat text printed on the slide (32: "The file write didn't come back with a result..."). On
  task 28 the chart body is empty. No GPT page had a layout defect. A banker drops the whole
  deck on sight of any of these, so they outrank every gap above.

## 4. House styles a firm pack would need

All candidates share one navy-and-grey template whatever the bank. The real pages differ
sharply by bank:

- **Goldman Sachs**: blue square logo top-left and "INVESTMENT BANKING" top-right. Bold navy
  title with a "($ in millions...)" subtitle. Coloured A-D letter badges that recur on the detail
  pages. The football field has three columns (Methodology | bar | Comments bullets), with grey
  "For Reference" rows and a single dashed offer line. Each method has its own hue (navy, light
  blue, red, orange). Precedents are drawn as a bar chart with segment medians and logo rows.
- **Morgan Stanley**: wordmark top-left, numbered circle badges, blue subtitle, and a left
  rationale-bullets column next to the table. Pastel row shading. Hand-drawn red circles
  cross-reference other pages. A codename footer ("PROJECT BRUCE"). Football fields are the
  densest in the set (4 reference lines, dashed alternative boxes, diamonds, and an axis-aligned
  strip of premium, EV and multiples).
- **J.P. Morgan**: brown rule top-left and spaced "CONFIDENTIAL". Sentence-case title with an
  italic brown assumptions subtitle. Logo bottom-left above one run-on footnote paragraph with
  6-9 notes. Each method gets its own coloured column header. Dashed green "valuation driver"
  boxes. DCF pages run to about 500 numbers with 12 grids.
- **PJT**: large light title in a left column, navy table headers, deal tables in coloured
  sections (blue, green, grey quartiles), logos in rows, ">" bullets and rotated group labels.
- **Perella Weinberg**: purple palette, nested methodology label blocks, a separate "Metric"
  column, and grey "For Reference Only" rows. A "Source:/Note:" label column.
- **Citi**: blue rounded type and logo bottom-right. Assumption bullets with red caveats, implied
  firm value and multiple columns, and peer logos above bar charts.
- **Centerview**: Gill-Sans-like type, light-blue boxed method and assumption cells, and a
  bracketed "For Reference Only".
- **Solomon**: purple upper-case titles in a geometric sans. Lettered notes cite management's
  file names.
- **William Blair**: navy corner wedge, a "Confidential" tab and a codename footer. Text-heavy
  methodology pages.
- **KBW**: coloured label boxes that carry the multiple range and metric, and a boxed
  consideration callout.
- **Rothschild (KORE)**: serif title, a section tracker bar with a circled letter, a "STRICTLY
  CONFIDENTIAL" box and two-tier references. **Marshall & Stevens (FONAR)**: Excel-style exhibits
  with an "Exhibit N" header block. These are valuation-firm conventions, not bank ones.

A firm pack therefore needs more than colours and logo. It needs the column grammar of the
football field (which side-columns exist), the badge system, the reference-row treatment,
where the notes sit and how they are formatted, and title/subtitle conventions.

## 5. What a banker would change first (five pages)

- **Task 2 (GS DCF)**. Claude shows an assumption table plus two bars. GPT shows three tables
  that are all `n.a.`. The banker would put the 10-year UFCF build and the three WACC x PGR
  grids on the page; that is the whole content of the real page. Without the projections in
  the inputs the page should not be generated as a DCF page.
- **Task 8 (MS football field)**. Claude's chart is clean and correct. First change: add the
  strip below the axis (premium to unaffected and adjusted, equity value, aggregate value,
  LTM and 2025 multiples at each price tick). Then the dashed alternative boxes for the
  consensus and adjusted cases. GPT also drops the offer and unaffected lines.
- **Task 29 (BofA precedents)**. The real page is a bar chart of EV/EBITDA per deal with logo
  rows and a takeaway banner ("private car wash terms not public"). Claude made a table with
  bullets, and its implied-value row overprints the source note. First change: fix the
  overflow. Second: chart the multiples.
- **Task 32 (Citi comps)**. Claude's page prints the agent's own chat text in the top-left
  corner. Remove it. Then show the CY26 and CY27 charts with the target bar and the peer firm
  values, as the real page does.
- **Task 10 (KORE comps)**. Both candidates show 2 multiple columns. The real page shows share
  price, % of 52-week high, market cap, EV, EV/EBITDA, growth and margin for two years, with the
  target in two cases (standalone and consensus). First change: widen the peer table to the
  standard comps grid. The narrow table reads as a summary, not an analysis.

## 6. Limits

- Single coder. The coder is from the same model family as the Claude candidate generator, so
  family bias is possible. Coding was not blind: each candidate was seen next to its sibling
  and after the real page. Codex will code a subset independently from the codebook for
  agreement.
- Hard items, flagged per record in `hard`: implied strip vs method column (4), grouped
  headers on one-line headers (3), sensitivity grid when the cells are `n.a.` (3, coded present),
  layout, alternative ranges, number counts above 100 (2 each). `numbers` above 30 is an
  estimate to the nearest 10. `panels` and `whitespace` are coarse.
- The `slide_type` labels are imperfect. Task 19 is labelled "precedent transactions" but is a
  one-number premiums summary. Tasks 13 (KBW DDM) and 33 (William Blair summary) are text-only,
  so the candidates are richer than the real page there.
- The GPT set misses 7 tasks, including 5 of 11 football fields, so the GPT football-field figures
  rest on 6 pages.
- Branding is not compared: the candidates use no bank identity on purpose.
- Prevalence is page-level and unweighted. A small n per bank (1-3 pages) means the house-style
  notes are descriptive, not statistical.
