# Evidence chains and annotation in 2026 deal books · 23 Dec 2026

Protocol: `docs/research/protocols/AN-evidence-annotation.md` (committed before any page was coded). Scripts: `scripts/an_sample.py`, `scripts/an_variants.py`, `scripts/an_analyse.py`. Data, coded pages, renders, reader answers and scores stay outside the repo in `<workspace>/firm-memory-ann/` (`sample.csv` SHA-256 9f200282…689c01; Arm B `truth.json` fc6b418b…8b47 and `charts.json` 3d3fab58…b6b4, both frozen before any reader ran). No Codex labels or results were read.

**Short answer.** Real 2026 adviser books almost never contain a complete evidence chain, and they almost never state the condition their implied decision depends on. In the reader test, a one-sentence conditional explanation beside the chart was the only annotation that transferred that condition: 8 of 12 reads, against 1 of 12 for an event label and 3 of 12 for a plain chart. Event labels did the other job: they pointed readers to the exception. Labelling every value bought nothing measurable. So the generator should add, per chart page, one conditional sentence in the body and one or two point labels on the exception. Fewer data labels, not more.

## Data

Twelve 2026 books, twelve advisers, one book each, from the local EDGAR cache. Dev: Goldman Sachs, Moelis, Centerview, Rothschild & Co, Barclays, Jefferies. Held-out: Houlihan Lokey, Morgan Stanley, PJT Partners, KBW, Perella Weinberg, William Blair. The split keeps deals disjoint. Six internal pages per book, one per equal-width position stratum, seed 20261223: 72 pages, 56 analytical, 16 non-analytical (dividers, contents, disclaimers, credentials), kept and coded as drawn.

Analytical questions (pass 1, coded before annotations): financial projections 12, trading comparables 11, valuation summary 9, market / share price 8, precedent transactions 4, sensitivity 4, process / bids 2, situation 2, ownership / pro forma 2, terms 2. Page types among analytical pages: 23 chart, 25 table, 7 text, 1 other.

Coding: four Claude coder instances, three books each, page image plus the filer's hidden text layer, frozen codebook. The author double-coded 12 dev pages (two per book). Complete-chain counts agreed 12/12, but uninformatively: every one was 0. Partial-chain counts agreed 10/12 and question codes 10/12 (tax-asset page: valuation vs projections; exchange-ratio page: valuation vs terms). Tokens are whitespace words of the hidden text layer. Two books (Perella, parts of Centerview) have empty text layers, so their counts read low. Coders quoted from the images.

## Arm A: evidence chains vs tokens

| split | page type | pages | mean tokens | complete chains | partial chains | chains per 100 tokens |
|---|---|---|---|---|---|---|
| dev | chart | 14 | 184 | 1 | 8 | 0.35 |
| dev | table | 10 | 242 | 0 | 4 | 0.17 |
| dev | text | 4 | 372 | 0 | 0 | 0.00 |
| held-out | chart | 9 | 172 | 0 | 2 | 0.13 |
| held-out | table | 15 | 263 | 0 | 1 | 0.03 |
| held-out | text | 3 | 78 | 0 | 3 | 1.29 |
| all | chart | 23 | 179 | 1 | 10 | 0.27 |
| all | table | 25 | 255 | 0 | 5 | 0.08 |
| all | text | 7 | 246 | 0 | 3 | 0.17 |

