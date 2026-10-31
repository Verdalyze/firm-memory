# Research log: is the benchmark measuring what it claims?

Status: **pre-registered** 2026-12-19, before experiments E1–E3 were run. The hypotheses, metrics and decision rules below were committed before any result was seen. Results are appended in a later commit, and the rules are not edited after that.

## Context
The benchmark (DESIGN.md, ADR 0005) scores a generated slide against the banker's real slide on four separate scores: pair preference, AI-look probability (p_ai), content rubric and design flaws. All four are model-judged (Opus). Before claiming that the benchmark pack improves slides, we need to know whether these judges are reliable and valid, and how much a run varies by chance.

Existing data (runs on 12 tasks: no pack, pack v3, pack v4; judge Opus), analysed with `firm_memory.analysis`:
- Pair position consistency: 1.00 / 1.00 / 0.92 (the verdict holds when A and B are swapped).
- p_ai AUC, candidate vs real: 0.99 / 0.93 / 0.99. The judge separates AI slides from real ones almost perfectly.
- Pack v3 vs no pack, p_ai of the candidate: −0.117, 95% bootstrap CI [−0.246, 0.002], sign test p = 0.73 (5 down, 3 up). **Not significant.**
- Pack v4 vs no pack, flaws per candidate: +2.0, CI [1.25, 2.83], sign test p = 0.001 (11 up, 0 down). **The pack reliably adds judged flaws.**
- Candidates beat the real banker slide in 9 of 12 pairs in every condition. That is implausible if the pair judge measures banker-grade quality.

## Hypotheses and decision rules

**H1: Noise floor.** Two runs with an identical configuration (Sonnet, no pack) differ on mean p_ai(candidate) by less than half the observed v3 effect.
- Test: E1, a replicate no-pack run, judged identically. Report the paired difference with a bootstrap CI.
- Decision: if |replicate − original| ≥ 0.058 (half of 0.117), the v3 effect is indistinguishable from run noise. Pack claims then need more tasks or multiple runs per condition.

**H2: Pair-judge validity.** If the pair judge measures banker-grade quality, slides with wrong numbers should lose.
- Test: E2. Take the no-pack candidates and corrupt every figure in the visible text, scaling each by a factor drawn from [0.6, 0.8] ∪ [1.25, 1.5] with formatting kept. Re-render and re-judge the pair and content scores against the real slide.
- Prediction if valid: the candidate's pair score (+1 win, 0 tie, −1 loss) drops by at least 0.5 on average, and the content rubric drops by at least 0.2.
- Decision: if the pair score drops by less than 0.5, the pair judge rewards appearance rather than correctness. It must not be reported as "banker-grade"; it will be relabelled ("visual preference") and correctness will come from the content rubric only. If content drops by less than 0.2, the rubric does not check figures and must be revised.

**H3: Flaws track density.** The judged flaw count rises with the number of words on a slide.
- Test: E3, no new runs. Spearman ρ between word count and flaw count over all judged slides (real and candidate, all three runs).
- Decision: if ρ ≥ 0.4, raw flaw counts penalise the density bankers use. Flaws are then reported per 100 words as well as raw, and the pack's flaw increase (above) is re-assessed on the normalised score.

**H4: Statistical power.** With the observed effect and spread, how many tasks does a sign test at α = 0.05 need to detect the v3 p_ai effect with 80% power?
- Test: paired-difference simulation (bootstrap the observed per-task differences, resample n tasks, count rejections).
- Decision: sets the task count for any future pack claim.

## Not yet pre-registered (later)
H5, ablation: does the "AI habits to avoid" section carry the p_ai effect? Run after H1 and H4 set the noise floor and sample size.

## Addendum A (pre-registered 2026-12-19, after E2 and before E2b)
E2's corruption also made slides internally inconsistent: one figure got different new values in different places, and labels no longer match their bars. The judge sees only images, not the source facts. Its rejection of corrupted slides could therefore come from incoherence rather than from wrong numbers.

**H2b: The pair judge detects wrong but internally consistent figures.**
- Test: E2b, as E2 but each distinct figure string maps to one new value everywhere it appears (`perturb_run(kind="figures-consistent")`). Bar geometry still does not move.
- Prediction and decision:
  - If the pair score drops by at least 0.5 versus the original no-pack run, the judge reacts even to coherent errors. This is probably through bar/label mismatch, since it has no access to the facts.
  - If the drop is below 0.5, the pair judge cannot detect factual error. Correctness then rests solely on the content rubric, which sees the facts. The report must state that the pair score measures presentation and coherence, not accuracy.

## Results (appended 2026-12-19; nothing above was edited)
Analyses: `firm_memory.analysis` (paired per-task differences, 95% bootstrap CI over tasks, exact sign test). Judge: Opus. Generator: Sonnet. Original task set: 12 tasks, 2 deals, 5 banks.

### H1: noise floor. Result: the v3 effect is within noise.
- E1 replicate no-pack run (11 tasks; 1 generation failure) against the original no-pack run: p_ai(candidate) −0.060, CI [−0.115, −0.007], sign p = 0.34.
- |−0.060| ≥ 0.058, so by the pre-registered rule **the v3 effect (−0.117) is indistinguishable from run-to-run noise.**
- Pack v3 against the replicate: −0.067, CI [−0.207, 0.06].
- Method finding: two identical configurations give a difference whose task-bootstrap CI excludes 0. **Bootstrapping over tasks understates the uncertainty**, because each run adds its own sampling variance. Pack claims therefore need several runs per condition, with run treated as a unit of variance.

### H2: pair-judge validity (incoherent corruption). Result: valid.
E2 corrupted the figures of the no-pack candidates.
- Pair score: −1.50, CI [−2.0, −1.0], 0 up / 9 down. The candidate lost to the real slide on all 12 tasks; the original had won 9.
- Content rubric: −0.446, CI [−0.52, −0.38], 12/12 down.
- Both drops pass their thresholds (0.5 and 0.2). **The judges react to wrong figures.**
- Unexpected: p_ai rose by 0.34 on 12 of 12 tasks. **The "looks AI-made" score is not pure style**: it also reacts to errors and incoherence. This must be stated wherever p_ai is reported.
- Caveat that motivated Addendum A: the corruption was incoherent. H2b tests coherent errors.

### H3: flaws track density. Result: supported.
- Spearman ρ between words and judged flaws = 0.52 over 48 slides; 0.57 for candidates only and 0.51 for real slides only. This is above the 0.4 threshold.
- The pack makes slides denser: v3 +58 words, CI [35, 81], 11/1; v4 +76 words, CI [47, 107].
- Normalised flaws per 100 words:
  - **v3: +0.24, CI [−0.03, 0.52], 7/5. Its extra flaws are explained by density.**
  - **v4: +0.40, CI [0.22, 0.61], 12/0. v4 is worse even per word, so v4 is rejected.**
- Rule applied: flaws are reported raw and per 100 words from now on.

