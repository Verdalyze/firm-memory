# H27 (DRAFT — not registered): projections + page anatomy (spec v2) vs spec v1

Status: **DRAFT**. Not frozen and not registered. Pilot evidence: `docs/research/2026-12-23-swarm-c-generation.md` (8 set-A tasks).

## Hypothesis

A native spec generated with the opt-in v2 path is closer to the real bank page than a spec v1 generated from the same
task and pack. The v2 path is `make_spec(version=2, proxy_text=…, probe=trial render)`: management projections in the
facts, the page-anatomy guide with the role wording, the v2 schema and checks, and a render probe in the repair round.
It does this without more invented numbers or role errors.

## Design

- **Tasks:** a fresh held-out set H27, frozen before any generation. It is drawn from `corpus/bench/tasks` minus set R,
  minus the 8 swarm-C pilot tasks, and is stratified by type: at least 6 DCF, 6 football field, 4 precedents and 4 comps.
  If fewer exist, new tasks are harvested first, and set R is never used.
- **Conditions:** v1 (`make_spec` defaults) vs v2 (above). Same model id `claude-sonnet-5-5`, pack `xbank-v3b`, and house
  style where a profile exists. One sample per condition, plus at most one repair. The code is frozen at a recorded
  commit before generation.
- **Rendering:** at the real page's pixel shape. If the default render fails, one retry with `horizontal_bands`, applied the same way in both arms.

## Metrics

Primary: a blind pairwise human preference ("which is closer to what this bank would put on this page?"). The rater
sees the real page and the two renders in random left/right order.

Secondary, objective, computed by script:
1. Empty band `gap` (`fidelity.measure`): |gap − real gap|.
2. Numbers per page (`spec.numbers_in`).
3. Anatomy elements present: build rows on DCF, grids, strip on football fields, spanners on tables.
4. Render success with no silent overprint, checked by eye on every PNG.
5. Role errors, adjudicated by hand against the fact sentence, with `role_warnings` as a screen.
6. Receipt failures after repair (must be 0).

## Decision rule (to be fixed before registration)

Adopt v2 as the native default if all of the following hold:
- Human preference for v2 is ≥ 65%, with the 95% Wilson lower bound > 50%.
- The median |gap − real| under v2 is ≤ the v1 median minus 0.10.
- Role errors under v2 are ≤ those under v1.
- v2 render success after the probe is ≥ 90%.
- Receipt failures are 0 in both arms.

Otherwise keep v1. If the human result holds but render success is < 90%, fix the renderer gaps (doc §4) and re-run.

## Budget

2 conditions × N tasks, plus repairs, at most 4N generator calls. Human rating of N pairs. No judge model.

## Known threats

- The rater can tell v2 by density alone, so blinding to condition is partial.
- The projections extractor was tuned on the corpus proxies (31/32 on development).
- Proxies disclose grid endpoints only, which caps DCF fidelity in both arms.
