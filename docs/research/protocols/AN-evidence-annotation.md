# AN | Evidence chains and annotation in 2026 deal books

Pre-registered 23 Dec 2026 before any page is coded or any variant rendered. Owner feedback: our autonomous decks are better but still weak on text analysis, chart depth and the amount and quality of annotations. Two arms. Compactness is out of scope (another arm).

Independence: no Codex labels or results are read. The only research files consulted are the source lists of `corpus/research/voice-01/design.md`, `voice-01/guide.md` and `voice-01/issuer/design.md`, to exclude their documents. Those lists name public advisory publications and issuer presentations, none of them an EDGAR deal-book exhibit, so no book below is excluded by them.

Data live outside the repo in `<workspace>/firm-memory-ann/`. The repo holds this protocol, the scripts and the report.

## Books (frozen)

Twelve 2026-filed adviser books from the local EDGAR cache (`corpus/edgar`), one per adviser, twelve advisers. Split by adviser, and the split keeps deals disjoint (no deal has a book on both sides).

| split | adviser | accession | exhibit | pages |
|---|---|---|---|---|
| dev | Goldman Sachs | 0001104659-26-043531 | ex99-cv | 36 |
| dev | Moelis | 0001140361-26-045394 | exc7 | 78 |
| dev | Centerview | 0001104659-26-134396 | ex16-cxiv | 22 |
| dev | Rothschild & Co | 0001140361-26-014631 | excii | 31 |
| dev | Barclays | 0001213900-26-114469 | ex99-c2 | 33 |
| dev | Jefferies | 0001213900-26-123393 | ex99-cviii | 26 |
| held-out | Houlihan Lokey | 0001104659-26-120740 | ex99-ciii | 50 |
| held-out | Morgan Stanley | 0001104659-26-120740 | ex99-cvii | 32 |
| held-out | PJT Partners | 0001193125-26-067535 | ex99-ciii | 38 |
| held-out | KBW | 0001140361-26-034886 | ex-c12 | 30 |
| held-out | Perella Weinberg | 0001140361-26-039675 | ex99-c6 | 24 |
| held-out | William Blair | 0001193125-26-377697 | ex99-cviii | 32 |

Houlihan Lokey and Morgan Stanley advised on the same deal, both held out.

## Sampling (frozen)

Internal pages only (first and last physical page dropped). Internal pages are cut into six equal-width position strata by page index; one page is drawn uniformly at random per stratum, `random.Random(20261223)`, books in table order. 72 pages. No replacement: dividers, disclaimers and contents pages stay in and are coded as such. `scripts/an_sample.py` writes the sample and its SHA-256.

## Arm A coding (two passes, in order)

Pass 1, before anything else on the page: **analytical question**, one of valuation summary, trading comparables, precedent transactions, market / share price, financial projections, sensitivity, process / bids, terms / structure, ownership / pro forma, situation / business, other non-analytical (cover, divider, disclaimer, contents). **Page type**: chart (at least one quantitative plot, football field included), table (numeric table, no plot), text (prose or bullets dominate, no plot), other. Pass 1 codes are written to file before pass 2 starts.

Pass 2:
- **Tokens**: whitespace words of the filer's own hidden text layer for that page in the exhibit HTML (counted by script, not by the coder).
- **Evidence chain**: a claim (a proposition about the company, deal or price), numeric evidence (a number shown on the page that bears on the claim, readable from a label, a cell or an axis), a comparator (what the number is judged against: a peer median, the unaffected price, a range, a prior period, a plan), an explanation (why the comparison comes out that way or what it means) and a condition or action (when the claim holds, or what follows for the committee). All five must be on the page and linked by adjacency, reference or shared subject. **Complete** = all five. **Partial** = claim + number + comparator without explanation or condition. Count complete and partial chains per page. Each chain is written out with the five quoted elements.
- **Annotations on charts**: count of value labels, event labels (an annotation naming a dated event or a specific point), reference-line labels, callouts / explanatory text tied to a plotted element, and footnotes tied to a plotted element.