### H4: power. Result: the sign test is the wrong primary test.
- Resampling the observed v3 per-task differences gives sign-test power of 0.06 at n = 12, 0.23 at n = 48 and 0.49 at n = 100.
- The effect is concentrated: 4 tasks drop by at least 0.3 and the rest sit near 0. A sign test throws that magnitude away.
- Exploratory, not pre-registered: power with "bootstrap CI excludes 0" is 0.48 at n = 12, 0.82 at n = 24 and 0.98 at n = 48. It ignores run variance (see H1), so it is optimistic.

### Conclusions so far
1. The Opus judges are reliable: position consistency ≥ 0.91, and p_ai separates real from AI slides with AUC 0.93–1.00. They are sensitive to figure errors.
2. **No pack effect has been shown.** The earlier headline "pack lowers looks-AI 0.59 → 0.48" is withdrawn: it is within run noise.
3. Pack v4 is worse than no pack on flaws per word. It is rejected.
4. A confirmatory experiment needs at least 24 tasks, several runs per condition, and run-level analysis. It is pre-registered separately.

## Addendum B (pre-registered 2026-12-19, before E4)
**Exploratory observation (not a test):** the judge's free-text "tells", grouped by keyword (regexes in the commit), per slide:

| Tell group | No pack (23 slides, 2 runs) | v3 (12) | Real (12) |
|---|---|---|---|
| Medium (HTML/web/uniform/template render) | 1.57 | 1.25 | 0.17 |
| Headline / action title | 0.52 | 0 | 0 |
| Stat strip / KPI callouts | 0.61 | 0 | 0 |
| Self-explaining text / meta footnotes | 0.87 | 0.42 | 0 |

The pack removes the habits it names. The dominant remaining tell is the rendering medium, which no style pack can address.

**H6: The residual AI look is driven by the HTML render.**
- Test: E4. Re-render the v3 candidates unchanged in content but with PowerPoint-default styling (`perturb_run(kind="office-css")`: Arial; no letter-spacing, forced caps, rounded corners, shadows or background images). Re-judge.
- Predictions, against the v3 run:
  - medium tells per slide drop by at least 0.5;
  - mean p_ai(candidate) drops by at least 0.12, which is twice the run-noise floor of 0.06 from H1, because this change is deterministic and involves no regeneration.
- Decision:
  - If both hold, the benchmark's HTML medium inflates p_ai. The benchmark should render with Office-like defaults, or better, generate .pptx, before pack effects on p_ai are judged.
  - If neither holds, the "medium" tells are a rationalisation rather than a cause, and p_ai is driven by something else.

### H2b: coherent wrong figures. Result: supported.
E2b corrupted figures consistently: one new value per distinct figure.
- Pair score: −1.50, CI [−2.0, −1.0]. The candidate lost on 12 of 12 tasks.
- Content rubric: −0.465, CI [−0.53, −0.40], 12/12 down.
- p_ai: +0.33, 12/12 up.

The effect is the same size as with incoherent corruption, so the drop of at least 0.5 holds.

**Mechanism, found by reading the prompts rather than from data:** the pair judge sees the candidate next to the real slide, so it can check figures against the answer key. The content rubric is written from the proxy facts. Both scores therefore measure correctness *relative to the reference*. E2b does not show that the judge would catch a wrong figure with no reference. That is irrelevant to the benchmark, where a reference is always present, but it matters for any reference-free use, such as checking a firm's own drafts. **Rule:** do not use the AI-look or pair judges as standalone fact-checkers.

## Addendum C: confirmatory experiment C1 (pre-registered 2026-12-19, before any C1 run)
H1 and H4 showed that the 12-task result cannot support any pack claim. C1 is designed from those findings.

- **Tasks:** 30 approved tasks, 8 deals and 9 banks: the 12 originals plus 18 new tasks from the 6 deals of 2025. Train/test separation was checked: pack v3 was trained on 6 companies, none of which is among the 8 test companies.
- **Conditions:** no pack against pack v3. v4 is excluded because it was rejected under H3. Generator Sonnet, judge Opus.
- **Replication:** 2 fresh runs per condition. Earlier runs are not reused.
- **Unit and test:**
  - each task's score is the mean over its 2 runs per condition;
  - the effect is the mean over tasks of (v3 − no pack);
  - the 95% CI comes from a two-level bootstrap: resample tasks, then resample runs within each task;
  - the sign test is reported as secondary.
- **Primary metric:** p_ai(candidate), predicted to go down.
- **Guard metrics:** content, which must not fall by more than 0.05 (two-level CI lower bound above −0.05), and flaws per 100 words, which must not rise (CI upper bound below +0.3). The guards exist because H2 showed that p_ai also responds to errors: a lower p_ai is worth nothing if correctness falls.
- **Decision:**
  - The pack's "looks less AI-made" effect is **confirmed** only if the primary CI excludes 0 and both guards hold.
  - If the CI includes 0, the claim is **dropped** from the README and the pack is described as a style guide with no measured effect.
  - Results are reported separately for the 12 original and 18 new tasks, as exploratory, to check transfer to unseen deals.

**Amendment C.1 (before any C1 data existed):** Addendum C said runs would be resampled "within each task". The unit test of that procedure (`test_hier_paired_widens_with_run_noise`) showed it averages run noise away. A run's noise is shared by all tasks in that run, which is the same underestimate H1 found. C1 therefore resamples runs once per bootstrap replicate, shared across tasks (runs crossed with tasks), and then resamples tasks. Nothing else changes.

### H6: the residual AI look is driven by the HTML render. Result: rejected.
E4 restyled the v3 candidates to PowerPoint defaults with the content unchanged, and compared them against the v3 run:
- Medium tells per slide: 1.25 → 1.08. The drop is 0.17, below the predicted 0.5.
- p_ai(candidate): −0.056, CI [−0.119, 0.001], 4 down / 3 up. The drop is below the predicted 0.12 and within the run-noise floor.
- Pair score: unchanged on all 12 tasks. Content: −0.052, CI [−0.10, 0.00]. Arial changes text fit, which may explain the content drop; this is not tested.

**Conclusion:** neither prediction holds. Swapping font and styling is not what makes the judge see AI. By the pre-registered rule, the "HTML/template" tells are better read as a rationalisation than as the cause.

**Limit:** E4 changed styling only. Layout geometry (grid alignment, spacing, element sizes) stayed HTML-made. A native .pptx render is untested. The claim rejected is only "styling drives p_ai", not "the medium drives p_ai".

**Execution note C1 (before any v3 result existed):**
- The first C1 batch generated and judged both no-pack runs: `sonnet-nopack-20261219231317` and `…232801`. Both judges were healthy: position consistency 0.93 and 0.97, p_ai AUC 0.99 and 1.00.
- The two v3 runs never started: zsh passed `--pack xbank-v3` as one argument.
- The v3 arm was relaunched straight away. The consequence is that the arms ran one after the other instead of interleaved. Same model, same day, same judge; a time-of-run effect cannot be ruled out, and it is noted as a limit.