- **Complete chains: 1 in 56 analytical pages.** It is a quoted sell-side analyst sentence on a Moelis research-perspectives page ("We think the higher multiple is warranted [claim] … 16.0x P/E [number] … above the 6x–13x range since 2000 [comparator] … given PAG's operational track record [explanation] … as we expect the stock will be a first mover [condition]"). The adviser's own analysis supplies none.
- Only 9 of 56 analytical pages carry even a partial chain (claim + number + comparator). Titles are descriptive ("Selected Companies Analysis"), so most pages have no claim at all.
- **Tokens do not predict chains.** Spearman(tokens, complete + partial) is 0.44 on dev (book bootstrap 0.19 to 0.52) and −0.29 on held-out (−0.55 to −0.08); pooled 0.08 (−0.24 to 0.35). The pre-registered criterion (held-out below 0.3) is met. Text-heavy pages are not richer in chains: 0 complete across 7 text pages averaging 246 words. Chart pages are slightly denser per token than tables, but all rates are near zero.
- **What the chart pages carry** (23 pages, per page): 18.0 value labels, 1.0 reference-line labels, 0.7 event labels, 0.3 callouts, 2.0 footnote markers on plotted elements. Only 3 pages have any callout and 4 any event label. Bank charts annotate values, not meaning.

## Arm A: condition-reversal tests

On 49 of 56 analytical pages the coder could state the decision the page implies for the committee. For 42 of them a condition that reverses it could be grounded in the same book: a second case, a date choice, a pro-forma adjustment, an excluded peer, a sensitivity row. How the page treats that condition:

| | explicit on page | footnote only | in the data only | absent | explicit share (Wilson 95%; book bootstrap) |
|---|---|---|---|---|---|
| dev (24) | 3 | 4 | 13 | 4 | 12% (4–31%; 0–28%) |
| held-out (18) | 0 | 1 | 12 | 5 | 0% (0–18%; 0–0%) |
| all (42) | 3 | 5 | 25 | 9 | **7% (2–19%; 0–18%)** |

The three explicit cases are:
- a quoted analyst view (the offer is a 3.2% discount to the current price);
- Moelis's note on why precedents sit at the bottom of the reference range;
- Rothschild's outcome table, which states that a deal opposed by the insider bloc fails if the bloc defeats the vote.

Typical "data only" cases:
- **Management vs consensus:** the plan sits below consensus through 2026E and level by 2027E, so it is conservative only if value rests on the near-term years (Goldman p12).
- **Company vs peers:** the Company trades at a discount to peers for stated structural reasons (control holder, leverage; Barclays p6).
- **Pre-leak vs current returns:** total shareholder return to the unaffected date, while the table beside it shows the post-leak return reversing the picture (Perella p3).

The bank page shows both numbers but never says that the conclusion depends on which one you use.

## Arm B: controlled annotation variants

Six charts were rebuilt from sampled pages with every number copied from the filing, company names removed, and title, subtitle, x labels, reference lines and source line identical across variants. Each was drawn as a native `line` panel by `render_pptx`/`render_charts` in the fictional house Kestrel Lane Advisory, then rendered by LibreOffice with the Homebrew fontconfig.

| chart | source page | decision question | keyed implication |
|---|---|---|---|
| C1 | Goldman p12 | Does management's revenue plan support value above the street? | depends: the 2026E step-up is delivered |
| C2 | Goldman p12 | Is management's EBITDA plan conservative vs consensus? | depends: only if value rests on years through 2026E |
| C3 | Barclays p6 | Judge the offer on the Company's own multiple? | depends: control holder and 4.1x leverage persist |
| C4 | Barclays p12 | Use CY'25E growth as run-rate? | does not support: includes acquisitions |
| C5 | Houlihan Lokey p34 | Does consensus support management's 2026E revenue? | does not support: about 6% gap |
| C6 | Perella p3 | Does share-price underperformance support selling now? | depends: pre-leak prices only |

The variants:
- **V0** plain;
- **V1** every value labelled; for C2 the labels were forced on, with white knockouts and the collision check off, so they sit on the other series;
- **V2a** one or two event/point labels (numbered badge plus key);
- **V2b** one conditional sentence in a side column.

Twelve blind readers (Claude Sonnet subagents) were arranged in a Latin square. Each saw six neutrally named PNGs, one variant per chart, with fixed questions, and each read every variant–chart cell three times. An audit of the readers' tool calls shows each opened only its own folder.

Recovery per variant (n = 18 reads each; Wilson 95% CI; chart-cluster bootstrap CI):

