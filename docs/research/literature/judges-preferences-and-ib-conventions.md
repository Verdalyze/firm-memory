# Judges, preference learning, slide-generation prior art and investment-bank conventions

Workstream M, wave 3, 22 December 2026. This extends [layout-generation](layout-generation.md); it does not repeat it. The trigger is the human calibration in [wave 2 J](../2026-12-23-wave2-j-ranking.md). The owner's blind layout choices agreed with the Opus judge on 17/32 pairs (95% Clopper–Pearson interval 0.35–0.71). They agreed with the hand-weighted compose score on 16/33 (0.31–0.67).

**How sources were checked.** For every paper marked *read*, I pulled passages from the full text through the Firecrawl research index. Papers marked *abstract* were opened only at their index record. DOIs were checked against Crossref. GitHub licences were read with `gh api`. Web pages were fetched. Firecrawl ran out of credit after 23 successful calls (25 attempted), so the investment-bank and typography sections rely on WebSearch and WebFetch. All summaries are my own.

## 1. Overview

Six points matter most for us.

1. **Our "at chance" is mostly an underpowered test, not a proven failure, though it is also a warning.** A 32-pair test detects a judge that agrees 70% of the time with only 64% power. About 37 pairs are needed for 80% power at 0.70, and 69 at 0.65. The interval [0.35, 0.71] cannot exclude a usable judge. It also cannot exclude no signal at all.
2. **Human repeat consistency caps any judge.** Suppose a rater repeats their own choice with probability *c*. Then no judge can agree with them more than (1 + √(2c − 1))/2 of the time: 0.72 at c = 0.6 and 0.82 at c = 0.7. We have 1 of 2 scorable repeats, so we do not yet know the ceiling. Measuring it comes before improving any judge.
3. **VLM judges fail on exactly our kind of pair: same elements, different arrangement, small differences.**
   - GPT-4o tracks humans on large perturbations but misses small ones (Haraguchi et al. 2024).
   - On layout pairs, o3, Gemini 2.5 Pro and GPT-5 reach Cohen's κ of only 0.11–0.20 against human labels, and are worse on a four-way label (DesignSense 2026).
   - Frontier models flip under candidate reordering (VAB 2026).
   - Frontier models confidently overrule a human majority on charts (Bakshi et al. 2026).
4. **Pairwise or ranking beats absolute scoring, and ties or "both bad" must be allowed.**
   - Eight experts agreed far more on best-image choices when ranking directly than when rankings were derived from their scores (VAB).
   - DesignSense's four-way label (left, right, both good, both bad) exposes ambiguity that forced choice hides.
   - About 10 comparisons per item is usually enough for a reliable comparative-judgement scale (Kinnear et al. 2025, 101 datasets).
5. **Checklists beat holistic judges for slides.**
   - PresentBench's binary checklist reaches Spearman 0.53 with human rankings. PPTEval reaches 0.30 and a VLM ranker 0.26, against 0.66 between humans.
   - DeskEval-Slides splits structure, content and visual checks and reaches ρ = 0.78 at deck level.
   - Practitioner IB and consulting conventions are mostly checkable, so a firm checklist is the realistic route to a judge we can validate.
6. **Template-faithful generation now has usable open code.**
   - PPTAgent and DeepPresenter (MIT, very active), AutoPresent (MIT), DeepSlides (MIT) and SLIDEFORGE (MIT) can be used.
   - SlideCoder, SlideAgent (DynaSlide) and the SlidesGen-Bench repo show no licence file on GitHub, so treat them as all rights reserved.
   - None measures *house-style fidelity* against a firm's own pages. That gap is still ours.

## 2. Q1: Human vs model judges of visual design

### Evidence (ranked by how actionable it is for us)