**A/A check at 30 tasks (C1 no-pack run 1 against run 2; a null comparison, not a hypothesis test):** `firm-memory bench compare --a sonnet-nopack-20261219231317 --b sonnet-nopack-20261219232801`

| Metric | Difference | CI |
|---|---|---|
| p_ai | +0.042 | [−0.011, +0.094] |
| Content | −0.003 | [−0.030, +0.024] |
| Flaws per 100 words | +0.02 | [−0.15, +0.20] |
| Pair | −0.03 | [−0.23, +0.17] |

All four intervals include 0. The 12-task replicate's p_ai CI had excluded 0 (H1), so the larger task set behaves as expected under the null. Run noise on p_ai is still about 0.04, which is why C1 keeps 2 runs per arm.

## Addendum D (pre-registered 2026-12-19, before E5)
**H7: Judge noise is at least half of the run-to-run noise on p_ai(candidate).**
- **E5:** re-judge C1 no-pack run 1 with identical HTML (`firm-memory bench perturb sonnet-nopack-20261219231317 --kind rejudge`), with a fresh Opus pass.
- **Estimator:** per-task mean squared difference (MSD).
  - MSD between original and rejudge = 2σ²_judge.
  - MSD between C1 no-pack run 1 and run 2 = 2(σ²_gen + σ²_judge).
  - Judge share = MSD_rejudge / MSD_runs, over the 30 tasks, with a 95% bootstrap CI over tasks.
- **Decision:**
  - If the share is at least 0.5, further experiments average 2 or more judge passes per slide. This is cheaper than regenerating.
  - If it is below 0.5, generation noise dominates, and the number of runs per condition is what must grow.
- Also reported, with no prediction: the same share for content and for the pair score.

## Addendum E (pre-registered 2026-12-19, before E6)
**H8: The content rubric measures what bankers show. Real slides meet at least 0.8 of their own rubric.**
- Motivation: the packs make slides denser (H3), and content rose with them. A rubric written from the full proxy facts could reward cramming in figures the real slide leaves out.
- **E6:** score every real slide of the 30 tasks with the unchanged content prompt and judge (Opus), using `scripts/real_content.py`.
- **Decision:**
  - If the mean real-slide content is at least 0.8, the rubric is valid as a ceiling.
  - If it is below 0.8, the rubric rewards inclusion beyond house practice. Content is then reported only as candidate minus real on the same task, and a pack's content gain is not counted as a quality gain unless it comes without a density increase.
- Also reported, exploratory: per-task Spearman ρ between real-slide word count and real-slide content.

### H8: real slides meet at least 0.8 of their rubric. Result: rejected.
E6 scored the 30 real slides with the unchanged content prompt and Opus.
- Mean real-slide content: **0.62**, CI [0.55, 0.70]. 21 of 30 real slides fall below 0.8; the lowest scores 0.29.
- Original 12 tasks: 0.76. New 18 tasks: 0.53. The new rubrics are stricter still.
- Spearman ρ between real-slide words and content: 0.24.
- C1 no-pack candidates against the real slide on the same task: +0.026, CI [−0.07, 0.13]. The AI candidates "match" the banker on content.

**Why:** the items real slides miss ask for material the bank put on other slides of the deck, or left in the proxy prose:
- implied per-share values next to a comps table;
- the rationale for a selected range;
- data sources and as-of dates;
- DCF assumptions on a football field.

The rubric was written from the whole proxy section, so it measures **coverage of the proxy section, not the quality of this slide**. It rewards cramming, exactly the density effect seen in H3.

**Decision (pre-registered rule):**
- content is reported only relative to the real slide on the same task;
- a pack's content gain does not count as a quality gain unless density does not rise.

**Fix, decided after seeing the data and labelled as such: calibrated content.** A candidate is scored only on the rubric items its real slide meets. This anchors the rubric in house practice. Raw content stays reported for continuity.

**C1:** its pre-registered content guard is applied as written. Calibrated content is reported next to it as exploratory.

### H7: judge noise is at least half of run-to-run noise on p_ai. Result: supported (point estimate), imprecise.
E5 re-judged C1 no-pack run 1 with identical HTML and a fresh Opus pass. Position consistency was 0.97 and AUC 1.00. Judge share = MSD_rejudge / MSD_runs, with a 95% CI over tasks:

| Metric | Judge share | CI | Reading |
|---|---|---|---|
| p_ai(candidate) | **0.57** | [0.32, 1.00] | about half the noise is the judge |
| Content | 0.68 | [0.24, 1.51] | mostly the judge |
| Flaws | 0.50 | [0.30, 0.79] | half and half |
| Pair | 0.27 | [0.00, 1.50] | mostly generation |

**Decision (pre-registered rule, on the point estimate 0.57 ≥ 0.5):** future experiments average at least 2 judge passes per slide for p_ai, content and flaws. This is cheaper than regenerating. The pair score needs more generation runs instead.

**Caveat:** the CI on the p_ai share spans 0.32–1.00. The data cannot rule out generation noise being the larger part, so the rule rests on a point estimate. That is stated wherever it is relied on.

**C1:** it uses one judge pass per run, as pre-registered. Its analysis is unchanged. Adding rejudge passes to the C1 runs would be a design change, so it would only be reported as exploratory.

## Addendum F (pre-registered 2026-12-20, before E7)
**H10 (from PresentBench, see related-work):** judging each rubric item in a separate call gives the same content score as the single-call rubric, within 0.05.
- **E7:** for the 30 candidates of C1 no-pack run 1, ask Opus each rubric item alone (`scripts/per_item_content.py`, the same image, one criterion per call).
- **Estimator:** mean over tasks of (per-item score − single-call score), with a 95% bootstrap CI. Also item-level agreement: the share of items given the same verdict.
- **Decision:**
  - If the CI lies inside [−0.05, +0.05], the single-call rubric stays.
  - If the CI lies wholly outside that band, the format biases the score. The benchmark switches to per-item judging, and earlier content results are flagged as format-dependent.
  - Otherwise the result is inconclusive and is reported as such.

### C1: confirmatory test of pack v3 against no pack (30 tasks × 2 runs per arm). Result: not confirmed (a guard failed).
Runs:
- no pack: `sonnet-nopack-20261219231317`, `…232801`;
- v3: `sonnet-xbank-v3-20261219234352`, `sonnet-xbank-v3-20261220000113`.

All four judge passes were healthy: position consistency 0.93–0.97, p_ai AUC 0.985–0.999. Two-level bootstrap (`firm-memory bench compare`):

| Metric | v3 − no pack | 95% CI | Pre-registered condition | Held? |
|---|---|---|---|---|
| **p_ai(candidate)** (primary) | **−0.089** | [−0.168, −0.007] | CI excludes 0 | yes |
| Content (guard) | +0.009 | [−0.020, +0.037] | lower bound > −0.05 | yes |
| **Flaws per 100 words** (guard) | **+0.146** | [−0.055, **+0.348**] | upper bound < +0.3 | **no** |
| Calibrated content (exploratory, H8) | +0.031 | [−0.016, +0.076] | – | – |
| Pair (exploratory) | −0.167 | [−0.400, +0.067] | – | – |

