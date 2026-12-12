# Research log: does the pipeline recover a firm's real habits, at any number of deliverables?

Status: **pre-registered** 2026-12-20, before the simulator was first run. Hypotheses, metrics and decision rules below were committed before any result was seen. Results are appended later; nothing above them is edited.

## Why
Until now the learning pipeline (ingest → grade → rules) has been checked on one fictional firm of 4 deliverables (`firm-memory demo`). That says nothing about how it behaves with 2 deliverables or with 30, with Word or Excel instead of PowerPoint, or when most edits are noise. The benchmark (other log) tests whether a *standard* helps an AI; this log tests whether the *learning* finds the right standard in the first place.

A real firm's habits are unknown, so recovery cannot be measured on real data. Instead, the study generates many firm histories in which the habits are **planted**, so the truth is known, together with **noise** edits that a real review process also produces. The pipeline is run unchanged on the generated Office files.

## Simulator (`scripts/rule_recovery.py`, fixed before results)
- **Firm:** D deliverables over ⌈D/2⌉ matters. Each deliverable has 3 versions and 4 units (slides, Word sections or Excel sheets). Each version's author is drawn from partner, associate or analyst. Dates run forward one week per version.
- **Formats:** in the main condition each deliverable is .pptx, .docx or .xlsx at random. In the format condition all deliverables of a firm share one format. Half of the Word deliverables record their edits as tracked changes, the other half as plain new versions.
- **Planted habits (the truth):**
  - Slides and Word: (1) topic titles rewritten as sentence takeaways; (2) a source line added; (3) a "Key takeaways" summary removed; (4) numbers reformatted, e.g. "8.5 x" → "8.5x".
  - Excel: (5) number format changed to the multiple format; (2) a source line added.
  - Each version step applies one planted habit, where still applicable, to each unit with probability 0.35. A habit is applied to a unit at most once.
- **Noise:** each version step, each unit gets one noise edit with probability p_noise = 0.25:
  - reword a line at similar length;
  - cut lines (>20%) or add filler (>20%), each with probability one half;
  - in slides, also move a shape or change a font size up or down.
  
  A noise edit made at step 1 is undone at step 2 with probability 0.3.
- **Comments:** a planted edit gets an explaining comment on its unit with probability 0.3, a noise edit with probability 0.1.
- **Run:** ingest the folder into a temporary store, then `standard.rules_from(edits, comments)` with the current default (a pattern becomes a rule when it appears in ≥2 deliverables).

## Measures, per firm
- **Identifiable truth** T: planted habits actually applied in ≥2 deliverables of this firm. A habit seen in only one cannot be learned by design.
- **Recall** = |rules ∩ T| / |T|.
- **Precision** = |rules ∩ planted| / |rules|. A rule whose pattern is no planted habit counts as a false rule.
- **Ranking AUC:** rules ordered by `sum_grade`; the probability that a planted rule outranks a false one, over firms with both.
- Each condition is summarised by its mean over seeds, with a 95% bootstrap CI over seeds.

## Validity check of the instrument (must pass before any hypothesis is read)
**V1:** at least 95% of planted edits get the pattern label intended for them by `grade.pattern`, checked on the main condition at D = 8. If V1 fails, the simulator or the classifier is wrong. The failure is reported, the cause is fixed and V1 is re-run on **fresh seeds**. No hypothesis result from a run that failed V1 is used.

## Conditions
- **Main:** D ∈ {2, 4, 8, 16, 32}, 40 seeds each (seeds 0–39), mixed formats, p_noise 0.25.
- **Format:** D = 8, 40 seeds each, all-PowerPoint, all-Word, all-Excel.
- **Noise sensitivity (exploratory):** D = 8, p_noise 0.5.

## Hypotheses and decision rules
**H14, recall:** at D ≥ 4, mean recall is at least 0.9 in every main condition.
- Fail: the pipeline misses habits a firm has. The cause is investigated before any further learning feature is built.

**H15, precision of the current rule set:** at D = 8, mean precision is at least 0.7.
- My prediction is that it **fails**. Noise patterns (rewording, cuts, expansions, moves) also reach 2 deliverables, and nothing in `rules_from` asks whether an edit has a consistent direction.