| Study | Setting | Finding | Status |
|---|---|---|---|
| DesignSense (Gopal et al. 2026), arXiv:2602.23438 | 10,235 human-labelled layout pairs (same elements, different arrangement); labels: left, right, both good, both bad | Frontier VLMs on unseen layouts: binary agreement 61–67%, κ 0.11–0.20. On the four-way label, 40–45%. Text-to-image reward models do not transfer to layout pairs. A trained judge reaches κ ≈ 0.24–0.25 | read |
| Haraguchi et al. 2024 (SIGGRAPH Asia), arXiv:2410.08885 | 700 perturbed banners; alignment, overlap and white space; 60 raters | GPT-4o correlates with humans better than heuristic metrics. Agreement rises with perturbation size, and GPT "cannot distinguish small details". Vector heuristics catch slight offsets that GPT misses | read |
| Visual Aesthetic Benchmark (Feng et al. 2026), arXiv:2605.12684 | 400 matched-subject sets, 10 expert judges each | Ranking gave 42 points higher inter-annotator agreement than score-derived ranking. Best model is correct across 3 orderings on 26.5% of sets vs 68.9% for experts. Models keep only 34–65% of accuracy under reordering | read |
| Bakshi, Wang, Shahid 2026, arXiv:2611.06272 | Chart pairs that are all valid, panel of human raters | Models "collapse human subjectivity" into near-deterministic verdicts. In one case, Claude Opus 4.5 picked the heatmap in 10/10 runs while 9/10 humans picked the stacked area chart | read |
| Reliability without Validity (Norman et al. 2026), arXiv:2606.19544 | 21 text judges, 541k judgments | Raw agreement overstates chance-corrected agreement by 34–41 points. High test–retest coexists with position bias. Recommends κ or α as the headline, two benchmarks, and consistency and bias measured together | read |
| Coin Flip Judge (Yagubyan 2026), arXiv:2606.13685 | Repeated pairwise trials | Verdicts flip in 13.6% of repeats, over 20% on 28% of items. Judges pick winners when their own scores barely differ. About 11 repeats are needed for a stable majority | read |
| AUV-Bench (Deng et al. 2026), arXiv:2609.34854 | 1,395 UIs with professional designers | Moderate agreement on holistic scores. Exact diagnosis succeeds at most 24.7% of the time. Judging a problem and fixing it do not go together | read |
| Edwards et al. 2025, arXiv:2504.00938 | VLM judges vs 2 experts on design sketches | Framework for claiming "expert equivalence": κ, ICC, Bland–Altman bias, Wilcoxon, and a TOST equivalence test with a preset margin. With few-shot examples plus reasoning, the judge matched experts on some metrics and was biased upward | read |
| Guerdan et al. 2025, arXiv:2503.05965 | 11 rating tasks | Forced choice on indeterminate items biases judge validation. Allowing multiple acceptable answers selects better judges | abstract |

### When VLM judges fail
- **Small or arrangement-only differences** (Haraguchi; DesignSense). Our compose variants are this case.
- **Order and set size**: they flip when candidates are reordered, and degrade more than humans as sets grow (VAB; Yagubyan).
- **Overconfidence where humans disagree**: they pick a deterministic winner where humans split (Bakshi).
- **Fine geometry**: VLMs misread exact positions (VLM-SlideEval, in the earlier review; Haraguchi). Geometry should come from XML.
- **Judgement–action gap**: a correct verdict does not mean the judge can say *what* to fix (AUV-Bench).

### Getting reliable expert labels from small samples
- **Prefer ranking or pairwise to absolute scores** (VAB; Shah et al. 2014 show ordinal answers are less noisy per answer, though less informative).
- **Allow a tie or "both bad" option** (DesignSense; Guerdan). Our board forced choice, and the owner used no ties. That probably turned real ties into coin flips.
- **Measure within-rater consistency** by showing about 20% of pairs again, swapped, at least a day apart. This sets the ceiling (point 2 of the overview).
- **Use about 10 comparisons per item**. Treat split-half or scale-separation reliability of at least 0.8 as reliable (Kinnear et al. 2025). Adaptive pair selection can inflate scale-separation reliability (Bramley and Vitello 2018, as cited by Jiang et al. 2026), so report split-half reliability too.
- **Validate the judge on pairs that are clearly different first**, then near pairs. Report κ and a position-swap flip rate, not raw agreement.
- **Size the test properly**. Sample sizes for a one-sided binomial test against 0.5 at α = 0.05 with 80% power: 18 pairs to detect 0.80, 23 for 0.75, 37 for 0.70, 69 for 0.65 and 158 for 0.60 (computed here). Lee (2026, arXiv:2601.09084, abstract) shows that most human preference evaluations are underpowered for small margins.

### What "at chance" means for us
Three explanations fit 17/32, and we cannot yet tell them apart.
1. **The judge is wrong on this kind of pair** (literature prior: likely; see DesignSense κ ≈ 0.1–0.2).
2. **The rater is noisy on near pairs.** The ceiling is unknown, with 1 of 2 repeats consistent and forced choice.
3. **The pairs carry little signal**, because they were near-identical compositions.