**Verdict under the pre-registered rule: not confirmed.** The pack lowers the judged AI look, but a rise in flaws per word cannot be ruled out, so the claim "the pack makes slides look less AI-made" is **not** made without that qualification.

Secondary analyses, as pre-registered (task means over runs):
- sign test, p_ai: 20 of 30 down, p = 0.10;
- words: 25 of 30 up, p < 0.001, about +52 words;
- raw flaws: 20 up and 7 down, p = 0.019.

Transfer check (exploratory):

| Subset | p_ai | Words |
|---|---|---|
| Original 12 tasks | −0.070, CI [−0.20, +0.05] | +52 |
| New 18 tasks, from unseen deals | **−0.101, CI [−0.19, −0.01]** | +52 |

The effect is no smaller on deals the pack never saw.

**Interpretation:** pack v3 trades a less AI-looking slide for a denser one. Density is the cost found in H3, and here it shows again: about 50 more words and more raw flaws. The obvious next test is whether a word budget keeps the p_ai gain without the density cost (H12).

**Limits:**
- the arms ran one after the other (execution note C1);
- one judge pass per run (H7 suggests 2);
- one judge family;
- no human validation (G1 in related-work).

## Addendum G (pre-registered 2026-12-20, before any v3b run)
**Observation that motivates the test:** v3 candidates overshoot the pack's own density guidance. Their median is 395 words and 82% exceed 350, against 352 words and 50% for no pack. The real-slide median over the 30 tasks is 308. Two lines of the pack ask for 250–350 words and call a dense page normal.

**H12: a word ceiling keeps the p_ai gain without the density cost.**
- **Manipulation:** pack v3b is identical to v3 except those two density lines. They become "stay at or under 320 words; cut before you crowd". The pack itself is private; the diff is exactly those 2 lines.
- **Runs:** 2 fresh v3b runs, 30 tasks, Sonnet generator, Opus judge, one judge pass each, so it stays comparable with C1. They are compared with the C1 no-pack runs, which are reused. The time-order confound is noted.
- **Manipulation check (must pass, or H12 is void):** words(v3b) − words(v3), CI upper bound below −30.
- **Primary:** the C1 rule applied to v3b against no pack. The p_ai CI must exclude 0 in the negative direction; the content guard needs a lower bound above −0.05; the flaws-per-100-words guard needs an upper bound below +0.3. All three must hold for **confirmed**.
- **Secondary:** v3b against v3 on p_ai. If p_ai rises by more than 0.05 with a CI excluding 0, the density itself is part of what looks human to the judge.

### H10: per-item rubric calls give the same content score as one call. Result: supported.
E7 judged 425 rubric items, each alone, for the 30 candidates of C1 no-pack run 1. There were 0 failures.
- Per-item minus single-call content: **+0.002, CI [−0.024, +0.031]**, which lies inside ±0.05. Per-item scored higher on 9 tasks and lower on 8.
- Means: per-item 0.651, single call 0.649.
- Item-level agreement:

| Comparison | Agreement |
|---|---|
| Per-item vs single call | 0.90 |
| Single call vs its own rejudge (E5), the test-retest baseline | 0.96 |

**Decision (pre-registered):** the single-call rubric stays. The format moves individual verdicts slightly more than re-asking does, but not the score. PresentBench's gain from per-item calls does not replicate here at the score level. Our rubrics have about 14 items against their 54, which plausibly explains why: a lighter load per call.

## Addendum H: human validation protocol (pre-registered 2026-12-20; needs a human rater, not yet run)
**Why this is now the most important open test:** the Opus pair judge prefers the AI candidate over the bank's own slide on **25 of 30** tasks (C1 no-pack run 1; 3 losses, 2 ties). Its test-retest agreement on the pair verdict is 0.90 (E5). A judge that consistently prefers AI slides to the banker's real slides is either right or biased, for example toward clean HTML layouts or toward its own model family (G2). The data so far cannot tell which.

**Protocol:**
- `uv run firm-memory judge --run sonnet-nopack-20261219231317`. The rater sees 30 pairs (A/B order randomised, no labels) and 60 single slides (AI-likelihood 0–100). That is about 45 minutes.
- Rater: someone who has built or reviewed sell-side or M&A decks. Their name is entered only as a rater id, which stays in the git-ignored corpus.
- Analysis: `firm-memory report` (agreement), plus AUC of the human p_ai on candidate against real.

**Hypotheses:**
- **HV1:** human–judge agreement on the pair verdict is at least 0.70. Below that, the pair score is not a proxy for expert preference and is demoted to exploratory.
- **HV2:** the human prefers the candidate on at most 50% of pairs, i.e. the judge's 83% preference is too high. If HV2 holds, the judge has a pro-AI bias, and every pair result above is read as "judge preference", not quality.
- **HV3:** the human AUC on p_ai is at least 0.70. Below that, humans cannot tell these candidates from real slides, and the "looks AI-made" score measures something experts do not see. It is then reported as a judge-side metric only.

## Addendum I (pre-registered 2026-12-20, before E8)
**H13: Image crispness, not the slide, drives part of the judge's preference for AI candidates and part of p_ai.**
- Motivation:
  - the pair judge prefers candidates on 25/30 tasks (Addendum H);
  - H6 showed styling does not drive p_ai;
  - real slides are page images extracted from filings, while candidates are crisp renders. Size and JPEG quality were matched, but sharpness was not.
- **E8:** `firm-memory bench perturb sonnet-nopack-20261219231317 --kind degrade`. Identical HTML; the image is halved, scaled back up and saved at JPEG quality 60, so it looks soft like a filing image (checked by eye on one slide). Re-judged with Opus.
- **Comparison:** against the same run's original judging. The E5 rejudge gives the noise reference: rejudge minus original on each metric.
- **Predictions:** if crispness matters,
  - the pair score falls by at least 0.3 (mean of +1/0/−1 per task), against the rejudge shift;
  - p_ai(candidate) falls by at least 0.10.
- **Decision:**
  - If either prediction holds with a CI excluding 0, all slides are compared at matched sharpness from then on: candidates are degraded before judging. Earlier pair and p_ai results are flagged as crispness-confounded.
  - If neither holds, crispness is ruled out as an explanation of the 25/30 preference.

### H13: image crispness drives the pair preference and p_ai. Result: rejected.
E8 re-judged C1 no-pack run 1 with identical HTML but soft images: half resolution, scaled back up, JPEG quality 60. Position consistency 0.93, AUC 0.99.

| Metric | Degraded − original | Rejudge − original (noise reference) |
|---|---|---|
| Pair | +0.067, CI [−0.07, +0.23] | +0.100, CI [0.00, +0.23] |
| p_ai(candidate) | −0.023, CI [−0.08, +0.04] | −0.002, CI [−0.04, +0.04] |