**H16, ranking:** at D = 8, ranking AUC is at least 0.85. Even if noise becomes rules, the real habits should rank above them, because they recur, survive to the final and are explained more often.

**H17, format invariance:** at D = 8, recall is at least 0.85 for each single format, and the largest gap between formats is at most 0.10.

**H18, sample size:** with a fixed bar of 2 deliverables, precision falls as D grows (Spearman ρ between D and per-firm precision < 0; CI over seeds excludes 0). A fixed bar cannot scale: the more deliverables, the more noise patterns pass it by chance.

**Remedy R1 (pre-registered now, tested only if H15 or H18 fails):** a pattern becomes a rule only if
- (a) it appears in at least max(2, ⌈0.25·D⌉) deliverables; and
- (b) its `sum_grade` is at least twice that of its opposite pattern. The opposite pairs are: cut / expanded; size up / size down; moved left / right and up / down; lengthened / shortened; bold on / off; rows added / removed; slides added / removed; enlarged / shrunk.

R1 is evaluated on **fresh seeds 1000–1039**, never on the seeds used to discover the problem. R1 is adopted as the default only if, at every D in {4, 8, 16, 32}, mean precision is at least 0.7 and mean recall falls by at most 0.05 against the current rule on the same fresh seeds.

## Limits, stated in advance
- Synthetic histories test the pipeline's arithmetic and thresholds, not how real reviewers behave. The planted and noise rates are assumptions.
- The habits planted are the ones the classifier has names for. A real habit with no pattern name, such as a change of storyline, is invisible to this study and to the pipeline.
- A real firm's check comes from a pilot, read by a partner.

## Results (appended 2026-12-20; nothing above was edited)
Run: `scripts/rule_recovery.py main|format|noise|r1`; summary: `scripts/rule_recovery_report.py`. 400 generated firms with about 7,000 Office files for the pre-registered conditions, plus 160 fresh firms for R1. Means are over seeds, with 95% bootstrap CIs.

**Instrument check, before reading anything else:** one smoke run (seed 5, D = 6, outside the plan) checked that the simulator ran; it is not used below.

### V1, planted edits get their intended label. Result: passed.
0.969 at D = 8 in the main condition (0.962 for the format condition, 0.965 for noise), above the 0.95 bar. The misses are concentrated in topic-to-sentence titles; see the alignment finding below.

### Main condition: current rule (a pattern seen in ≥2 deliverables becomes a rule)
| D | Recall | Precision | Ranking AUC | Rules per firm |
|---|---|---|---|---|
| 2 | 0.99 [0.97, 1.00] | 0.81 [0.72, 0.90] | 0.51 | 1.7 |
| 4 | 0.95 [0.91, 0.99] | 0.64 [0.58, 0.71] | 0.65 | 4.2 |
| 8 | 0.99 [0.98, 1.00] | **0.56** [0.52, 0.59] | **0.71** [0.66, 0.76] | 8.0 |
| 16 | 0.99 [0.98, 1.00] | 0.44 [0.42, 0.47] | 0.80 | 11.2 |
| 32 | 1.00 | 0.37 [0.36, 0.39] | 0.84 | 13.7 |

- **H14, recall ≥ 0.9 at D ≥ 4: supported.** The pipeline finds the habits a firm has, at every size.
- **H15, precision ≥ 0.7 at D = 8: rejected (0.56), as predicted.** Almost half the rules a partner would read are noise.
- **H16, ranking AUC ≥ 0.85 at D = 8: rejected (0.71).** Noise rules are not reliably ranked below real ones.
- **H18, precision falls with D: supported.** Spearman ρ = −0.67, CI [−0.78, −0.56]. The more history a firm gives, the more noise reaches the fixed bar of 2 deliverables: from 0.81 at 2 deliverables to 0.37 at 32.
- **False rules, by number of firms:** cut text 140, expand text 130 (often both in the same firm, so they contradict each other), Excel table rows added 128 or removed 78, table cells edited 74, reworded 72, slides added or removed 45 each.