Experiments E1 and E2 below separate the three. Until then, no model verdict is used as a label. That matches the decision already taken in wave 2 J.

## 3. Q2: Slide generation, state of the art 2025–2026

This adds to the earlier review's table (PPTAgent, AutoPresent and SlidesBench, SlideCoder, SlideTailor, SlideGen, SlidesGen-Bench, PresentBench, DECKBench).

| System | Template use | How fidelity or diversity is measured | Code and licence (checked with `gh api`, 22 Dec 2026) |
|---|---|---|---|
| PPTAgent / DeepPresenter (Zheng et al. 2025; 2026, arXiv:2602.22839) | Edits reference slides. DeepPresenter adds render-grounded reflection and drops fixed workflows | PPTEval (GPT-4o, 1–5); DeepPresenter's own evaluation set | `icip-cas/PPTAgent`, **MIT**, about 5.3k stars, updated 21 Dec 2026 |
| AutoPresent / SlidesBench (Ge et al. 2025) | Template-free code | Reference-based: element match, position, CIEDE2000 colour | `para-lost/AutoPresent`, **MIT** |
| PreGenie (Xu et al. 2025), arXiv:2505.21660 | Slidev Markdown, multi-MLLM review loop | Aesthetics and content consistency; claims closer human alignment | not checked (abstract) |
| SlideAgent / DynaSlide (Zhou et al. 2026, ACL Findings), arXiv:2604.17894 | **Bring-your-own template**: updates tables, charts and conclusions while keeping layout. 20,036 business-reporting triples | Component-level checks of table values and chart series. Templates are a controlled family, which the authors chose for verifiability over variety | `XiaoZhou2024/SlideAgent`, **no licence** |
| SLIDEFORGE (Zheng et al. 2026), arXiv:2609.03109 | Deck State Graph over native pptx objects; theme-preserving edits | Component recovery, preservation, restyling consistency, native editability | `UIUC-MONET/SLIDEFORGE`, **MIT** (5 stars) |
| EditPPT / DeckEdit-Bench (Kim et al. 2026), arXiv:2608.20381 | Edits 28 human-authored decks with 37 tools and rollback | Shape-level target and preservation labels, scored mostly by deterministic rules; preservation above 97% | abstract only |
| SeaSlides (Fang et al. 2026), arXiv:2608.03298 | Model writes semantic components; **the template owns layout and style** | Readability of the source; rich-content macro-average | abstract only |
| DeskEval-Slides (Hong et al. 2026), arXiv:2612.31455 | Evaluates 12 agent configurations on 192 tasks | L0 validity, L1 structural checks on the object tree and render, L2 content, L3 visual judge. L3 vs experts: F1 0.79; "generic template" detected at F1 0.94. Deck ranking vs 3 experts: ρ 0.78 | read |
| ReDeck (Tian et al. 2026), arXiv:2609.00194 | Step-level render feedback for overflow, overlap and clipping | DeckQuiz separates content, spatial and design quality | abstract |
| MemSlides (Jin et al. 2026), arXiv:2606.17162; KeyDeck (Ozden et al. 2026), arXiv:2611.33715 | Personalisation from stored user profiles or reference decks | Persona or personalisation adherence judged by an LLM | abstract |
| DeepSlides (Cui et al. 2026) | Template-free | Human preference | `sxswz213/DeepSlides`, **MIT** |
| SlideCoder (Tang et al. 2025) | Image to editable slide | Layout fidelity | `vinsontang1/SlideCoder`, **no licence** |
| SlidesGen-Bench (Yang et al. 2026) | — | Computational aesthetics | `YunqiaoYang/SlidesGen-Bench`, **no licence** |
| PresentBench (Chen et al. 2026), arXiv:2603.07244 | — | About 54 binary items per instance. ρ 0.53 vs PPTEval 0.30, VLM ranker 0.26, humans 0.66. Its visual and material checks *alone* reach 0.63 | `presentbench/PresentBench`, **Apache-2.0** (evaluation code) |

**DeckGen**: I found no paper or repository under that name in the arXiv index or web results. It may be confused with DECKBench (already reviewed) or DeepPresenter.