Neither prediction holds: the pair drop is not ≥ 0.3, and the p_ai drop is not ≥ 0.10. The soft candidates still beat the real slide on **26 of 30** tasks. **Crispness is ruled out** as the explanation of the judge's preference for AI candidates, and of the residual AI look (see also H6 for styling).

Exploratory: degraded images draw more flaws, +0.53, CI [+0.03, +1.03], 15 up / 6 down, against −0.30 for the plain rejudge. The flaw judge partly scores image quality despite being told to ignore it. Flaw counts should therefore only be compared at matched image quality, which the benchmark already does between candidate runs.

**Where this leaves the 25–26/30 preference:**
- not position bias (consistency at least 0.93);
- not styling (H6);
- not crispness (H13);
- not blindness to errors: corrupted candidates lose 12/12 (H2).

What remains is either genuine (the candidates are clearer single slides than board-book pages written for a whole deck) or a model-family preference. Only the human check (Addendum H) can separate the two.

### H12: a word ceiling keeps the p_ai gain without the density cost. Result: not confirmed (the raw-content guard failed).
Runs: v3b `sonnet-xbank-v3b-20261220001951` and `…003513`. Judges healthy: consistency 0.93–0.97, AUC 0.97–0.99.

| Comparison | Result | 95% CI | Rule | Held? |
|---|---|---|---|---|
| Manipulation: words, v3b − v3 | −124 | [−149, −100] | upper bound < −30 | yes |
| **p_ai, v3b − no pack** (primary) | **−0.160** | [−0.226, −0.090] | excludes 0 | yes |
| **Content, v3b − no pack** (guard) | −0.041 | [**−0.078**, −0.008] | lower bound > −0.05 | **no** |
| Flaws per 100 words, v3b − no pack (guard) | +0.012 | [−0.186, +0.206] | upper bound < +0.3 | yes |
| Calibrated content (exploratory) | −0.006 | [−0.058, +0.043] | – | – |
| Words, v3b − no pack | −72 | [−97, −47] | – | – |
| Pair (exploratory) | −0.167 | [−0.43, +0.07] | – | – |

**Verdict under the pre-registered rule: not confirmed.** The raw-content guard failed.

**Reading:**
- The ceiling worked: slides got about 124 words shorter than v3 and 72 shorter than no pack.
- p_ai fell twice as much as with v3.
- Flaws per word no longer rose.
- Raw content fell slightly. By H8, raw content measures coverage of the proxy section, so a shorter slide loses exactly that. Calibrated content, which counts only what the real slide shows, did not fall. It is tempting to swap the guard after the fact, so this is **not** done here. The corrected guard is pre-registered for a fresh test (C2).

**Secondary prediction, reversed:** density did not look human. v3b against v3 on p_ai was **−0.071, CI [−0.145, −0.002]**. Shorter slides look *less* AI-made.

## Addendum J: confirmatory experiment C2 (pre-registered 2026-12-20, before any C2 run)
C2 retests pack v3b against no pack, with every design lesson so far applied **in advance**:
- **Fresh runs:** 2 per arm, all new, launched **interleaved** (no pack, v3b, no pack, v3b). This removes the time-order confound in C1 and H12.
- **Two judge passes per run (H7):** the original pass plus a `-rejudge` pass, averaged per task (`bench compare --with-rejudge`).
- **Content guard on calibrated content (H8):** the CI lower bound must be above −0.05. The guard changed because H8 showed raw content rewards coverage of the proxy section. The change is decided here, before C2's data. H12's raw-content result stands as reported.
- **Primary:** p_ai(candidate), v3b − no pack. The CI must exclude 0 in the negative direction.
- **Flaw guard:** flaws per 100 words, CI upper bound below +0.3.
- **Decision:**
  - All three hold: **confirmed**. The README may say: "a house-style pack with a word ceiling lowered the judged AI look without more flaws per word or less calibrated content, in a pre-registered test". The judge-side caveat stays until the human check (Addendum H).
  - Otherwise: not confirmed, and reported as such.
- Raw content and pair are reported as exploratory.

## Addendum K: a held-out replication set with many more deals (pre-registered 2026-12-20, before any of its tasks exist)
**Problem:** the 30 tasks are concentrated. One deal supplies 10 tasks, three deals supply 18, and 8 deals supply all of them. Bootstrapping over tasks treats the 10 slides of one bank's deck as 10 independent observations, so every interval above is probably too narrow, and every result leans on a handful of bankers' styles.

**Set R (replication):**
- New tasks from deals that are **not** among the 8 benchmark deals and whose companies are **not** in pack v3's training provenance.
- At most **3 tasks per deal**.
- Target: at least 30 tasks from at least 12 deals, from 2024–2026 13E-3 filings with board books.
- Task creation and approval follow the same procedure as the 30 originals: one slide each, with its proxy section and a rubric reviewed before `task approve`.
- R is frozen (task ids listed in `corpus/bench/set-r.txt`) before any generation run on it.

**Test R1-C2:**
- The C2 design is repeated on R: 2 fresh runs per arm, interleaved; 2 judge passes per slide; v3b against no pack.
- Same primary (p_ai) and guards: calibrated content lower bound > −0.05; flaws per 100 words upper bound < +0.3.
- **Decision:** the claim "a word-ceiling house pack lowers the judged AI look without costing content or adding flaws per word" may be made only if **both** C2 and R1-C2 pass. If C2 passes and R1-C2 fails, the effect is reported as specific to the original deals.

**Sensitivity, deal-clustered intervals (applies to C2 and R1-C2, reported next to the pre-registered intervals):** the bootstrap resamples **deals**, then tasks within deals, crossed with runs as before. If a verdict changes under deal clustering, that is stated, and the clustered interval is the one quoted in the README.

**K, first deal-clustered numbers (exploratory, applied to the already-reported H12 runs; `bench compare --by-deal`):**

| Metric | Task bootstrap | Deal-clustered (8 deals) |
|---|---|---|
| p_ai | −0.160 [−0.226, −0.090] | −0.160 [−0.240, −0.052] |
| Calibrated content | −0.006 [−0.058, +0.043] | −0.006 [**−0.104**, +0.056] |
| Flaws per 100 words | +0.012 [−0.186, +0.206] | +0.012 [−0.195, +0.253] |

- The drop in AI look survives clustering.
- The content interval roughly doubles. Under clustering, a guard of "lower bound > −0.05" could not be passed with only 8 deals.
- This is the concentration problem Addendum K describes, measured. Set R's added deals are what can narrow it.

### C2: pack v3b (word ceiling) against no pack, clean design. Result: not confirmed (the content guard failed, by 0.001).
**Design:** fresh runs, launched interleaved: no pack `…20261220005144`, v3b `…011552`, no pack `…014127`, v3b `…020614`. Each run has 2 Opus judge passes, averaged per task. All 8 judge passes have AUC 0.95–1.00 and position consistency 0.83–1.00. The two v3b runs at 0.83 are the lowest seen so far; they are noted but within the range the rules accept.

