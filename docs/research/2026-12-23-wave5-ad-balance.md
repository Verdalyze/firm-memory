# Wave 5 AD: give free vertical space out instead of rejecting it

- **Protocol:** `docs/research/protocols/AD-balance.md`, registered in commit a870203. That was before the sweep and before any eye pair was drawn.
- **Driver:** `scripts/wave5_ad.py` (`sweep`, `stats`, `eye`).
- **Outputs:** `<workspace>/firm-memory-wave5-ad/`. Files:
  - `sweep.jsonl`, `stats.json`;
  - `sheet-eye-1.png` to `sheet-eye-3.png` (12 blinded pairs);
  - `eye-calls.json` (written before unblinding), `eye-key.json`, `eye-result.json`;
  - `eye/` (the PNG and pptx files).
- No model calls. Board-3 answers and its key were not opened.

## Summary

**Supported, narrowly.** All three deciding criteria pass: P1 space, P2 no harm and P4 eye. P3, the yield criterion, passes too.

- **Space.** Of the pages that would ship but for their empty space, 30.3% have a band over AA's suggested limits (tail > 0.20, mid > 0.17). After the pass, 14.1% do (bar: half of 30.3%, so 15.1%).
- **No harm.**
  - 0 new collisions (with text inside a table counted), 0 pages with type over the house size, and 0 pages with smaller type.
  - 0 frames lost under STRICT or GAP.
- **Yield.**
  - STRICT: zero-valid frames fall from 281 to 265 (16 frames gained). Valid candidates rise from 638 to 703.
  - GAP: zero-valid frames fall from 276 to 241 (35 gained).
- **Eye.** In 12 blinded pairs, the after page was better in 6 and equal in 6. It was never worse. The bar was at least 10 better-or-equal and at least 6 better; the second part is met exactly.
- **Body type is unchanged.** On V0 pages, the median modal table type is 1.00 of the house size before and after, and P10 is 0.83 before and after.

**Two levers do different jobs.**
- **Row stretch** (`body.justify` rungs) closes mid-page gaps. All 3 eye pairs that used it were judged better.
- **Tighten-and-centre** handles short pages. It moves the empty space, but it does not remove it. Of 9 such pairs, 3 were judged better and 6 equal. Centring splits a tall tail into a gap under the heading plus a smaller tail. By eye that is rarely worse, but usually not clearly better.
- Most changed pages, 610 of 916, ended on centring. The 145 V0 pages still over the limits are all centred pages with lead and tail both over 0.20. That is content too short for the page.

## What the pass does

`compose.distribute(slide, style, size)` is opt-in. It is also available as `compose.compose / distinct (..., balance=True)`, where each candidate is distributed before scoring and every pick carries the `style` it must be drawn in.

It tries, in order, and stops at the first drawing within lead 0.20, mid 0.17 and tail 0.20:
1. **as drawn**;
2. **body runs to the page's own notes** (`fit.frame: "notes"`);
3. **rows stretch** by 0.5, 0.75, 1, 1.5, 2 or 3 em;
4. **body area tightened** to 0.9, 0.8, 0.7 or 0.6 and re-centred (spec v2 `frame.body`).

A drawing is used only if it breaks no rule the first drawing kept (`_no_worse`): collisions with `tables=True`, minimum type, type above the house size, orphan whitespace, ragged bottoms, stretched tables and overlaps. If no drawing meets the limits, the least-excess one is used.

`rule_values` / `score` take a new `top=`. "After" pages are read from where the content area started, so space pushed under the heading counts as a lead band. This measures centring honestly; without it, centring would hide the space from the rule.

Nothing in `render_pptx` changed. Wave 4 W is editing it at the same time.

## Sweep (wave 3 K's 478 frames, 19,026 candidates)

| | before | after |
|---|---|---|
| V0 pages (every STRICT rule except the band rule) | 1,001 | 1,026 |
| … with tail > 0.20 | 244 (24.4%) | 145 (14.1%) |
| … with mid > 0.17 | 73 (7.3%) | 0 |
| … with lead > 0.20 | 0 | 145 (14.1%) |
| … any of these | 303 (30.3%) | 145 (14.1%) |
| STRICT-valid candidates | 638 | 703 |
| STRICT: frames ≥ 1 / ≥ 2 valid / zero valid | 197 / 96 / 281 | 213 / 103 / 265 |
| GAP-valid candidates (lead held to the tail limit) | 690 | 905 |
| GAP-valid: share with tail > 0.20 | 37 (5.4%) | 145 (16.0%), all centred pages |
| GAP: frames ≥ 1 / ≥ 2 valid / zero valid | 202 / 101 / 276 | 237 / 132 / 241 |
| frames gained / lost: STRICT, GAP | | 16 / 0, 35 / 0 |
| modal table type / house (V0): median, P10 | 1.00, 0.83 | 1.00, 0.83 |

Notes on the table:
- STRICT-valid pages have no band over 0.20 by construction, since STRICT's band rule is 0.15 and counts lead too.
- The "before" STRICT and GAP counts match AA's sweep exactly.
- 47 candidates that did not fit before now draw. Most of these come from the notes-frame step.
- GAP-valid pages with a tail over 0.20 rise because the pass admits centred pages. Their tail sits between 0.20 and 0.39 and is matched by a lead of the same size.

**Where each candidate ended.**
- 18,063 stayed as drawn.
- 610 ended on tighten 0.9, 48 on 0.8 and 11 on 0.7.
- 67 ended on the notes step.
- 227 ended on a justify rung: 80 at 0.5, 34 at 0.75, 35 at 1, 27 at 1.5, 16 at 2 and 35 at 3.