**Takeaways.**
- The 2026 trend is that *templates own layout while the model fills semantic slots* (SeaSlides, SlideAgent, SLIDEFORGE, EditPPT). This is our architecture.
- Fidelity is measured by *preservation* of shapes, theme and layout, not by similarity to a firm's unseen pages. Diversity is barely measured. DeskEval-Slides even penalises "generic template" look, the opposite of our goal, so its L3 judge cannot be reused as is.
- Usable code: PPTAgent (MIT) for clustering and edit actions, SLIDEFORGE (MIT) for pptx object graphs, PresentBench (Apache-2.0) for checklist scoring. Do not vendor SlideCoder, SlideAgent or SlidesGen-Bench without asking the authors for a licence.

## 4. Q3: Learning preferences from few labels

| Work | Relevance | Status |
|---|---|---|
| Kinnear, Jones, Davies 2025, *Behav. Res. Methods* 57, doi:10.3758/s13428-025-02744-w | 101 comparative-judgement datasets: about **10 comparisons per item** is usually enough; use scale-separation reliability ≥ 0.8, not 0.7 | abstract + Crossref |
| Jayasinghe et al. 2026, arXiv:2610.29416 | Bayesian Bradley–Terry with active selection. At low to moderate noise, **pick the pair with highest outcome entropy**; at high noise, a knowledge-gradient rule on posterior separation. Replacing 30% of outcomes with random ones barely hurts. Gives a reliability index that needs no reference ranking | read |
| Maystre and Grossglauser 2015, arXiv:1502.05556 | "Just sort it": repeatedly running Quicksort with noisy comparisons is a strong, cheap active strategy under Bradley–Terry | abstract |
| Heckel et al. 2016, arXiv:1606.08842 | Active ranking by counting wins with confidence intervals; parametric (BTL) assumptions give at most logarithmic gains | abstract |
| Jamieson and Nowak 2011, arXiv:1109.3701 | If items embed in *d* feature dimensions, adaptive selection needs about *d* log *n* comparisons; random selection needs almost all pairs | abstract |
| Saha and Gopalan 2018, arXiv:1810.10321 | Asking for only the winner of a k-set gives no gain over pairs. Asking for the **top-m ranking** of a set cuts samples by about m | abstract |
| Shah et al. 2014, arXiv:1406.6618 | Ordinal answers are less noisy and faster to give; cardinal ones carry more information. Which is better depends on the noise level | abstract |
| Bai et al. 2026, arXiv:2610.09015 | A user's taste as **linear weights over shared feature scores, fitted by Bradley–Terry**; about 77% held-out pairwise accuracy from sparse feedback | abstract |
| Undertone (Jadhav et al. 2026), arXiv:2609.27110 | Personalise a frozen VLM judge from about 10 ratings, using a prior over how individuals depart from the crowd | abstract |
| Dursun et al. 2026, arXiv:2612.05377 | Personal models beat population models by only 2–5 points, with benefits varying by person. Tighter comparison sets *reduce* repeatability | abstract |
| Koyama, Sato, Goto 2020 (Sequential Gallery), arXiv:2005.04107; Koyama and Igarashi 2020, arXiv:2002.08657 | Preferential Bayesian optimisation through a 2D gallery: the user picks the best of a grid; few iterations needed | abstract |
| Meta-PO (Li, Liao, Holz 2025), arXiv:2507.15355 | Preferential BO with priors from earlier users converges in about 6–8 iterations | abstract |
| Sinaga, Martinelli, Kaski 2024–26, arXiv:2405.14657 | Rater noise depends on the input; acquisition that favours *easy-to-compare* pairs | abstract |
| Chan et al. 2022, arXiv:2204.07641 | 40 designers: BO helped exploration but lowered sense of agency | abstract |

**How many comparisons, and which pairs?**
- *Ranking k variants of one page:* about 10 comparisons per variant (Kinnear). Choose pairs by highest outcome entropy (Jayasinghe) or by repeated sorting (Maystre), and stop when the posterior separation index or split-half reliability reaches 0.8. For 8 variants that is about 40 comparisons, a 10–15 minute session.
- *Learning the owner's weights over d design features* (width split, lead-table width, strip position, density): this is far cheaper than ranking every variant. It needs on the order of *d* log *n* adaptive comparisons (Jamieson and Nowak), so 40–60 for d ≈ 6. Fit a linear Bradley–Terry model over feature differences (as Bai et al. do), and report held-out pairwise accuracy.
- *Show clearly different pairs first*: they carry most information per question and set the rater's ceiling. Then concentrate on pairs the model is unsure about.
- *Ask for a ranking of 3–4 options rather than one winner* when the options are cheap to view (Saha and Gopalan). A Sequential-Gallery-style grid is the natural interface.