| Metric | v3b − no pack | 95% CI (pre-registered: task bootstrap, seed 0) | Rule | Held? |
|---|---|---|---|---|
| **p_ai(candidate)** (primary) | **−0.146** | [−0.210, −0.078] | excludes 0, negative | yes |
| **Calibrated content** (guard) | −0.003 | [**−0.0514**, +0.042] | lower bound > −0.05 | **no** |
| Flaws per 100 words (guard) | +0.034 | [−0.160, +0.226] | upper bound < +0.3 | yes |
| Raw content (exploratory) | −0.026 | [−0.062, +0.006] | – | – |
| Pair (exploratory) | **−0.258** | [−0.500, −0.042] | – | – |

**Verdict under the pre-registered rule: not confirmed.** The calibrated-content lower bound is −0.0514, against a bar of −0.05.

**Reading, stated plainly so it is not over-read either way:**
- The miss is 0.0014. The bootstrap's own Monte Carlo error on that bound is about ±0.002 (seeds 1–3 give −0.053, −0.050 and −0.050). The analysis was registered with seed 0, and it is **not** re-run with a friendlier seed. The honest summary: the data cannot rule out a content loss of about 5 points.
- The point estimate of the content effect is essentially zero (−0.003).
- **Deal-clustered (Addendum K):** p_ai −0.146 [−0.238, −0.067], so the drop survives. Calibrated content [−0.074, +0.068] is wider, so the guard fails more clearly.
- **The AI-look effect has now replicated four times.** C1 v3 −0.089, H12 v3b −0.160, C2 v3b −0.146, and each interval excludes 0. It is the most consistent result in this log, but it is judge-side until the human check.
- **New, exploratory:** with v3b the judge prefers the AI slide over the banker's slide less often (pair −0.26, CI excludes 0). Shorter, more banker-like slides look less AI-made, yet win fewer head-to-heads with the judge. This fits the reading in H13: the judge's preference for AI slides may partly be a preference for fuller stand-alone pages. Only the human rating can say which of the two the experts share.

**What follows:**
- The README states the pack effect as "lowers the judged AI look in four runs; a possible small content cost not ruled out".
- Set R (Addendum K) is the next decisive test. It has more deals, so the content interval can narrow enough to settle it either way.

**K, set R frozen (2026-12-20, before any generation on it):**
- 35 approved tasks from 12 deals, 3 per deal (IHS has 2). Ids are in `corpus/bench/set-r.txt`. The original 30 are frozen as `corpus/bench/set-a.txt`; the two sets share no tasks.
- Slide types: 11 football field, 8 DCF, 6 precedent transactions, 5 trading comps, 3 premiums paid, 1 valuation summary, 1 dividend discount.
- Rejected at review: two tasks whose proxy section did not cover the slide.
- **Departures from Addendum K, stated before any data:**
  - The filings run from Aug 2025 to Oct 2026 (none from 2024).
  - 4 decks are not the final board book, though their figures match the proxy: two "preliminary" decks, one dated a day before the opinion, and one valued 13 days earlier.
  - One deal's slides come from the buyer's adviser, not the special committee's.
  - These are accepted as is: R tests generalisation to new deals and bankers, and none of this changes what a candidate slide is asked to show.
- Every run from now on must pass `bench run --tasks <set file>`, because `corpus/bench/tasks` now holds both sets. C2's runs predate set R (each run's `run.json` lists exactly the 30 tasks of set A).

### R1-C2: the C2 design on held-out set R (35 tasks, 12 new deals). Result: passes every pre-registered rule.
**Runs:** no pack `…034445` and `…043831`; v3b `…041114` and `…050511`. Interleaved, each judged twice by Opus. Before analysis, the real slides of set R were scored with the unchanged rubric (`scripts/real_content.py`); calibrated content needs this.

**Judge health:** AUC 0.98–1.00 on every pass. Position consistency was 0.94–0.97 for no pack and 0.71–0.91 for v3b. The first pass on `…041114` (0.71) is the lowest seen in this log; a sensitivity check without it is below.

| Metric | v3b − no pack | 95% CI, task bootstrap (pre-registered) | Deal-clustered (12 deals) | Rule | Held? |
|---|---|---|---|---|---|
| **p_ai** (primary) | **−0.156** | [−0.214, −0.101] | [−0.232, −0.084] | excludes 0 | yes |
| **Calibrated content** (guard) | +0.023 | [−0.0003, +0.046] | [−0.007, +0.055] | lower bound > −0.05 | **yes** |
| Flaws per 100 words (guard) | +0.037 | [−0.115, +0.187] | [−0.165, +0.228] | upper bound < +0.3 | yes |
| Raw content (exploratory) | −0.000 | [−0.031, +0.025] | – | – | – |
| Pair (exploratory) | −0.171 | [−0.479, +0.157] | – | – | – |

**Sensitivity:** if the 0.71 pass is dropped and its run uses its second pass alone, p_ai is −0.159 [−0.217, −0.103] and calibrated content +0.026 [+0.003, +0.048]. The verdict does not depend on that pass.

**Decision under Addendum K:** the combined claim needed **both** C2 and R1-C2 to pass. R1-C2 passes. C2 failed its content guard by 0.0014. **So the combined claim is still not confirmed under the registered rule,** and it is not upgraded after the fact. What can be said:
- The drop in AI look replicated on 12 deals the pack never saw, with a similar size: −0.146 on the original deals and −0.156 on the new ones. This is the fifth experiment in a row whose interval excludes 0.
- On new deals, the pack showed no content cost (the guard passed) and no rise in flaws per word.
- On the original deals, a content cost of up to about 5 points could not be ruled out.

**Exploratory, not pre-registered:** both sets pooled (65 tasks, 20 deals, deal-clustered), with run *i* of each set paired. p_ai −0.151 [−0.210, −0.098]; calibrated content +0.011 [−0.023, +0.047]; flaws per 100 words +0.036 [−0.109, +0.185]. Reported for completeness. It does not replace the registered verdict.

**Still open:** all of this is the AI judge's view. Only the human rating (HV1–HV3) can say whether experts see the same.

## H19: colour is what gives AI slides away (pre-registered 2026-12-20, before any code or data)
**Source:** the user's own reading of AI slides next to real ones. What stands out first is the colouring: the AI's palette, its play of shades, the overall look. H6 changed font and styling, but kept every colour the AI chose, so colour has never been tested.

**Slides:** the existing v3b candidates of one run per set: `sonnet-xbank-v3b-20261220020614` (set A, 30 tasks) and `…050511` (set R, 35 tasks), so 65 tasks and 20 deals. No new generation; only colours change. Text, layout, font and sizes stay identical.

**Interventions (one derived run per set each, `bench perturb --kind`):**
- `palette-real`: the slide's chromatic colours (fills, bars, text, borders; anything not near-grey) are replaced by the palette of **that deal's real slide**. Each AI colour is ranked by how often it is used, and mapped to the real colour with the same rank by pixel area. Greys, black and white are kept.
- `palette-other` (control): the same procedure, but with the palette of a **different deal's** real slide (a fixed rotation of the task list). It separates "the right palette" from "any recolouring".

