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