## 5. Q4: Investment-bank presentation conventions

**Evidence quality.** There is no public bank style guide. Practitioner sources are blogs or vendor pages, so the conventions below come from three places.
- (a) Practitioner pages, read in full: Mergers & Inquisitions, Macabacus, an MBB-standards blog, think-cell.
- (b) Observation of two public fairness-opinion exhibits on SEC EDGAR: Macquarie Capital (Golden Entertainment, 2025) and Goldman Sachs (Select Medical, March 2026).
- (c) IBCS, already covered in the earlier review.

Where a rule is only *observed* in exhibits, the JSON says so.

What practitioners say explicitly:
- **Substance over style**. One practitioner writes that banks "care less about style than substance". Polish is uneven even in recent books (Mergers & Inquisitions). The standard order is situation, complication, solution. A sell-side book runs credentials, then market context, then valuation (football field, DCF, comparables, precedents), then buyers, then next steps.
- **Consistency checks that bank software automates** (Macabacus Deck Check, Dec 2025): inconsistent fonts, off-brand colours, retired layouts, bullet and indent errors, misaligned shapes, deviations from the firm template, and text that contradicts the chart.
- **Consulting conventions** (Evers, Aug 2025; think-cell, Feb 2023):
  - Action titles are full conclusions of at most 15 words and at most 2 lines, the same size on every slide, and do not move between slides.
  - One message per slide, at most two fonts and 3–4 colours, everything aligned to a grid.
  - Every quantitative claim has a source line, and every page has a page number.
  - No 3D charts or clip art.
  - Conclusion first, with points grouped mutually exclusive and collectively exhaustive (MECE).
- **Observed in both SEC exhibits**:
  - A units line such as "($ in millions, except per share data)".
  - "Source:" and "Note:" lines with numbered footnotes.
  - A confidentiality legend on every page. Goldman's reads "Confidential, Preliminary & Highly Illustrative for Discussion Purposes".
  - Sequential page numbers, and a disclaimer page.
  - Defined terms in parentheses and quotes.
  - "Illustrative" labels on derived analyses, and an appendix divider (Goldman).

The full list of 24 checkable rules, each with a source and an automatic check where possible, is in [ib-deck-rules.json](ib-deck-rules.json). 22 of the 24 have a proposed automatic check. 19 of those are deterministic, from pptx XML or extracted text. Three (a title that states a conclusion, section order, text consistent with the chart) need a classifier or an LLM check grounded in the rule. Those checks should be validated against the owner before use.

## 6. Q5: Typography fidelity

- **Carlito and Caladea** are metric-compatible with Calibri and Cambria: each glyph takes the same space. Google made them for ChromeOS, and they are licensed under OFL 1.1. They are "not exactly the same" in appearance (Debian wiki).
- **Liberation Sans, Serif and Mono** *aim at* metric compatibility with Arial, Times New Roman and Courier New, under OFL 1.1 (Liberation project README). The README gives no test results.
- **Frutiger and Univers** have no metric-compatible free substitute that I could verify. Lists of lookalikes (Source Sans 3, Open Sans, Hind) come from one unvalidated similarity site, and Open Sans is reported to set wider. **Treat these as visual stand-ins that will reflow text**, not as drop-in substitutes.
- **PowerPoint embedding** depends on each font's embeddability flag: non-embeddable, preview/print, editable or installable (Microsoft support). Without embedding, a recipient may see a substitute.
- **Perceived brand fidelity.** Typeface design carries measurable impressions along six design dimensions (Henderson, Giese and Cote 2004, *J. Marketing* 68(4):60–72). Font traits shift brand personality judgements (Grohmann, Giese and Parkman 2012, *J. Brand Mgmt* 20:389–403). I found **no study measuring whether experts notice metric-compatible substitution** on business slides. That is a cheap experiment for us (E6).
- **Our own measurements already matter here.**
  - [face](../2026-12-21-face.md) found LibreOffice silently substituted 6 of 10 faces with one serif, and that intent cannot be recovered from the substituted render (20/40).
  - [typebench-faces](../2026-12-21-typebench-faces.md) found Carlito and Liberation among the 10 families that rendered as requested.
  - So rating renders must check PDF font runs first, or the human is judging the substitute.

