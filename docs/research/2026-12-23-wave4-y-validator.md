# Wave 4 Y: is the strict validator measuring quality?

Protocol, committed before any rule value was computed: `docs/research/protocols/Y-validator.md` (commit 1033576).
Driver: `scripts/wave4_y_validator.py`. Outputs: `<workspace>/firm-memory-wave4-y/`
(`real-pix.jsonl`, `real-render.json`, `seeded.json`, `sweep.jsonl`, `calibration.json`, `false-rejects.json`,
`stats.json`, `sheet-admitted.png`, `sheet-real-bands.png`, `admitted/`). No model calls. Board-3 answers and key not opened.

## Summary

1. **STRICT rejects about one real bank page in four.** On 846 real valuation pages (26 filings) the pixel analogues
   of four rules fire on 200 pages (24%): orphan band 117 (14%), orphan whitespace 75 (9%), type under 7 pt 31 (4%),
   ragged 29 (3%). 19 of 26 filings print at least one page with an empty band above STRICT's 15%. Looked at: the
   bands are real (Houlihan Lokey, Kroll, Moelis, William Blair, Goldman Sachs WACC page), not measurement errors.
2. **It also misses most seeded defects.** Of 20 seeded flaws (wave 4 S) STRICT catches 4: band mild, band strong,
   type strong, sparse strong. Align, colour, number formats, source/units, overlong title, squeeze and dense are
   never caught, mild or strong: STRICT has no rule for them.
3. **Known misses.** Notes printed over a table (KR-COMPS2): a real miss, now caught by `collide.collisions(tables=True)`.
   Two-row stretched tables (EV-PREM 3.5x, CV-PREC p2 5.2x): **not a miss**; STRICT flags both. Wave 4 P's page-level
   "valid" flag was another field.
4. **The registered recalibration (STRICT_Y1) is not supported.** It loosens orphan band 0.15 to 0.30 and orphan
   whitespace 0.10 to 0.12 and adds table collisions. It admits 20 of the 281 zero-pick frames, but on held-out filings
   the band rule still fires on 15% of real pages (39/257), and by eye only 3 of 12 newly admitted pages are fine.
5. **The fit rule is the floor, not the bottleneck it was said to be.** 73 of 281 zero-pick frames fail fit on every
   candidate; 208 have a candidate that fits and is blocked by a geometric rule. Disabling one rule at a time frees:
   stretched 69 frames, ragged 54, band 49, type 32, whitespace 27, collision 19, overlap 17.

## 1. False rejects

Real pages are acceptable by definition (the brief). Two sources:
- **R-pix:** 846 corpus pages of valuation and projection types, split by filing: calibration 589 pages (14 filings),
  holdout 257 (12 filings). Pixel analogues as registered.
- **R-render:** wave 4 Q's 20 transcribed specs, drawn as Q drew them (before; after = teardown profile).

Firing rate per rule (pages):

| rule | R-pix cal STRICT | R-pix hold STRICT | R-render before | R-render after | R-pix hold Y1 | R-render after Y1 |
|---|---|---|---|---|---|---|
| fit | n/a | n/a | 7/20 | 3/20 | n/a | 3/20 |
| collision | n/a | n/a | 1 | 1 | n/a | 1 |
| stretched | n/a | n/a | 0 | 0 | n/a | 0 |
| type < 7 pt | 18/589 (3.1%) | 13/257 (5.1%) | 6 | 7 | 13 (5.1%) | 7 |
| overlap | n/a | n/a | 0 | 0 | n/a | 0 |
| orphan whitespace | 33 (5.6%) | 42 (16.3%) | 1 | 1 | 42 (16.3%) | 1 |
| orphan band | 56 (9.5%) | 61 (23.7%) | 4 | 1 | 39 (15.2%) | 0 |
| ragged | 14 (2.4%) | 15 (5.8%) | 0 | 0 | 15 (5.8%) | 0 |
| any | 100 (17%) | 100 (39%) | 15/20 | 11/20 | 93 (36%) | 10/20 |

Reading it:
- **Orphan band is miscalibrated** (rule: > 5% of real pages under STRICT). Real pixel band: median 0.044, P90 0.21,
  P95 0.39 over all 846 pages. The two halves differ a lot (cal P95 0.29); filing style drives it, so a per-page rate
  has a large cluster error. Pixel band is at least the shape band of the same page (checked on our renders: pixel
  0.03 to 0.05 above shape band on clean pages).
- **Orphan whitespace and ragged:** the pixel analogues are not trustworthy. `measure_layout` under-cuts and leaves stray
  small boxes; one of our clean renders (B4) scores pixel whitespace 0.64 with shape whitespace 0. These rates are an
  upper bound with an unknown error, not a finding.
- **Type:** the pixel body size tracks our XML font size within about 0.5 pt on the 28 S pages (B7 is the exception,
  12.6 vs 9.5). Real body type P5 is 7.6 pt; J.P. Morgan comps print at 6.0 pt. STRICT's 7 pt is about right.
- **R-render type fires on 7/20** because our football-field renderer shrinks secondary labels to 4.2 to 6.7 pt on real
  content (GS-FF, JPM-FF, CITI-FF). That is a renderer fault, not a false reject of the rule.
