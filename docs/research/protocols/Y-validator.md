# Y-validator: is the strict validator measuring quality? (wave 4 Y)

Registered 23 December 2026 on branch `wave4-y`, before any rule value was computed on a real page, a seeded page or
the sweep, and before any rule or threshold was changed. Driver: `scripts/wave4_y_validator.py`. Outputs:
`<workspace>/firm-memory-wave4-y/`. No model calls. Board-3 answers and its key
are not opened.

## Question

Compose's STRICT hard rules (`compose.score` with `compose.STRICT`, min type 7 pt) decide which layouts exist. Do
they reject what real banks print (false rejects), and pass what banks never print (misses)?

## The rules under test

| rule | measure (shape geometry of our render) | STRICT |
|---|---|---|
| fit | the renderer raises (content does not fit at the house type) | any |
| collision | `collide.collisions`: text struck by a line, text on text, dark text on a foreign dark fill | any |
| stretched | widest table frame / its natural width | > 2.2 |
| type | smallest body font size, pt on a 13.33 in wide slide | < 7 |
| overlap | a table frame overlaps another body block by > 1% of the page both ways | any |
| orphan whitespace (hole) | widest empty run in a row of side-by-side blocks, less a 4% gutter, / content width | > 0.10 |
| orphan band | tallest empty band on a 48 x 32 occupancy grid / content height | > 0.15 |
| ragged | bottoms of side-by-side blocks differ, / content height | > 0.15 |

`compose.rule_values` (added first, behaviour-preserving: `score` returns exactly what it returned before under
STRICT, checked on the existing tests) computes every measure without stopping at the first failure.

## 1. False rejects (real pages are acceptable by definition)

**R-render.** Wave 4 Q's 20 transcribed specs, drawn the way Q drew them closest to the real page (`after`: Q's
teardown profile, largest body scale that renders) and, for reference, `before`. All 8 rules on each, as written
(no re-arrangement). Fit is reported at the house type (scale 1.0) and at the scale Q found.

**R-pix.** Every page under `corpus/edgar/` whose sidecar `slide_type` matches
`dcf|discounted|comps|compar|precedent|football|valuation summary|wacc|premium|sensitiv|lbo|projection|sum[- ]of[- ]the[- ]parts|dividend discount`
(846 pages, counted before any measure). Split by filing: calibration if the last hex digit of sha1(accession) is
even, holdout otherwise. Pixel analogues, on the real image:
- band: longest run of ink-free rows between `measure_page` content top and the notes top (or 0.93 of the page when
  no notes are found), / that height;
- hole and ragged: `score`'s own formulas applied to `measure_layout` boxes (every box is a block);
- type: `measure_page` body cap height converted to pt on a 13.33 in wide page (cap / 0.716).
Stretched, collision, overlap and fit have no pixel analogue; they are measured on R-render only.

Report per rule: firing rate under STRICT on R-render (after, before) and on R-pix (calibration, holdout).

## 2. Misses (seeded and known defects)

Wave 4 S's 8 clean pages and 20 seeded pages (10 defects x mild/strong), rebuilt from `wave4_s_board3` (slide spec
plus seed, and the rendered `.pptx` with XML seeds applied), plus the known cases: wave 4 P grid KR-COMPS2 (notes
printed over a table), wave 4 P grid EV-PREM and CV-PREC page 2 (two-row tables stretched). For each page: which
rules fire under STRICT and under the recalibration, render rules and pixel analogues both.

Expected mapping, stated now: band -> orphan band; sparse -> band or hole; squeeze -> type (strong shrinks the body);
dense -> fit or type; type -> type only if a size drops below the limit; title -> fit only if the heading slot
overflows; align, colour, formats, source -> no rule (expected misses: STRICT has no check for them).

## 3. Recalibration (procedure fixed now)

Thresholds are derived only from R-pix calibration and R-render, by these rules:
- **orphan band:** new limit = the 95th percentile of R-pix calibration pixel band, rounded up to 0.01, in either
  direction (a pixel band is at least the box band of the same page, so a page under the pixel limit is under the
  box limit).
- **hole, ragged:** new limit = max(STRICT, 95th percentile of R-pix calibration), rounded up to 0.01. Loosen only:
  `measure_layout` under-cuts, so its values are biased low.
- **type:** new limit = min(7, 5th percentile of R-pix calibration body pt), rounded down to 0.5 pt. Loosen only: the
  body size is above the smallest size on a page.
- **stretched:** new limit = max(2.2, the second-largest R-render `after` value), rounded up to 0.1, so at most 1
  of 20 real pages fires. If fewer than 10 R-render pages have a table, it stays 2.2.
- **fit, collision, overlap:** no threshold. A real spec that collides or overlaps in our render is a renderer fault,
  reported, not calibrated away.
- **Conflict:** if a strong seeded flaw of the rule's own kind (band for band; sparse for band or hole) passes at a
  limit that meets the 5% false-reject bound, the false-reject bound wins and the flaw is reported as within the range
  of real pages.
- **Notes over a table:** `collide.collisions(xml, tables=True)` also reports text ink drawn inside a table frame's
  box by a shape that is not the table ("table" kind). Opt-in; switched on in the new calibration only.

The result is a named calibration `compose.STRICT_Y1` beside STRICT (unchanged). `score` gains keyword limits
`min_type` and `tables`, both off under STRICT, so every earlier result reproduces.

## 4. Re-run

Wave 3 K's 478 frames (`scripts/wave3_k.contents`), today's renderer, every candidate `distinct` would try (forms x
arrangements), each rule value logged once. Under STRICT and STRICT_Y1: frames with >= 1 and >= 2 valid candidates,
zero-valid frames, and frames with >= 2 clearly different picks (`compose.distinct` with each calibration). The
STRICT run on today's renderer is the baseline (K's 274/478 was on K's renderer; both are reported).
"False reject" for a frame = zero valid under STRICT, at least one under STRICT_Y1, with the rule that rejected it
under STRICT named.

**Eye check:** 12 newly admitted pages (zero-pick frames under STRICT, best STRICT_Y1 candidate), drawn by a fixed
seed (20261226) across styles; rendered to PNG and looked at one by one. Each is called fine (would go in a book with
at most a nit) or not, with the visible defect named.

## Decision rules

- **STRICT_Y1 is recommended over STRICT** if (a) every calibrated rule fires on <= 5% of R-pix holdout pages, and
  (b) at least 10 of the 12 eye-checked newly admitted pages are fine, and (c) no strong seeded flaw that STRICT
  catches is missed, except under the conflict rule above.
- If (b) fails, the loosened rule(s) whose pages are not fine are named and the recalibration is reported as not
  supported for them.
- A rule that fires on > 5% of real pages under STRICT is reported as miscalibrated whatever the outcome.

## Known limits (before data)

- Pixel analogues are not the rule itself: shapes are filled boxes, pixels are ink. Band is bounded in the safe
  direction; hole and ragged are biased low; body type is above the minimum.
- R-render has 20 pages; at most 1 of 20 may fire at 5%.
- Seeded pages are n = 1 per defect x severity.
- The eye check is one reader's (the agent's), not the owner's.