## 7. What this means for our next experiments

Each experiment is falsifiable, small enough for one person, and ordered by what it unblocks.

**E1. Find the owner's ceiling before judging any judge.**
- *Design:* re-show 20 of the 33 rated pairs, blind, sides swapped, at least 24 hours later, with four answers: A, B, both acceptable, both wrong.
- *Measure:* repeat consistency *c* on the decisive answers, and the share of "both" answers.
- *Decision rule:*
  - If c < 0.70 (ceiling below 0.82), near pairs are treated as ties, and no judge is tuned on them.
  - If more than 30% of answers are "both", the variants are not meaningfully different, and compose must widen its variation before more rating.
  - If c ≥ 0.85, the 17/32 result is a judge failure, not rater noise.

**E2. Validate the judge on clearly different pairs, with enough power.**
- *Design:* 40 pairs that differ in one named factor at large magnitude: lead-table width, strip position, density band, chart vs table lead. This follows Haraguchi's finding that agreement rises with perturbation size. Run the Opus judge 5 times per pair in both orders. The owner rates once.
- *Measure:* agreement with the owner's choice (ties excluded), κ, and the judge's flip rate under order swaps.
- *Decision rule:* the judge may produce ranking labels only if all three hold:
  - agreement ≥ 26/40 (0.65, the smallest count with one-sided p < 0.05);
  - κ ≥ 0.3;
  - order-swap flip rate < 15%.

  Otherwise the model judge is dropped for layout choice, and E4 replaces it.

**E3. Checklist versus holistic judging on the existing 33 pairs.**
- *Design:* score both pages of each pair with the automatic rules in ib-deck-rules.json, plus the firm-derived checks from layout-generation §E. No new rating is needed.
- *Decision rule:* on pairs where the violation counts differ, the checklist's choice must match the owner on at least 70% (and beat 16/33 and 17/32 on the same pairs). If it does not, the checklist measures defects that this rater does not weigh, so keep it as a gate, not a ranker.

**E4. Learn the owner's weights by active pairwise questions.**
- *Design:* 6 design features. 60 adaptive comparisons in 2 sessions, chosen by highest outcome entropy under a Bayesian Bradley–Terry model over feature differences. Same four-way answer as E1.
- *Measure:* leave-one-session-out pairwise accuracy.
- *Decision rule:* adopt the learned weights in compose only if held-out accuracy ≥ 0.65 *and* is at least 10 points above the hand weights on the same held-out pairs. If accuracy is below 0.60 after 60 comparisons, the features miss what the owner sees: add features (from E1 free-text reasons) before collecting more labels.

**E5. Rank 4 instead of choosing 1 of 2.**
- *Design:* for 10 pages, show 4 compose variants and ask for a full ranking. Compare with 10 pages done as 6 pairs each.
- *Measure:* seconds per page, and split-half reliability of the Bradley–Terry scores.
- *Decision rule:* switch the rating board to 4-way ranking if reliability is at least as high and time per page is no more than 1.5× the pairwise time. Otherwise keep pairs.

**E6. Does metric-compatible font substitution change brand recognition?**
- *Design:* 20 pages from the public corpus. Each is shown as the original render (verified font runs) beside (a) a metric-compatible substitute (Calibri → Carlito, Arial → Liberation Sans) and (b) a non-metric substitute such as Frutiger → Source Sans 3. The question is "which is the bank's real page?". 20 trials per condition, sides randomised.
- *Decision rule:* if the owner identifies the original in at most 14/20 trials under (a) (not above chance at α = 0.05, which needs 15/20), metric-compatible substitutes are acceptable in rating renders. If identification is at least 15/20, every rating render must use the real or embedded fonts. Condition (b) is expected to be detected. If it is not, typography is a low priority for fidelity scores.

**E7. Is the owner representative? A small second rater.**
- *Design:* one practising banker rates the same 20 clearly different pairs from E2, blind.
- *Decision rule:* if owner–banker agreement is below 0.70 on decisive pairs, we model *partner-level* taste (memory review M4) and do not claim a firm-level layout preference from one rater.

Order: E1 and E3 first (no new compose output; E3 needs no new rating). Then E2 and E6. Then E4, which depends on E1's features and ceiling. E5 and E7 run when time allows.

## 8. References