- **R-render fit:** 7 of 20 real specs do not draw at the house type; 3 never draw. Fit is W's subject; not calibrated here.
- **Stretched:** never fires on real content (max 1.96x on 11 real tables), so 2.2 stands. No pixel analogue was tried.

## 2. Misses (wave 4 S seeded pages, plus the known cases)

| defect | mild | strong |
|---|---|---|
| band | STRICT band (0.156); Y1 misses | both (0.31; Y1 limit 0.30, caught by a hair) |
| type (extra sizes) | missed (8.0 pt) | STRICT type (6.5 pt) |
| sparse | missed (band 0.094) | STRICT band (0.22); Y1 misses |
| squeeze | missed | missed |
| dense | missed | missed |
| title | missed | missed (heading slot did not overflow) |
| align, colour, formats, source | missed | missed (no rule) |
| notes over a table (P KR-COMPS2) | | STRICT misses; `tables=True` catches |
| two-row stretch (P EV-PREM, CV-PREC p2) | | STRICT catches (3.5x, 5.2x) |

All 8 clean bases pass both calibrations. Under the conflict rule, the sparse-strong and band-mild seeds sit inside
the range of real pages' bands, so Y1 lets them through.

## 3. Recalibration (registered procedure, `calibration.json`)

| limit | STRICT | Y1 | from |
|---|---|---|---|
| orphan band | 0.15 | 0.30 | R-pix cal P95 0.2916 |
| orphan whitespace | 0.10 | 0.12 | R-pix cal P95 0.114 (loosen only) |
| ragged | 0.15 | 0.15 | P95 0.031 (loosen only) |
| type | 7.0 | 7.0 | P5 7.62 pt (loosen only) |
| stretched | 2.2 | 2.2 | second-largest R-render 1.861 |
| table collisions | off | on | KR-COMPS2 |

Code (all opt-in; golden test and full suite green, 1,113 passed, 5 skipped, after merging the base):
- `compose.rule_values(m, slide, bank, tables)` returns every rule measure without stopping at the first failure. `score`
  now uses it and gives identical results under STRICT (165 sampled candidates checked against the old function).
- `compose.score(..., min_type=None, tables=False)`, and `compose.STRICT_Y1` and `compose.CALIBRATIONS` beside STRICT.
- `collide.collisions(xml, tables=False)`: with `tables=True`, text ink of another shape inside a table frame's box is a
  `("table", text, frame)` hit. Tests: `tests/test_collide.py`, `tests/test_compose.py`.

## 4. Re-run on wave 3 K's 478 frames (today's renderer, 19,026 candidates)

| | STRICT | STRICT_Y1 |
|---|---|---|
| frames with >= 1 valid | 197 | 217 |
| frames with >= 2 valid | 96 | 103 |
| zero valid | **281** (K reported 274 on its renderer) | 261 |
| frames with >= 2 clearly different picks | 68 | 74 |
| frames with >= 3 clearly different picks | 32 | 45 |
| valid candidates | 638 | 795 |

Rejections by first rule (STRICT): fit 13,833, whitespace 1,426, stretched 959, band 713, ragged 652, type 530,
collision 161, overlap 114. Table collisions hit **0** sweep candidates, so the KR-COMPS2 fix costs nothing.

**False rejects:** 20 of the 281 zero-pick frames gain a valid page under Y1, all blocked only by orphan band. None lost.

**Eye check (12 of the 20, seed 20261226, `sheet-admitted.png`):** fine 3 (GS6 jp-morgan, SOHO1.1 morgan-stanley,
SOHO1.4 jp-morgan: a gap between two exhibits, as Houlihan Lokey and Goldman Sachs pages show). Not fine 9: a mid-page
gap that reads as a missing exhibit (CV-DCF-v1 x2, MQ-DCF citi, EV-PREC x3 with a small table stranded at the bottom),
or tiny type with the content packed into the top half (CV-DCF-v2-s2, SOHO2.1 x2). Decision rule (b) needs 10 of 12.
**Not supported.**

## What this says

- STRICT is mis-aimed rather than just too strict. It fires on a quarter of real pages for geometry banks print
  (empty bands most of all). It is silent on what a reader sees first: misaligned numbers, off-palette colour,
  inconsistent formats, a missing source, a squeezed table.
- Loosening the band rule to the real-page range admits pages that look worse than the real pages with the same
  measure. Our empty bands sit between exhibits that belong together, or under a shrunken block. A bank's sits under a
  page that is finished. Band height alone cannot tell the two apart. Worth testing next: where the gap is (under the
  last exhibit vs between exhibits) and whether the content above it fills the width.
- Keep STRICT for compose. Switch on `tables=True` everywhere (free, catches a real overprint). Add checks for the
  unchecked seeded defects (number-column alignment, format consistency, source present, palette) before loosening
  anything. Board 3's owner answers, analysed separately, should decide which of those matter.

## Not checked

- Pixel whitespace and ragged were not validated against hand-coded real pages. Their rates are unreliable.
- No pixel analogue for stretch, collision or overlap on real pages.
- Eye check is the agent's, not the owner's. The admitted sample is the best Y1 candidate per frame only.
- `sheet-real-bands.png` shows real pages with their banks' marks. It stays outside the repository and must not be
  shared.
- `graphify update` was not run: the graph lives only in the main checkout.