| variant | value | unit | period | scope | exception (±1 x, as registered) | exception (exact x) | implication |
|---|---|---|---|---|---|---|---|
| V0 plain | 18/18 | 18/18 | 18/18 | 18/18 | 13/18 (49–88%; 39–100%) | 10/18 (34–75%; 22–89%) | 9/18 (29–71%; 17–83%) |
| V1 all labels | 18/18 | 17/18 | 18/18 | 18/18 | 13/18 (49–88%; 39–94%) | 8/18 (25–66%; 11–83%) | 9/18 (29–71%; 17–83%) |
| V2a event label | 18/18 | 18/18 | 18/18 | 18/18 | **18/18** (82–100%) | **14/18** (55–91%; 44–100%) | 7/18 (20–61%; 6–72%) |
| V2b conditional text | 18/18 | 17/18 | 18/18 | 18/18 | **18/18** (82–100%) | 13/18 (49–88%; 39–100%) | **14/18** (55–91%; 56–94%) |

On the four "depends" charts, where the decision hinges on a condition, the implication was recovered as follows:

| variant | recovered | Wilson 95% |
|---|---|---|
| V0 plain | 3/12 | 9–53% |
| V1 all labels | 3/12 | 9–53% |
| V2a event label | **1/12** | 1–35% |
| V2b conditional text | **8/12** | 39–86% |

**Event label vs conditional text.** The two annotations do different jobs:
- **Event labels** fixed exceptions. On C4, readers identified CY'25E as the exception (it includes acquisitions) 0/6 times without annotation and 6/6 with either annotation. The label's reason was quoted back verbatim.
- **Event labels did not transfer conditions.** On C6 the label "6/17/26: last trading day before the leak" was read by every V2a reader, yet none (0/3) concluded that the sell case depends on pre-leak prices. Two of three V2b readers did. On C3 no V0–V2a reader named the control/leverage condition; one V2b reader did.
- **Conditional text did transfer them.** C1's "only if the 2026E step-up is delivered" was recovered 3/3 with the sentence and 0/9 without it.

**Where annotation was not needed.** On C2 the condition is visible in the shape of the data (below consensus, then level). V0 and V1 readers derived it on their own (6/6). Annotation earns its place when the condition lies outside the plotted numbers: a date choice, an ownership fact, or which year the value rests on.

**Footnotes do not carry conditions.** In every C6 variant the source line said that 6/17/26 is the last trading day before the leak, but no V0–V2a reader (0/9) used it.

**Every value labelled did nothing measurable.** Values were at ceiling in all variants, and V1 slightly lowered exact exception recovery (8 vs 10 of 18). The forced obscuring case (C2 V1) did not cost value recovery: the label asked about was not the covered one, so this test is weak. The stock renderer, with its collision check on, placed all C2 labels without covering a line.

### Every miss, with the reader's evidence

Full answers and evidence are in `armb/answers_flat.json`; scores are in `armb/scores.json`.

**Implication misses fall into three groups:**
- **Generic "depends", no keyed condition (21 reads):**
  - C1, V0–V2a: "whether management's higher revenue is credible and carries through to profit".
  - C3, V0–V2a: "whether the Company's persistent discount to peers is justified".
  - C6, V0–V2a: "on the offer price and premium and standalone prospects".
- **Bare "depends" with no condition (11 reads, all from three terse readers r02, r03, r06):** four of these fall in V2b (C2 r03, C3 r02 and r06, C6 r03), which caps V2b below 100%.
- **"Cannot tell" (1 read):** C3 V0 r03.
- Total: 33 implication misses out of 72 reads.

**Exception misses:**
- **C2 key (2025E, flat plan at the bottom of guidance):** all 12 readers named 2026E, the largest visible gap, including V2a readers who quoted the 2025E badge. The keyed exception was arguably the wrong one; under the registered ±1 rule all 12 still score as correct.
- **C1:** 2 "cannot tell" in V0 and 1 in V1. Two V1 readers named "2026E and 2027E".
- **C4:** in V0/V1, "no single point clearly departs" (6 reads).
- **C6:** V1 r09 named the 1-year return of −54%.