All were opened during this review. "read": full-text passages were read. "abstract": only the index record was opened.

**Judges and visual design**
- Bakshi, T., Wang, C., Shahid, S. (2026). Evaluating human–LLM alignment on visualization preference. arXiv:2611.06272 (read)
- Deng, Z., Li, L. et al. (2026). AUV-Bench: aesthetic understanding and generation evaluation for user interfaces. arXiv:2609.34854 (read)
- Edwards, K. M., Tehranchi, F., Miller, S. R., Ahmed, F. (2025). AI judges in design: statistical perspectives on achieving human expert equivalence with VLMs. arXiv:2504.00938 (read)
- Feng, Y., Li, Y. et al. (2026). Visual Aesthetic Benchmark: can frontier models judge beauty? arXiv:2605.12684 (read). Code and data: github.com/BakeLab/Visual-Aesthetic-Benchmark (no licence detected)
- Gopal, V., Jain, R. et al. (2026). DesignSense: a human preference dataset and reward modeling framework for graphic layout generation. arXiv:2602.23438 (read)
- Guerdan, L. et al. (2025). Validating LLM-as-a-judge systems under rating indeterminacy. arXiv:2503.05965 (abstract)
- Haraguchi, D., Inoue, N., Shimoda, W., Mitani, H., Uchida, S., Yamaguchi, K. (2024). Can GPTs evaluate graphic design based on design principles? SIGGRAPH Asia. arXiv:2410.08885 (read)
- Lee, W. Y. (2026). How many human judgments are enough? Feasibility limits of human preference evaluation. arXiv:2601.09084 (abstract)
- Norman, J. D., Rivera, M. U. et al. (2026). Reliability without validity: a systematic, large-scale evaluation of LLM-as-a-judge. arXiv:2606.19544 (read)
- Yagubyan, A. (2026). The coin flip judge? Reliability and bias in LLM-as-a-judge evaluation. arXiv:2606.13685 (read)

**Slide generation**
- Chen, X.-S., Zhu, J. et al. (2026). PresentBench. arXiv:2603.07244 (read). Code: github.com/presentbench/PresentBench (Apache-2.0)
- Fang, S., Wu, C., Zhang, Z. (2026). SeaSlides. arXiv:2608.03298 (abstract)
- Hong, J., Hu, J. et al. (2026). DeskEval-Slides. arXiv:2612.31455 (read)
- Jin, Y. et al. (2026). MemSlides. arXiv:2606.17162 (abstract)
- Kim, J., Jung, K., Choo, J. (2026). EditPPT / DeckEdit-Bench. arXiv:2608.20381 (abstract)
- Ozden, T. C. et al. (2026). KeyDeck. arXiv:2611.33715 (abstract)
- Tian, M. et al. (2026). ReDeck. arXiv:2609.00194 (abstract)
- Xu, X. et al. (2025). PreGenie. arXiv:2505.21660 (abstract)
- Zheng, H. et al. (2026). DeepPresenter. arXiv:2602.22839 (abstract). Code: github.com/icip-cas/PPTAgent (MIT)
- Zheng, H., Wang, F. et al. (2026). SLIDEFORGE. arXiv:2609.03109 (abstract). Code: github.com/UIUC-MONET/SLIDEFORGE (MIT)
- Zhou, K. et al. (2026). Automatic slide updating with user-defined dynamic templates (SlideAgent, DynaSlide). arXiv:2604.17894 (read). Code: github.com/XiaoZhou2024/SlideAgent (no licence)
- Licences also checked: para-lost/AutoPresent (MIT), sxswz213/DeepSlides (MIT), vinsontang1/SlideCoder (none), YunqiaoYang/SlidesGen-Bench (none), ktrk115/const_layout (AGPL-3.0)

