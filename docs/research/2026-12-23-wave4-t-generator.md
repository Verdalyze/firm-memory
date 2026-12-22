# Wave 4 T: a stronger generator, or a stronger design critic?

22 December 2026. Branch `wave4-t`. Protocol `docs/research/protocols/T-generator.md`, committed (9c275f0) before any
data existed. Driver `scripts/wave4_t_generator.py` (`gen a|b`, `critic 1|2`, `summary`, `sheets`).
Outputs `<workspace>/firm-memory-wave4-t/`:
- `a/`, `b/`, `c/<task>/r1/`;
- `calls.json`, holding every call with its tokens and cost;
- `summary.json`;
- `sheets/<task>.png`, laid out as real | a | b | c.

Code change: opt-in `llm.ask(..., usage=[...])` token reporting (tested). `ask` already accepted `claude-fable-5-2`:
there is no pinned list, and the guard that the answering model matches the id passed for Fable (smoke call and test).
Renderer, compose, fit and prompt are unchanged. 1034 tests pass.

## Calls

| model | budget | used |
|---|---|---|
| Fable | 40 | **40**: 1 smoke, 27 generator (b), 12 critic round 1 |
| Sonnet | 40 | **24** (arm a) |

The critic's round 2 (repair) never ran. As registered, it could only spend what (b) left, and (b) left nothing.

(b) hit its 27-call cap with 8 of 12 tasks complete. KR-SUM, KR-PREC, CV-PREC and EV-COMPS were cut mid-loop, so they
are excluded from (b)'s pairs, as registered.

## Results (12 L tasks, k = 3, house.variants(fit=True))

