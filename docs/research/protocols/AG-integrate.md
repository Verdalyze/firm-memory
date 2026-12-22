# AG: one "best" configuration, measured end to end (wave 5 AG)

Registered 22 December 2026 on branch `wave5-ag`, after merging `research/benchmark-validity` (wave 5 AF included).
This is before any sweep, page render or board image of this wave.
- Code under test: the commit that adds this file. Its only code change is `compose.distribute(..., tighten=())` and
  `compose / distinct (..., balance="stretch")`, which run the balance pass without its centring step (tested).
- Driver: `scripts/wave5_ag.py`. Outputs: `<workspace>/firm-memory-wave5-ag/`.
- No model calls. Every render runs with `FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf`; faces are checked
  with `pdffonts` on a sample of PDFs.

## The best configuration (frozen here)

For a page in house profile P:

| piece | source | how it is switched on |
|---|---|---|
| fit calibration: continuation tables, mixed sizes, side-column stacking | wave 4 W | `house.calibrate(house.teardown(P, auto=...))` (W ran it on top of Q's teardown; so do we) |
| notes anchor, auto profiles only | wave 5 AE composite | `fit.calib.notes = {"bottom": house notes bottom}` from OCR of the filing's other pages; hand profiles untouched |
| wide forms | wave 4 V | `distinct(..., wide=True)` |
| table collisions | wave 4 Y | limits `dict(STRICT, tables=True)` |
| balance, rows only | wave 5 AD | `balance="stretch"`: as drawn, body to notes, row-stretch ladder; **no centring** |
| convention advisories | wave 5 AA | `conventions=True` (advisory: never rejects) |
| deck selector | wave 4 R/V | `deck.choose(..., skeleton=True, exempt_parallel=False)`; deck-level, not measured by the frame counts |

Left out: the type ladder (AE: negative), `GAP` and `STRICT_Y1` (AA, Y: not supported).

**Centring is dropped (registered decision).** AD's blinded eye check: row stretch was better in 3 of 3 pairs;
tighten-and-centre was better in 3 of 9 and equal in 6 of 9. On the 145 V0 pages still over the limits after
AD's pass, every one is a centred page with lead and tail both over 0.20: centring moves the empty band under the
title instead of removing it. The owner said No to empty bands at both severities on board 3. So centring buys no
eye-checked quality and would put a visible band under the title of pages the owner sees on board 4. Its effect on
the counts is reported as an ablation (`best+centre`), not used.

Default-house frames (no profile: 94 of K's 478) cannot take the profile pieces (calibration, anchor, row stretch
needs `justify`); they get the compose-level pieces only. Counted as they come out.

## Test 1: wave 3 K's 478 frames

Arms, each a full sweep of `distinct(k=4)` over the 478 frames (`wave3_k.contents()`):
- **K**: wave 3 K's recorded sweep (`firm-memory-wave3-k/sweep4/sweep.jsonl`): zero-valid 274, ≥2 variants 68,
  choice of form 44. The brief's baseline.
- **K-today**: the same call on today's renderer (drift control; V found 281 / 68 / 44).
- **best**, and one ablation per piece: `best-calib` (no calibration and no anchor), `best-wide`,
  `best-balance`, `best-tables`, `best+centre` (balance=True). `best-anchor` runs only the 8 auto frames, the only
  frames it can change. Conventions are not ablated: they never reject, so the counts cannot move.

Measures, per arm (picks of `distinct`; continuation pairs reported beside, not counted, as V did):
1. frames with zero strict-valid picks;
2. frames with ≥2 picks;
3. frames with a choice of page form (≥2 `page_form` among the picks).
Also: frames gained / lost against K-today, rejection counts, and `pick["advice"]` counts by check.

Predictions (best against K): (1) lower than 274 and lower than V's 239; (2) at least V's 136; (3) at least V's 99.
**Decision rule:** best is the recommended configuration if (1) to (3) are all no worse than V's numbers and it loses
at most 5 frames (≥1 pick under K-today, 0 under best). A piece whose ablation scores better than best on all three
measures, with no more frames lost, is named as harmful in the write-up.

## Test 2: wave 4 Q/W's 20 real-content pages

Arms, each drawn by W's `draw` (scale search, type floor) from Q's transcribed specs:
- **W**: `calibrated(key)` as W ran it, re-drawn on today's renderer (drift control against W's 11/20);
- **AE-composite**: AE-anchor on the 8 auto pages, W on the 12 hand pages;
- **best**: AE-composite, then `distribute(..., tighten=())` on the drawn page (row stretch and body to notes); a
  page whose balanced drawing fails or breaks a rule keeps its first drawing.

Measures:
1. **primary** (W's, unchanged): every panel at ≥95% of house type, at profile scale 1.0, no collision, no overflow,
   empty gap at most `house.MAX_GAP`. Reported again with `collide.collisions(tables=True)`.
2. **layout distance** to the real page (`wave4_q_teardown.residuals`): median, and wins/losses against W.

Prediction: best ≥ 11/20 on the primary (W's registered target of 14 is not expected), no page lost against W, and
layout distance median no worse than W's. A page lost is reported by name.

## Test 3: exactness

Every page best produces in test 1 (picks and continuation halves) and every board-4 render: number tokens at spec
level must all be tokens of the source page (`scripts/wave4_v_exact.py`'s rule, with the layout keys `frame` and
`style` left out, since they hold geometry, not drawn text). Bar: **0 invented numbers**.

## Test 4: the suite stays green

`env -u VIRTUAL_ENV uv run python -m pytest -q -p no:cacheprovider` passes after the final merge of
`research/benchmark-validity`. The golden byte-identical renderer test stays green (no renderer change here).

## Also reported (secondary, decides nothing)

- R's deck experiment, view (b), with the best pool against V's numbers, if V's driver can read the best sweep
  without changes; otherwise not run and said so.
- Run time per arm.

## Deviation D1 (22 Dec, during the test 1 sweep, before any arm was scored)

The best arm also tried `cp.continuation` on every table frame. On the dense DCF and comps contents one frame took
up to an hour of the 15-worker pool, and after about two hours only 141 of 478 best frames were done. The sweep was
stopped and resumed without the continuation step. Continuation pairs were registered as reported beside, not
counted, so the three primary counts are unchanged in kind. What is lost: the "with a continuation pair" line covers
only the first 141 frames, and the exactness check covers continuation halves only there. Nothing was scored before
this change.