**Preference learning**
- Bai, J. et al. (2026). Personalize at test time: learning user preferences for image generation. arXiv:2610.09015 (abstract)
- Chan, L., Liao, Y.-C. et al. (2022). Positive and negative qualities of human-in-the-loop optimization for designing interaction techniques. arXiv:2204.07641 (abstract)
- Dursun, S. et al. (2026). Whose taste is it anyway? arXiv:2612.05377 (abstract)
- Heckel, R., Shah, N. B., Ramchandran, K., Wainwright, M. J. (2016). Active ranking from pairwise comparisons. arXiv:1606.08842 (abstract)
- Jadhav, A. et al. (2026). Undertone: personalizing frozen VLM aesthetic judges from few ratings. arXiv:2609.27110 (abstract)
- Jamieson, K. G., Nowak, R. D. (2011). Active ranking using pairwise comparisons. arXiv:1109.3701 (abstract)
- Jayasinghe, S., Walton, S., Rahat, A., Gray, A., Wheadon, C. (2026). Alternative strategies for active learning with Bayesian Bradley–Terry model. arXiv:2610.29416 (read)
- Jiang, J., Marsh, J., Seymour, R. (2026). A reduced basis decomposition approach to efficient data collection in pairwise comparison studies. *Comput. Stat.* doi:10.1007/s00180-026-01737-3 (abstract and passage). It is the source for the Bramley and Vitello (2018) point; that paper was not opened.
- Kinnear, G., Jones, I., Davies, B. (2025). Comparative judgement as a research tool: a meta-analysis of application and reliability. *Behav. Res. Methods* 57. doi:10.3758/s13428-025-02744-w (Crossref checked)
- Koyama, Y., Sato, I., Goto, M. (2020). Sequential Gallery for interactive visual design optimization. arXiv:2005.04107 (abstract)
- Koyama, Y., Igarashi, T. (2020). Computational design with crowds. arXiv:2002.08657 (abstract)
- Li, Z., Liao, Y.-C., Holz, C. (2025). Meta-PO. arXiv:2507.15355 (abstract)
- Maystre, L., Grossglauser, M. (2015). Just sort it! arXiv:1502.05556 (abstract)
- Saha, A., Gopalan, A. (2018). Active ranking with subset-wise preferences. arXiv:1810.10321 (abstract)
- Shah, N. B. et al. (2014). When is it better to compare than to score? arXiv:1406.6618 (abstract)
- Sinaga, M. A., Martinelli, J., Kaski, S. (2024–26). Anchor-based heteroscedastic noise for preferential BO. arXiv:2405.14657 (abstract)

**Investment-bank and consulting conventions**
- DeChesare, B. Investment banking pitch books. Mergers & Inquisitions. https://mergersandinquisitions.com/investment-banking-pitch-books/ (fetched; undated)
- Macabacus (19 Dec 2025). Pitchbook panic at 2 AM: Deck Check. https://macabacus.com/blog/2am-pitchbook-panic-deck-check
- Evers, B. (14 Aug 2025). Consulting slide standards. https://ocor.ai/blog/consulting-slide-standards (redirected from deckary.com)
- Choudhary, A. (7 Feb 2023). Using the Pyramid Principle to build better PowerPoint presentations. think-cell. https://www.thinkcell.com/en/resources/content-hub/using-the-pyramid-principle-to-build-better-powerpoint-presentations
- Macquarie Capital discussion materials, Golden Entertainment (2025), EX-99.(c)(5). https://www.sec.gov/Archives/edgar/data/1071255/000119312525310152/d63318dex99c5.htm
- Goldman Sachs discussion materials, Select Medical (Mar 2026), EX-99.(c)(xiii). https://www.sec.gov/Archives/edgar/data/1320414/000110465926043531/tm2611660d2_ex99-cxiii.htm
- IBCS Standards 2.0 overview. https://www.ibcs.com/standards/ (rules themselves are summarised in layout-generation.md)

**Typography**
- Debian Wiki. Substituting Calibri and Cambria fonts. https://wiki.debian.org/SubstitutingCalibriAndCambriaFonts
- Liberation Fonts project. https://github.com/liberationfonts/liberation-fonts
- Microsoft Support. Benefits of embedding custom fonts. https://support.microsoft.com/en-us/office/benefits-of-embedding-custom-fonts-cb3982aa-ea76-4323-b008-86670f222dbc
- Henderson, P. W., Giese, J. L., Cote, J. A. (2004). Impression management using typeface design. *J. Marketing* 68(4):60–72. doi:10.1509/jmkg.68.4.60.42736 (Crossref checked)
- Grohmann, B., Giese, J. L., Parkman, I. D. (2012). Using type font characteristics to communicate brand personality of new brands. *J. Brand Management* 20:389–403. doi:10.1057/bm.2012.23 (Crossref checked)
- fontalternatives.com, Frutiger alternatives (similarity scores; method unverified). https://fontalternatives.com/fonts-like/frutiger/ (seen in search results only, not fetched)