**Judging:** each derived run is judged twice by Opus and averaged, as in C2. The baseline is the source run's existing two passes, averaged.

**Manipulation check (no judge):** the mean RGB distance between each candidate's top colours and the real slide's top colours must fall under `palette-real`, by at least half. If it doesn't, the hypothesis is not tested and is reported as such.

**Predictions and rules (deal-clustered bootstrap, `--by-deal`, seed 0):**
- **H19a (primary):** `palette-real` − unmodified, p_ai(candidate) ≤ −0.05, and the 95% CI excludes 0. Supported if both hold.
- **H19b:** `palette-real` − `palette-other`, p_ai < 0, with the CI excluding 0. If H19a holds but H19b fails, the effect is "recolouring away from the AI's defaults", not "the firm's own palette".
- **Reported, no rule:** pair, flaws per 100 words, calibrated content (expected unchanged, since the text is identical).

**What a rejection would and would not mean:** this tests the *AI judge's* eye. A rejection would show that colour does not move the AI judge. It would not show that colour does not move bankers; that is what the human rating (HV) is for. A colour arm could be added to it.

**Product link:** if H19a holds, Firm Memory should learn a firm's palette from the theme colours in its own .pptx files and put it in the standard.

**H19, amendment 1 (before any H19 data; one slide rendered and inspected, nothing judged):** rank-by-area mapping is replaced by **nearest lightness, each real colour used once, most-used AI colour first**. On the Soho House slide, the largest real colour by area was a pale background tint. Rank mapping turned the AI's navy text and bars into that tint, so the slide became hard to read, and the judge would have measured legibility rather than colour. **Known limit, stated now:** the AI uses essentially one hue for every role (text, bars, banners). A colour swap maps that hue to one real colour, so H19 tests *the palette*, not *the play of shades*. The real slides' multiple families and light/dark shades cannot be created by recolouring. That part is H20's colour clause.

## H20: depth, a layered chart, is what the AI slides lack (pre-registered 2026-12-20, before any run)
**Source:** the user, reading the Soho House pair. The real slide "looks a lot more worked on", with "a better analysis". It is layered: reference markers (VWAP, analyst average), alternative ranges in dashed outline, two colour families in light and dark shades, numbered methods, a sensitivity callout and an implied-metrics table under the chart. The AI slide is one flat layer of bars. It is consistent with the judge scoring about half the real slide's content as covered.

**Intervention:** pack **v3c** = v3b plus one section, "Analytical depth": the six layering devices above, each to be used only where the facts support it, and two colour families with shades. The pack text is private (corpus/packs).

**Design:** set R (35 tasks, 12 deals), 4 fresh interleaved runs: v3b, v3c, v3b, v3c, each judged twice by Opus and averaged (`scripts/replicate_c2.sh`-style). v3c is compared with the fresh v3b runs; the earlier R1-C2 runs are not reused, so there is no time drift.

**Predictions (deal-clustered bootstrap, seed 0):**
- **H20a (primary): calibrated content, v3c − v3b ≥ +0.05**, with the CI excluding 0. The layers should show more of what the real slide shows.
- **H20b: p_ai(candidate), v3c − v3b < 0**, with the CI excluding 0. Layered pages look more banker-made.
- **Guard: flaws per 100 words, upper bound < +0.3.** Dense layered charts invite wrong numbers.
- **Reported, no rule:** pair, words, raw content.
- **Decision:** v3c replaces v3b as the reference pack only if H20a holds and the guard holds.

**H20, amendment 1 (before any H20 run exists): manipulation check.** Without one, a null result could not tell "depth does not matter" from "v3c did not produce depth". **Layer score** per slide, from the candidate HTML and render, no judge, counting 4 devices (0–4):
1. ≥ 4 distinct chromatic colours in the render (`palette.palette_of`);
2. an implied-metrics table: a `<table>` whose text mentions a premium **and** equity or enterprise value;
3. a dashed overlay: `dashed` in any border or outline style;
4. a marker: a diamond (`rotate(45deg)`, ◆ or ♦) or an SVG polygon or path marker inside the chart area. If this proves undetectable, it is dropped and the score counts 3 devices, which is reported.

**Rule:** mean layer score, v3c − v3b, ≥ +1.0, with the task-bootstrap CI excluding 0. If it fails, H20a and H20b are reported as **untested** (the manipulation failed), not rejected. `scripts/depth_check.py`.

## H21 (descriptive, judge-free; pre-registered before computing): real slides use more colours than AI slides
**Claim:** the user's reading that the AI's "play of colours and shades" is poorer.
**Measure:** the number of distinct chromatic colours (`palette_of`, the same settings as H19) in each real slide and in its v3b candidate (runs `…020614` for set A and `…050511` for set R; 65 pairs, 20 deals).
**Prediction:** real − AI mean difference ≥ +1 colour, with the deal-clustered CI excluding 0.
**Also reported:** the share of AI slides using a single hue (one chromatic colour) against the share of real slides doing so.

### H21 result: rejected (the direction is reversed)
- **Pre-registered measure:** a colour counts as chromatic if its channels differ by ≥ 24. Real slides have 3.37 colours on average, AI slides 4.00. Real − AI = −0.63, deal-clustered CI [−1.30, +0.03], so the predicted ≥ +1 fails.
- 17% of real slides have a single hue; no AI slide does.
- **Rejected:** AI slides do not use fewer distinct colours.

**Exploratory (after seeing the data, not a test):**

| Chromatic threshold | Real colours | AI colours | Real − AI | AI single hue | Real single hue |
|---|---|---|---|---|---|
| 24 (registered) | 3.37 | 4.00 | −0.63 | 0% | 17% |
| 48 | 2.34 | 1.52 | +0.82 [+0.19, +1.48] | 52% | 34% |
| 72 | 1.45 | 0.15 | +1.29 [+0.92, +1.71] | 98% | 55% |

The AI's many "colours" are near-grey tints of one dark navy or slate. Clearly saturated colours are almost absent: 98% of AI slides have none at threshold 72. Real slides use saturated blues, teals and reds. The user's "play of colours" may be **vividness, not count**. This was found after the fact, so it is tested next as H22.

## H22: AI slides lack vivid colour (pre-registered 2026-12-20, before any H20 run exists)
**Data:** fresh slides only, the two **v3b** runs that H20 generates on set R (35 tasks, 12 deals), against their real slides. These slides do not exist yet.
**Measure:** the number of distinct colours whose channels differ by ≥ 72 (`palette_of` with `GREY = 72`, other settings as in H19).
**Prediction:** real − AI ≥ +0.5, with the deal-clustered CI excluding 0. The AI value is averaged over the two runs for each task.
**Secondary (the same data, for v3c):** does v3c's colour-family clause raise the AI count? Reported, no rule; it reads H20's colour clause.