### Format condition (D = 8, one format per firm)
| Format | Recall | Precision | AUC |
|---|---|---|---|
| PowerPoint | 0.99 | 0.57 | 0.76 |
| Word | 0.99 | 0.63 | 0.73 |
| Excel | 1.00 | **0.38** | 0.69 |

**H17, recall ≥ 0.85 per format with a gap ≤ 0.10: supported** (the gap is 0.006). Exploratory: Excel precision is the worst. Adding a source row to a sheet is also read as "table rows added", so one real habit creates a false rule as a side effect.

### Noise sensitivity (exploratory, D = 8, p_noise 0.5)
Recall 0.99, precision 0.50, AUC 0.61. Doubling the noise mostly hurts ranking.

### Remedy R1 on fresh seeds 1000–1039. Result: rejected.
| D | Recall, current → R1 | Precision, current → R1 |
|---|---|---|
| 4 | 0.96 → 0.96 | 0.72 → 0.78 |
| 8 | 1.00 → 1.00 | 0.58 → **0.67** |
| 16 | 1.00 → **0.86** | 0.46 → 0.74 |
| 32 | 1.00 → **0.90** | 0.36 → 0.78 |

The adoption rule needed precision ≥ 0.7 at every D *and* a recall loss ≤ 0.05. Precision misses at D = 8, and recall falls by 0.10–0.15 at D = 16 and 32. **R1 is not adopted, and the current rule stays the default for now.**

**Why, from the per-habit misses:** R1's bar counts *all* deliverables. A habit that can only occur in one format, such as Excel number formats in a firm whose deliverables are mostly decks, never reaches 25% of all deliverables. The direction test (b) works, because contradictory cut and expand pairs largely disappear. The share test (a) is aimed at the wrong denominator.

### Exploratory finding: slide alignment confuses similar slides
"Slide added" and "slide removed" appear as false rules in 45 firms each, and most V1 misses are retitled slides. The generated units use the same templates ("EV of € … implies …"), as a bank's pages often do. When a title changes, the text-similarity pass in `versions.align` can pair a slide with a *different* similar slide before the position pass runs. That splits one real edit into spurious edits. This is a pipeline weakness worth a fix, tested below.

### Next (pre-registered here, before any run)
**R2:** R1 with two changes:
- (a′) the share is computed over **eligible deliverables only**: those whose format can show the pattern. Format changes count only for Excel; slide and shape patterns only for PowerPoint. The bar is max(2, ⌈0.25·eligible⌉).
- (c) an Excel "table: rows added/removed" edit on the same sheet and step as a "text: source line added" edit is not counted. It is the same change seen twice.

The direction test (b) is unchanged. Same adoption rule as R1, on **new fresh seeds 2000–2039**.

**A1 (alignment):** when two versions have the same number of slides, the position pass runs before the text-similarity pass.
- Test: V1 title misses fall by at least half, and "slide: added/removed" false rules fall by at least half, on seeds 2000–2039, against the current alignment.
- Existing alignment unit tests must still pass.

**Amendment A1′ (2026-12-20, before any A1 run; no A1 data exists):** the alignment diagnosis above was wrong. A unit test of exactly that scenario (`test_align_retitled_templated_slide_stays_in_place`) passed on the current code. Inspecting one affected firm (main seed 4, deliverable 2) showed the real cause: **repeated titles**. Two sections were both titled "Precedent transactions". When one was retitled, the exact-title pass paired the other with the *first* old section of that name, not the nearest, which turned one retitle into a spurious removed plus added. A1 as registered (position before text similarity) would not change this. **A1′ replaces it:** within each alignment pass, ties go to the nearest position (`test_align_repeated_titles_pair_with_the_nearest_slide`). The targets are unchanged: on seeds 2000–2039, V1 title misses fall by at least half, and "slide: added/removed" false rules fall by at least half, against the old alignment on the same seeds.

### A1′, nearest-position tie-break in alignment. Result: supported.
Seeds 2000–2039, D ∈ {4, 8, 16, 32}, the same generated firms under the old and the new alignment:

| Measure | Old alignment | A1′ | Change |
|---|---|---|---|
| Missed topic-to-sentence titles | 166 | 18 | −89% |
| "Slide added/removed" edits per firm | 1.99 | 0.14 | −93% |
| Slide added/removed as false rules | 44 firms each | not in the top 10 | – |

Both targets (fall by at least half) are met. V1 at D = 8 went from 0.952 to 0.986. A1′ is kept in `versions.align`.

### R2, share over eligible deliverables, direction test, and the source row counted once. Result: adopted.
Seeds 2000–2039 were fresh for R2. They are the same firms as the A1′ test, run with the new alignment:

| D | Recall, current → R2 | Precision, current → R2 | Precision ≥ 0.7? | Recall loss ≤ 0.05? |
|---|---|---|---|---|
| 4 | 1.00 → 1.00 | 0.70 → 0.79 | yes | yes |
| 8 | 1.00 → 1.00 | 0.60 → **0.80** | yes | yes |
| 16 | 1.00 → 0.96 | 0.48 → 0.78 | yes | yes (0.045) |
| 32 | 1.00 → 0.96 | 0.41 → **0.90** | yes | yes (0.040) |

All conditions hold, so **R2 is the default** (`standard.rules_from`). On 40 of these firms, the product function returns exactly the rules of the tested R2.

**What R2 does not fix:**
- Ranking AUC among the rules that remain is 0.64–0.77, so the *order* of a partner's rule list is still only weakly informative.
- Precision is 0.78–0.90, not 1. The remaining false rules are mostly cut text, table cells edited and reworded.
- Precision no longer falls with firm size; it rises from 0.79 to 0.90. H18's problem was the fixed bar, and R2's share bar removes it.

**Where this leaves the pipeline:** across 560 generated firms, it recovers at least 96% of planted habits, from 4 to 32 deliverables and in all three formats. With R2, about 4 out of 5 rules a partner reads are real habits. These are synthetic histories; the real test is a partner reading a real firm's rules.

## Ranking remedy R3 (pre-registered 2026-12-20, before any R3 code was written or run)
**Problem.** Under R2 the rule list is ordered by `sum_grade`, and ranking AUC among the adopted rules is only 0.64–0.77. `sum_grade` mixes three things: how often a pattern recurs, how good each edit is, and how many deliverables *could* show it. A habit only Excel can show (number formats) is summed over a third of the deliverables, while a text noise pattern is summed over all of them. And one deliverable recorded as tracked changes yields one edit per paragraph, which inflates volume without saying anything about habit.

**Signals the real pipeline has** (nothing new is invented): per rule `deliverables`, `edits`, `sum_grade`, `mean_grade` (the product of the five grade factors: author role, survival to the final version, a linked comment, recurrence, recency), and the eligible deliverables already used by R2's share bar. In the simulator, author role and recency carry no information about planted versus noise; survival (noise is undone with probability 0.3) and linked comments (0.3 for planted against 0.1 for noise) do.

**Variants.** All keep R2's rule *set* unchanged and only reorder it. Ties break by `sum_grade`, then by pattern name.
- **R3a, share:** rank by `deliverables / eligible`, the share of the deliverables that can show the pattern.
- **R3b, mean grade:** rank by `mean_grade`, the quality per edit with volume removed.
- **R3c, density:** rank by `sum_grade / eligible`, today's score corrected only for eligibility.

**Data.** Fresh seeds 3000–3039, D ∈ {4, 8, 16, 32}, mixed formats, p_noise 0.25, current pipeline (R2 rules, A1′ alignment). These seeds have never been run.

**Primary metric.** Ranking AUC, as defined above: over the rule list in its order, the share of (planted, false) rule pairs in which the planted rule comes first; per firm, over firms with at least one of each. Baseline = the same rules in `sum_grade` order, on the same firms.

**H23, ranking remedy.** A variant is **eligible for adoption** only if all of these hold:
1. Its rule set equals R2's on every firm (so precision and recall are unchanged by construction). If not, the variant is void as an implementation error.
2. At each D ∈ {8, 16, 32}, the mean per-firm paired gain (variant AUC − baseline AUC) has a bootstrap CI (4000 resamples of firms, seed 0) whose lower bound is above 0. The CI is 98.33% (Bonferroni over three variants).
3. At D = 4 the same CI's upper bound is not below 0 (not significantly worse at small firms).