| measure | (a) Sonnet | (b) Fable gen | (c) Sonnet + Fable critic |
|---|---|---|---|
| strict valid | 8/12 | 4/8 (4 tasks cut by budget) | 8/12 (the critic fixed none of a's 4 failures) |
| style %, variant 1, valid-only median | 66.0 | 64.8 | 66.0 |
| numbers per page / real, median | 1.18 | 1.27 | 1.46 |
| invented numbers | 0 | 0 | 0 |
| role or date errors | 0 | 0 | 0 |
| tallest empty band, median | 0.045 | 0.037 | 0.057 |
| calls | 24 | 27 | 36 (a's 24 + 12) |
| output tokens per call | 3,530 | 5,339 | 7,023 (critic) |
| USD per call (CLI-reported) | 0.14 | 0.65 | 0.80 (critic) |
| **calls per accepted page** | **3.0** | **6.75** | **4.5** |
| **USD per accepted page** | **0.43** | **4.19** | **1.63** |

(b)'s cost is a slight undercount: one of its 27 usage records was lost to a cross-process write race in `calls.json`.
The call count is exact (27 prompt and reply files).

### Primary tests (paired bootstrap over tasks, 10,000 resamples, seed 20261222)

| comparison | tasks | Δ strict valid (95% CI) | Δ style %, invalid = 0 (95% CI) |
|---|---|---|---|
| (b) − (a) | 8 | −0.25 (−0.63, 0.00) | −21.3 (−55.0, +5.4) |
| (c) − (a) | 12 | 0.00 (0.00, 0.00) | −0.1 (−10.6, +11.2) |

**Decision (as registered): neither arm materially raises quality.**
- (b) points the wrong way on both measures. Its interval for validity touches 0 from below.
- (c) is a wash, at 1.5× the calls and 3.8× the dollars per accepted page.

With 8–12 tasks, a small gain is "not shown", not "absent". But the point estimates give no hint of a gain to chase.

## Why

**Fable writes more, and repairs worse.**
- On its first attempt, Fable over-filled 6 of 8 tasks (fit or over limits). Sonnet over-filled 5 of 12; Sonnet's
  first attempt was clean on 6 of 12 tasks, Fable's on 1 of 8.
- Its repairs often did not shrink the page:
  - MO-COMPS failed with "needs 33 lines" on all 3 attempts. The 3 replies differ, but the content is the same.
  - MQ-PREC needed 27, then 25, then 24 lines, against a page that holds fewer.
- On the 4 tasks where both arms produced a page, Fable's pages carry about the same or slightly more numbers. Style %
  is equal (LE-PREC 46.4 vs 46.4, KR-PREC2 66.3 vs 66.0), higher on LE-FF (64.8 vs 39.5) and lower on MQ-SUM (55.7 vs 63.8).
- The fit wall that L identified is the binding constraint. A model that writes richer content hits it harder.

**The critic adds content without measuring fit.**
- 98 edits over 12 pages, 56 of them "design". Most cited rules: R3 (notes and footnote markers, 13), R4 (units, 11), R7 (8).
- Of (a)'s 8 valid pages, 4 critic revisions broke the page: rows too wide, ragged panels, type below 7 pt, notes over
  budget by 40 characters. 4 passed:

  | task | style % before | style % after |
  |---|---|---|
  | LE-FF | 39.5 | 48.5 |
  | LE-PREC | 46.4 | 95.1 |
  | MQ-PREC | 99.1 | 60.7 |
  | EV-COMPS | 93.4 | 72.9 |

- On (a)'s 4 invalid pages, the critic saw the problems and returned a revision. All 4 still failed: "row of panels
  too wide", "your arrangement is stretched".
- The edits are sensible on paper. Examples:
  - moving football-field material off a comps page;
  - stating units;
  - an EV-to-equity bridge with receipts;
  - KR-SUM: separating WACC from the value columns.

  But on EV-COMPS the critic padded the page with a management projections table. That is the same filler L found
  Sonnet adding under fill pressure, and it pushed numbers per page to 4.9× the real page.

## Eye check (contact sheets, not blind; accept, near or reject as L defined them)

| task | verdict |
|---|---|
| LE-PREC | a, b and c all near; c adds the EV-to-equity bridge |
| LE-FF | all near. b's coloured bars per method are closest to the real page, but b took 3 calls |
| MQ-SUM | all near. b adds a strip, and its orange DCF bar is off-palette |
| MQ-PREC | a and c near; the notes are set larger than the body (L's extraction defect) |
| EV-COMPS | a near (sparse, blocky); c **reject**: projections padding, and the middle table's type is unreadably small |
| KR-PREC2 | a, b and c near; same content, and an empty band across the bottom |

No accept, as in L (1 of 16). The three arms' pages for the same task are hard to tell apart at a glance. That is
consistent with board 2's finding: choices between acceptable pages are noise.

**Incidental:** Kroll exc-2 is now fittable. Since the `style_extract` line-height fix, the body reads 0.0184 H, not
0.0248 H. KR-PREC2 is valid in (a) and (b), where L had 0 survivors.

## What this says to do next

- Do not upgrade the generator. Do not add an unconstrained critic.
- The lever remains fit: "274 of 478 frames have no strict-valid variant".
- A critic would need the probe in the loop. It should send its edits through the fit checks before replying, or get
  the repair round that the budget denied here. It should also have a list of form-specific fillers, so it stops
  adding projections tables to comps pages.
- The cheapest win is a repair that actually removes rows. Fable's repeated "33 lines" shows that the feedback is read
  but not acted on.

## Not checked

- (b) is measured on 8 tasks, not 12.
- (c) never had its registered round 2, so "critic plus repair" is untested.
- (d) was not run.
- One sample per task and arm.
- The eye check is mine, not blind, and covers only 6 of 12 sheets. CV-COMPS, EV-PREM, KR-PREC and CV-PREC have no
  valid page in any arm; MO-COMPS and KR-SUM exist only in a and c.
- Style % uses L's floor and ceiling and is not re-validated.
- The cost per call is the CLI's reported `total_cost_usd`. Fable's price is taken as the CLI reports it.

> Wave 4 X (fidelity v2) recomputes this document's style % numbers and reports which conclusions flip: `docs/research/2026-12-23-wave4-x-fidelity-v2.md`.