**Unit misses:** "Percent" without the measure (C6 V1 r05, C6 V2b r11).

**Value-question caveat.** V0 readers gave values to the unit with no labels ("about $5,722 million"; "about $1,183 million"), and one cited a "9.0x gridline" that does not exist. They opened no other files. Either they read very precisely or they recall these public filings. Either way the value question discriminates nothing here and should not be cited as evidence that labels are unnecessary.

## Rules for the generator

1. **One complete chain per analytical page, not more.** Title as claim, the number, the comparator, a short explanation, and the condition or action. The banks show this is not house style (1 in 56), so it is where autonomous decks can beat them. One chain keeps the page compact.
2. **One conditional sentence per chart page, in the body.** Put it in a side column or under the subtitle, never only in a footnote. Pattern: "X holds only if Y", 20–35 words, with the number and the comparator it rests on. Generate the condition from the facts that can reverse the implied decision:
   - a second case (management vs street);
   - an unaffected vs current date;
   - a pro-forma or one-off adjustment;
   - an excluded peer or precedent set;
   - the sensitivity row that crosses the offer;
   - a structural fact (control holder, leverage).
   If none exists, write no condition rather than invent one.
3. **One or two event/point labels per chart, on the exception.** Each names the point and the fact that makes it the exception (dated event, acquisition, peak). Use labels for "where to look", not for "what it means".
4. **Do not label every value when the chart has an axis.** Label only the points the text cites: endpoints, the exception, and the reference value. In our renderer, labelling every point also drops the y axis.
5. **Skip the conditional sentence when the data already show the condition.** If the condition is the visible shape of the data (one series crosses or converges with another), the sentence is optional. Spend it where the condition lies off the chart.
6. **Never let a footnote carry the decision condition.** Footnotes keep definitions and sources.

## What export can check, and what needs judgement

**Checkable at export (deterministic):**
- each chart page has at least one body text run with a conditional marker (only if, unless, provided, assuming, as long as, so long as), outside the notes block;
- that sentence contains at least one number that appears on the chart or in receipts, and names a plotted series or x value;
- event labels point at existing x indexes, at most 2 per chart, and each carries text beyond a number;
- the count of value labels is at most the number of points the page text cites + 2, unless the chart has no axis by design;
- no decision condition sits only in a footnote (conditional marker found in the notes but not in the body);
- the renderer's collision check stays on (labels never cover a series);
- the chain fields can be checked by presence:
  - title is a claim (contains a verb and a comparison or number);
  - number and comparator present;
  - conditional sentence present.

**Needs judgement (model or human):**
- whether the stated condition truly reverses the decision and is the decisive one;
- whether it is grounded in the deal facts rather than invented;
- whether the labelled exception is the one that matters (C2 shows a sensible key can disagree with every reader);
- whether the explanation is correct;
- whether a condition is needed at all because the data already show it.

## Deviations and limits

- **Chart sources.** The protocol asked for time series of one or two series from sampled pages. Several pages broke that rule:
  - C3 drops the Paytech index (three series on the page).
  - C4 takes the revenue panel only.
  - C5 plots only the four labelled observations, at even x spacing.
  - C6 plots holding periods, not dates, from the TSR table beside the chart.
  - Centerview p4 and Rothschild p16 were skipped: their daily series are not in the text layer.
  - The truth key was written by the author after seeing the source pages, before any reader ran.
- **Readers and coders.** Readers were Claude Sonnet and coders Claude instances, with no human readers. Three readers answered "depends" tersely throughout, which is a reader effect inside the Latin square.
- **Obscuring case.** The forced C2 V1 case exists only with the collision check disabled in the research script (`obscuring_labels`). The production renderer would not draw it.
- **Small Arm A sample.** 3 explicit conditions in 42 cases is a stable "rare", not a precise rate. The book bootstrap CIs are wide.
- **Empty text layers.** Token counts for the Perella book and some Centerview pages are near zero because their text layers are empty.