**V0 pages still over the limits after the pass, by house.**

| house | pages over / V0 pages |
|---|---|
| Goldman Sachs | 60/170 |
| J.P. Morgan | 33/234 |
| default | 31/228 |
| Citi | 13/241 |
| Morgan Stanley | 8/140 |
| auto | 0/13 |

Goldman's own `justify` is 0.15, but its tables hit the ragged guard beside labelled panels.

## Eye check (registered, blinded; calls written to `eye-calls.json` before the key was opened)

Sample: 80 eligible frames (the 5 dev frames excluded), 12 drawn with seed 20261228.

| pair | frame | step | before → after bands | call |
|---|---|---|---|---|
| p01 | CV-DCF-v1@1600_citi | tighten 0.9 | tail 0.50 → lead 0.19, tail 0.19 | equal |
| p02 | EV-PREC-v2.a@1056_jp-morgan | tighten 0.9 | mid 0.22, tail 0.28 → lead 0.13, mid 0.16, tail 0.13 | after better |
| p03 | GS-DCF-v1@1600_morgan-stanley | tighten 0.9 | tail 0.50 → lead 0.25, tail 0.25 | equal |
| p04 | MO-DCF-v2@1056_default | tighten 0.9 | tail 0.53 → lead 0.25, tail 0.25 | equal |
| p05 | MO-DCF-v2@1600_citi | tighten 0.9 | tail 0.34 → lead 0.16, tail 0.16 | after better |
| p06 | MO-DCF-v2@1600_default | tighten 0.9 | tail 0.28 → lead 0.13, tail 0.13 | after better |
| p07 | SOHO1.1@1056_citi | tighten 0.9 | tail 0.44 → lead 0.16, tail 0.16 | equal |
| p08 | SOHO1.1@1056_default | tighten 0.9 | tail 0.56 → lead 0.28, tail 0.28 | equal |
| p09 | SOHO1.4@1056_jp-morgan | justify 0.5 | mid 0.25 → mid 0.16 | after better |
| p10 | SOHO2.5@1056_default | tighten 0.9 | tail 0.22 → lead 0.13, tail 0.13 | equal |
| p11 | SOHO3.3@1056_jp-morgan | justify 0.75 | mid 0.31 → mid 0.13 | after better |
| p12 | SOHO3.5@1056_jp-morgan | justify 0.5 | mid 0.22, tail 0.22 → mid 0.16, tail 0.13 | after better |

**Result: 12/12 better or equal, 6/12 better. P4 passes.**

What the eye saw:
- **Stretched rows** (p09, p11, p12): the long precedents and comps tables now read with house-like air, and the gap between the main table and the summary tables below roughly halves.
- **Centring** (6 of the 9 equal or better pairs): the page trades one empty band for two. Where content fills about 70% of the page (p05, p06, p10), the result looks finished.
- **Very short content** (p03, p04, p08, with lead 0.25 to 0.28): the block floats. The protocol's criterion (e) calls these equal to a tall tail, not better.

## What this means

- Closing mid gaps with row stretch is the change worth switching on. It is the gap AA found most damning (0.20 to 0.25 between exhibits), and it is removed on every page the guard allows: mid > 0.17 falls from 73 pages to 0.
- Centring is a weaker fix. It is honest under the lead-aware measure and costs nothing, but for content that fills less than about 55% of the page the real fix is upstream:
  - more content, or a larger type size where the house allows it (not tested here: the pass never exceeds the house size);
  - or a different arrangement, as wave 4 V's forms do.
- The yield gain (16 STRICT frames) is modest against the 274 to 281 zero-valid frames, most of which fail on fit, not space.

## Code (opt-in; full suite 1,182 passed, 6 skipped after merging research/benchmark-validity)

- `compose.distribute`, `BALANCE`, `JUSTIFY`, `TIGHTEN`, `_no_worse`, `_excess` and `_house_pt`.
- `compose.compose / distinct / _try (..., balance=False)`. `_advise` draws each pick in its own style.
- `compose.rule_values(..., top=None)` and `compose.score(..., top=None)`.
- `scripts/wave4_y_validator.values(..., top=None)`.
- Tests in `tests/test_compose.py`:
  - lead band from `top`;
  - a short page is distributed without a new collision, without smaller type and without type over the house;
  - a page within the limits stays as drawn;
  - `balance` is opt-in, and a pick carries its style.

## Not checked, and limits

- The eye calls are the agent's, not the owner's. They were blinded left/right, but the step taken is often visible: a centred page is recognisable.
- The owner rejected empty-band and sparse pages on board 3. Whether he would accept centred short pages is unknown, and that is the main open question.
- The default house and labelled or bullet panels cannot stretch rows without a renderer change, which was not made because of wave 4 W. That is why most changed pages are centred. Letting labelled rows honour `justify` would likely turn many "equal" centred pages into stretched ones; it was not tested.
- The ragged guard keeps Goldman pages from stretching beside labelled panels: 60 of 170 Goldman V0 pages remain over the limits.
- Only shape bands were measured, not pixel bands. AA measured pixel bands 0.02 to 0.07 above shape bands.
- `graphify update` was not run.
- The sweep and eye check ran on the renderer before the base merge at 7e5b181. That merge brought in base changes made since; if they include wave 4 W's fit calibration, the counts were not re-run on it.