If more than one variant is eligible, the one with the largest mean gain over all firms at D ∈ {8, 16, 32} together is adopted. If none is, `sum_grade` stays the default and the result is reported as a rejection.

**Secondary (descriptive, no decision):** whether the adopted variant reaches H16's bar of AUC ≥ 0.85 at D = 8.

**Predictions, written now:** R3a and R3c improve on the baseline, R3a the most; R3b does not, because two of its five factors are pure noise in the simulator and recurrence is already capped at D ≥ 8.

**If adopted:** the variant becomes the order in `standard.rules_from`, test first, with `uv run pytest -q` green.

### R3, ranking remedies. Result: R3a adopted, R3c also eligible, R3b rejected (appended 2026-12-20; nothing above was edited)
Run: `scripts/rule_recovery.py r3`, then `scripts/rule_recovery_report.py r3`. 160 fresh firms (seeds 3000–3039). V1 at D = 8: 0.987, passed. Condition 1 of H23 held for all three variants: the driver asserts the same rule set on every firm, and no assertion failed. AUC is over the firms with at least one planted and one false rule. Gain is the paired gain over `sum_grade`, with a 98.33% bootstrap CI.

| D | Firms | Baseline AUC (`sum_grade`) | R3a, share | R3b, mean grade | R3c, density |
|---|---|---|---|---|---|
| 4 | 23 | 0.580 | 0.635, gain +0.056 [−0.043, +0.152] | 0.646, +0.066 [−0.111, +0.251] | 0.604, +0.024 [−0.014, +0.072] |
| 8 | 36 | 0.648 | **0.750**, +0.102 [+0.034, +0.177] | 0.684, +0.036 [−0.080, +0.163] | 0.692, +0.044 [+0.005, +0.084] |
| 16 | 21 | 0.707 | **0.802**, +0.095 [+0.019, +0.179] | 0.689, −0.018 [−0.233, +0.188] | 0.779, +0.071 [+0.025, +0.118] |
| 32 | 23 | 0.671 | **0.820**, +0.149 [+0.050, +0.248] | 0.657, −0.014 [−0.204, +0.175] | 0.793, +0.122 [+0.070, +0.178] |

- **R3a, share of eligible deliverables: eligible for adoption.** Its gain is above 0 at D = 8, 16 and 32, and it is not worse at D = 4. Mean gain at D ≥ 8 is +0.114.
- **R3c, density: also eligible**, with a mean gain of +0.074. That is smaller, so by the pre-registered tie rule it is not adopted.
- **R3b, mean grade: rejected.** No CI excludes 0, and the point estimates are negative at D = 16 and 32. That matches the prediction: quality per edit, without recurrence, does not separate habits from noise here.
- **H23: supported for R3a.** By construction, precision and recall are those of R2 on the same firms. At D = 4, 8, 16 and 32, recall is 1.00, 1.00, 0.94 and 0.95, and precision is 0.81, 0.75, 0.88 and 0.89.
- **Secondary:** R3a does **not** reach H16's bar of 0.85 at D = 8 (0.750). Ranking is better, but it is still far from reliable.
- The predictions were right in direction and order (R3a > R3c > baseline; R3b not better).

**Default changed:** `standard.rules_from` now ranks by share of eligible deliverables, then `sum_grade` (`test_rules_ranked_by_share_of_eligible_deliverables_then_sum_grade`, written red first). On all 160 R3 firms, the product function returns exactly the tested R3a order. One older test asserted the old `sum_grade` order (`slide: added` first when `min_deliverables=1`). It now asserts the new order.

**Not tested:** whether a partner finds the new order more useful. The only check here is planted versus false rules in synthetic firms, where author role and recency carry no signal by design.

**Label note (2026-12-20):** this study's ranking hypothesis was first numbered H21. The benchmark log had already used H21 for an unrelated colour test, so it is renumbered **H23** here. Only the label changed; no rule, threshold or result did.
