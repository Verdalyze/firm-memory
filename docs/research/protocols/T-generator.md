# T: a stronger generator, or a stronger design critic (pre-registered)

Frozen 22 December 2026, before any arm's data exists. Wave 4 T, branch `wave4-t`. Driver `scripts/wave4_t_generator.py`.
Outputs: `<workspace>/firm-memory-wave4-t/`.

## Question

Under a fixed renderer and the wave 3 L harness (`house.variants(..., fit=True)`, k = 3, 3 attempts), does
(b) `claude-fable-5-2` as generator, or (c) a `claude-fable-5-2` design critic on Sonnet's spec, raise slide quality
over (a) `claude-sonnet-5-5` alone?

## Tasks

12 of wave 3 L's 13 tasks: LE-FF, LE-PREC, CV-COMPS, MO-COMPS, EV-PREM, MQ-SUM, MQ-PREC, KR-PREC2, KR-SUM, KR-PREC,
EV-COMPS, CV-PREC. KR-COMPS2 is dropped (same Kroll exc-2 filing as KR-PREC2; it saves 3 calls per generator arm).
References, floor, scale, pack, forbidden names and proxy exactly as L (`wave3_l_fit`, `wave2_g_pipeline`).

## Arms

- **(a)** Sonnet generator, run fresh with the current code. L's outputs are **not** reused: `style_extract` changed
  after L (the Kroll exc-2 body now reads 0.0184 H, not 0.0248 H), so L's budgets and profiles are stale. L's
  figures are quoted only as history.
- **(b)** Fable generator, the same prompt, probe and 3 attempts.
- **(c)** (a)'s final spec plus a Fable critic. The critic sees:
  - variant 1's PNG (read with the Read tool), or, when (a) has no valid spec, (a)'s remaining problems;
  - the 24 rules of `docs/research/literature/ib-deck-rules.json`;
  - the facts, the house limits (`fit.limits_text`), the pack, the slide type's anatomy and the spec v2 schema;
  - the spec.

  It replies with a list of concrete edits and the full revised spec, never a score. The revision goes through the
  same checks and probe (`house.variants(spec=..., fit=True)`, no generator call).
  - Round 2 is a repair: it runs only when round 1's revision fails a check, and only from Fable calls that (b)
    leaves unspent. The failing revision and its problems go back to the critic, plus the PNG when one exists.
  - (c)'s final spec is the last spec that passed: round 2's, then round 1's, then (a)'s. If none passed, (c) is
    invalid for that task.
- **(d)** (Fable generator plus critic) is run only if calls remain after (a)–(c). It is not expected to run.

## Budget (hard caps in the driver)

- Fable, 40 calls in all:
  - 1 smoke call, already spent, to confirm `llm.ask` accepts the id;
  - 12 for the critic's round 1;
  - at most 27 for (b);
  - (c)'s round 2 from whatever (b) leaves.
- Sonnet: 40 calls; (a) uses at most 36.
- If a cap cuts a task's loop, that task is reported and left out of the paired tests for that arm.

## Measures (per task, per arm)

1. **Strict valid**, the primary measure: the final spec passes every check and the probe (render, limits, thin, role,
   date, trial compose). So at least 1 variant renders.
2. **Style %**, the co-primary measure: variant 1's style % (`fidelity`, L's floor and ceiling). An invalid task
   scores 0 in the paired test, and the valid-only medians are reported as well.
3. Survivors / slots (k = 3).
4. Numbers on the page (`spec.numbers_in` over the slide) divided by the numbers on the real page, as in L.
5. **Invented numbers**: numbers on the final slide that are neither in the facts nor backed by a receipt whose
   formula uses only facts. This must be 0 in every arm. Any non-zero count is reported as a failure of that arm.
6. **Role errors**: `spec.role_warnings` plus `fit.date_warnings` on the final spec.
7. **Fit**: the tallest empty band (gap) of variant 1, and the first attempt's problem classes.
8. **Cost**: calls and tokens (input, output, cache) per arm, and per accepted (strict-valid) page.
9. **My eye**: one contact sheet per task (real page | a | b | c), each verdict accept, near or reject as L defined
   them. This is reported. It is secondary and not blind.

## Primary test

(b) vs (a) and (c) vs (a), paired over tasks:
- the difference in strict valid rate;
- the difference in variant 1's style % (0 when invalid).

I report the mean difference and a 95% paired bootstrap interval: 10,000 resamples of tasks, seed 20261222.

**Decision rule:** an arm "materially raises quality" only if both hold:
- the bootstrap interval for one primary measure excludes 0 in its favour;
- the other primary measure's mean does not fall.

With 12 tasks, a null result is the expected outcome unless the effect is large. A null will be reported as "not
shown", not as "no effect".

## Not changed

The renderer, compose, the fit checks and the v2 prompt. The only code change is opt-in token reporting in
`llm.ask(usage=[...])` (tested).