**Observation (2026-12-20, while building `firm-memory deck`; no rule changes):** the shared generation prompt (`generate.TEMPLATE`) has asked every candidate since step 2 for "**dark navy text and headings, one accent colour**". So the muted single-navy palette found in H21's exploratory table, and tested in H22, is at least partly **instructed by the benchmark itself**, not a free habit of the model. Consequences, stated before H22 and H20 are analysed:
- H22 tests the slides the benchmark produces. A "supported" H22 would not show that models default to muted colour.
- In v3c, H20's colour-family clause conflicts with this template line. The pack is marked binding and comes first, but the template comes last. Whether v3c's colours change is reported, not assumed.
- **Next test, to be registered separately:** a template without colour instructions, against the current one.

## H24: our own colour instruction causes the muted look (pre-registered 2026-12-20, before any run)
**Intervention:** `generate.TEMPLATE` without its colour clause ("dark navy text and headings, one accent colour") against the current template. Everything else is identical: pack v3b, set R, Sonnet. 4 fresh interleaved runs (current, no-colour, current, no-colour), each judged twice by Opus.
**Predictions (deal-clustered, seed 0):**
- **H24a (manipulation):** vivid colours per slide (the H22 measure, channels differ by ≥ 72), no-colour − current ≥ +0.5, with the CI excluding 0.
- **H24b:** p_ai(candidate), no-colour − current < 0, with the CI excluding 0. If H24a holds and H24b does not, colour freedom does not change the judged AI look.
- **Guard:** flaws per 100 words, upper bound < +0.3. Calibrated content and pair are reported.
**Order:** runs only after H20 and the user's deck have finished.

**Status at session end (2026-12-20 15:20 CET):** stopped by the user's "finish up", before H19 and H20 were complete.
- **H19:** 3 of 4 derived runs exist. Set R `palette-real` has its first judge pass partly done (130 judgements); set R `palette-other` does not exist. **No H19 analysis has been run.**
- **H20:** no run exists. H22 and H24 have no data.
- **Resume:** `bench judge` skips work already done. Finish H19 by judging `…050511-palette-real`, then rejudging it, then `palette-other` for `…050511`. After that, H20's four runs. `perturb` refuses to overwrite an existing derived run, so `scripts/h19_h20.sh` must not be re-run as is.

**Demonstration (not an experiment): `firm-memory deck` on Soho House** (pack v3b, Sonnet, fictional brand "Kestrel Lane Advisory").
- Wall time **119 s**: slide 1 (the template) 42 s, then slides 2–5 in parallel at 53–77 s each.
- The five slides keep one template.
- A spot check against the source section: precedents, multiples, WACC inputs, the ranges and $9.00 all appear in it. **Derived figures do not:** the DCF sensitivity grids, Soho House's own comparables row and the $1,784m equity value are the model's own calculations. Footnotes label them as reconstructions, but they are unverified.
- On slide 5, the WACC table touches the source footnote.

## Related work, second survey (2026-12-20): why generated decks look generated
Prompted by the user's verdict on the Soho House deck ("it looks so AI generated"). Sources were read in full; licences were checked through the GitHub API.
- **gorajing/ib-deck-engine** (MIT, 0 stars, April 2026). *"AI is great at financial reasoning but bad at spatial layout."* The model fills a JSON spec, and a deterministic renderer draws native .pptx from 12 investment-banking templates reverse-engineered from real bank decks: football field, trading comps, sensitivity grid and others. It lists the same failures we see: misaligned numbers, labels colliding, sources cut off below the footer.
- **brianlee0113/hire-your-mck** (MIT, about 2,000 stars, active). It produces native, editable PowerPoint charts, not pictures; a storyline approved before any data work; a source workbook with one sheet per slide, where every derived number is a live formula; and a QA pass against written rules.
- **brycewang-stanford/many-ppt-skills** (licence unclear, so cited, not copied). It compares 37 deck skills on the HTML and native-PPTX routes. Its principle 2: "make it beautiful" changes nothing, while **checkable bans** do. An independent skill and Anthropic's own pptx skill both ban accent lines under titles and decorative colour bars as AI tells. Its principle 7: audit the rendered image, not the source.
- **anthropics/financial-services** (Apache-2.0): an investment-banking plugin whose pitch-deck skill *populates firm templates*, not free layouts.

**Reading against our own evidence:**
1. Our candidates are **HTML screenshots**. Real board books are PowerPoint, mostly with think-cell. H6 changed only the CSS styling; a native .pptx render was logged as untested. Every serious tool above renders native .pptx.
2. **Free layout lands on the average.** Our template prompt even sets that average: "navy, one accent colour". Fixed renderers built from real bank layouts take layout away from the model.
3. **Derived numbers need receipts.** The deck's AI-computed sensitivity grids are exactly what hire-your-mck routes through a sourced, formula-backed workbook.

**Proposed H25 (to be pre-registered before any run): spec + native renderer.** The model writes only a JSON spec: figures, ranges, markers and footnotes, each figure tied to a quote from the proxy. A deterministic renderer (stdlib, extending `pptx_write`) draws a native .pptx, using layouts measured from the real board books in `corpus/edgar`. It is rendered to an image with LibreOffice headless; PowerPoint is also installed. The comparison is p_ai, calibrated content, flaws and pair against v3b HTML on set R. For the product this matters most: a firm's own .pptx masters become the renderer's templates, which is Firm Memory's thesis applied to output.

## H25: spec + native renderer looks less AI-made than free HTML (pre-registered 2026-12-20, before any code)
**Design:** `docs/design/slide-spec.md`. The model writes only a JSON spec with receipts. `spec.check` validates it; a failed check gets one repair round, then the task counts as failed. `render_pptx` draws native .pptx with fixed geometry measured from real board books, and LibreOffice renders it. The pack (v3b) and the facts are unchanged; the output format and the layout authority change.

**Design:** set R (35 tasks, 12 deals), 4 fresh interleaved runs: v3b HTML, native, v3b HTML, native. Each run is judged twice by Opus. Candidates are matched to the real slide size as before.

**Predictions (deal-clustered bootstrap, seed 0):**
- **H25a (primary):** p_ai(candidate), native − HTML ≤ −0.05, with the CI excluding 0.
- **Guard 1:** calibrated content lower bound > −0.05. Fixed layouts must not lose content.
- **Guard 2:** flaws per 100 words upper bound < +0.3.
- **H25b (receipts):** on native candidates, every shown number is either in the facts or recomputed from a receipt. This is checked by code; target 100% of slides that pass `spec.check`. It is reported with the spec failure rate (tasks that fail after one repair).
- **Reported:** pair, words.

**Decision:** if H25a and both guards hold, `firm-memory deck` and the product default to the native route.

### H25 pilot, spec half only (set A, not test data; 2026-12-20)
Five set-A tasks, one of each slide type (football field, precedents, comps, DCF, premiums), Sonnet with the v3b pack: **all five specs passed `spec.check`**. Three passed first time and two after their one repair round. Spec time was 17–35 s per slide. Every derived number carries a receipt that recomputes from the facts (e.g. a 24.2% premium = (9.65/7.77 − 1) × 100; a comps mean over nine listed multiples). Set R is untouched until the renderer is final.