Primary coder: a Claude coder instance per batch of books working from the page image plus the page's text layer, codebook fixed by this file. The author double-codes 12 pages (two per dev book) blind to the coder's counts; agreement on complete-chain count (exact) and question code is reported.

### Condition-reversal tests

For each analytical page the coder writes the decision implication D the page supports for the committee (for example "the offer is at the top of the DCF range"), or "none". For each D the coder constructs one condition C such that if C fails, D reverses ("premium is attractive only if the unaffected date precedes the leak"). C must be grounded in something in the same book (a second case, a footnoted adjustment, a date choice, an excluded peer, a sensitivity row) and the grounding page is cited; invented conditions are not allowed. Then: does the page itself state C? **explicit** (in body text, a callout or the title), **footnote only**, **data only** (visible as a second series, row or case but not stated as a condition), **absent**. Primary outcome: share of D with C explicit; Wilson 95% CI, plus a book-cluster bootstrap. Reported by split and by page type.

### Arm A analysis

Complete and partial chains per page against tokens, by page type (chart vs text especially) and analytical question; Spearman correlation chains–tokens with bootstrap CI over books; chains per 100 tokens. Dev results drive the rules; held-out is reported once, unchanged, as the replication. Success for "chains, not tokens" = held-out Spearman between complete chains and tokens below 0.3 or chains per 100 tokens differing by page type with non-overlapping CIs.

## Arm B annotation experiment

**Charts.** Six charts whose data are a single time series or two (share price, multiple over time, projection by year), taken from the sampled pages in sample order (dev first, then held-out). Company names are replaced ("the Company", "Peer index"). Every number is copied from the filed page and kept identical across variants, as are the title (descriptive, never an action title), subtitle with unit, x labels, reference lines and source line. Drawn as a native `line` panel by `render_pptx` / `render_charts` (spec v2) in the fictional house "Kestrel Lane Advisory", rendered to PNG by LibreOffice with `FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf`. No real bank's name, logo or wordmark appears.

**Variants (numbers constant):**
- V0 plain: series, axis, reference lines; no value labels, events or explanation.
- V1 labels: every point value labelled. On at least one chart (two close series) the labels are forced on with knockout fill so that they cover part of the other series; the renderer would refuse that page, so the research script disables its collision check for that case only and the report says so.
- V2a event: V0 plus one or two decision-linked event labels (numbered badge on the point, key text naming the event).
- V2b conditional: V0 plus one short conditional explanation beside the chart ("X holds only if Y").

**Readers.** Blind Claude subagents (Agent tool; no Fable, no OpenAI). Latin square: reader r sees chart i in variant (i + r) mod 4, so each reader sees every chart once and one variant per chart. 12 readers, three reads per chart × variant, 18 reads and 108 items per variant. Readers get only neutrally named PNGs and the fixed questions; they never see other variants, the truth or this protocol.

**Fixed questions per chart:** (1) value of a named series at a named x, (2) unit, (3) period covered, (4) scope (entity, case, measure), (5) exception: which point departs from the pattern, (6) implication for a stated decision question: supports / does not support / depends, and if depends, on what. Each answer cites the page evidence used.

**Scoring (against a truth key written before any reader runs):** value correct within 2.5% of the plotted data span; unit correct if currency or measure and scale both match; period correct if both ends match; scope correct if entity and case/measure match; exception correct if the reader names the keyed point (±1 x step); implication correct if the category matches and, for "depends", the stated condition matches the keyed condition in substance. Secondary: exception reason correct. Every miss is kept with the reader's evidence. Per-variant recovery with Wilson 95% CI and a chart-cluster bootstrap CI; primary contrasts V2a vs V2b (event label vs conditional text) and V1 vs V0 on value, exception and implication.

## Report

`docs/research/2026-12-23-evidence-annotation.md`: chains per page vs tokens by page type, the condition-reversal result, the per-variant recovery table with CIs, rules for the generator (how many annotations, what kind, where), and what can be checked at export versus what needs judgement. No absolute home paths or owner name in committed files.

## Deviations

Any change after this commit is listed in the report with its reason.
