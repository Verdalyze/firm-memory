# Wave 4 X: fidelity v2, a style % that does not reward shrunken pages

23 December 2026. Branch `wave4-x`. Protocol `docs/research/protocols/X-fidelity-v2.md`, committed (e976aed)
before any v2 code was written or any control was run. v2 was frozen in 40c56f2 before the test half ran.
Code: `src/firm_memory/fidelity.py` (`style_distance(..., version=2)`, `set_distance(..., version=2)`,
`STYLE_KEYS_V2`, `SCALE_V2`, new feature keys `ink`, `rules_y`, `row_fill`, `body_bottom`), `house.span(..., version)`
and `house.variants(..., fidelity_version=1)`. v1 stays the default everywhere, and the published numbers stay as they are.
Driver: `scripts/wave4_x_fidelity.py` (`faces`, `explore`, `validate dev|test`, `recompute`, `flips`).
Outputs: `<workspace>/firm-memory-wave4-x/`. This holds `validate-dev.json`, `validate-test.json`,
`recompute.json`, `flips.json`, the 29 typeface pairs in `faces/`, and the constructed controls in `controls/`. No model calls.
Full suite: 1,077 passed, 5 skipped. The golden test is untouched.

## Summary

1. **v2 drops `line_h` and all four rule terms. It adds the tallest empty band, the share of body rows with ink,
   and the last inked row above the footer zone.** The title, margins, chroma, left-edge alignment, title colour
   and palette terms are kept from v1.
2. **On the registered test half, v2 passes 5 of 6 requirements and fails one.**
   - Same filing vs cross-bank AUC: 0.895 (v1 0.909).
   - Shrink: v2 scores the shrunk page lower on 100% of test pages (v1 64%).
   - Empty band: 98% (v1 59%).
   - Density: 90.2% (v1 41%).
   - Greyscale −54, palette −50, 1600 px −0.9.
   - **Typeface fails.** v2 keeps every pair within 10 points (max 6.1; v1 max 11.6). But its median |Δ| is 3.1
     against v1's 2.5, and the protocol required it to be smaller.
3. **The cross-filing bank AUC rises from 0.689 to 0.743.** Dropping the rule and line terms did not cost
   discrimination at the bank level.
4. **Conclusions that flip under v2:**
   - Wave 2 G's "ranking picks the rejected variant on both football fields". Under v2 it picks the eye-preferred
     one on both.
   - Wave 3 L's LE-FF "style 4.6%" becomes 84%.
   - Wave 4 Q's rule 4 changes from failed to passed, and CV-PREC's shrunken render drops from 113% to −70%.
   - Wave 3 N's "a better face lowers style %": CITI14 moves 122.3 → 122.5 and MQ-FF 82.7 → 84.0.
   - Wave 4 T's critic table loses its ±40-point swings. T's registered decision does not change.
5. **New defects that v2 brings in:**
   - L's variants now score above the real targets (median 106 against 88).
   - Real pages with genuine white space score low (Macquarie summary 28.5).
   - Kroll renders fall to 9–15%, because they end above Kroll's footer band. That matches T's eye note ("an
     empty band across the bottom"), but the scale of the drop is large.
   - Q's CV-COMPS shrunken render is still level with the page-filling one (68.7 vs 67.2).
   - T's EV-COMPS critic page, which T rejected by eye, goes up under v2 (119 → 129). v1 put it down.

## 1. E's harness, reproduced

The pool is rebuilt from the main checkout's corpus: 120 pages, 6 banks, the same counts as E.

| | E published | v1 here (full pool) |
|---|---|---|
| same filing vs cross-bank AUC | 0.91 | 0.909 |
| same bank other filing vs cross-bank | 0.69 | 0.689 |

E's controls (greyscale, rotated palette, title −4%, jitter, 1600 px) are rerun on every pool page, not E's 18.
Test half under v1: greyscale −36, hue −33, title −8.3, jitter −4.1, 1600 px −1.7. That matches E's direction and size.

## 2. Controls (registered; built on the 800 px page)

The body region runs from the heading bottom + 0.01 H down to 0.85 H, across the inked width.

- **(a) shrink:** the body region scaled to 70% at its top-left.
- **(c) band:** a 0.25 H white band centred in the body.
- **(d) density:** every second inked row run of the body erased.
- **(b) typeface:** the same `.pptx` exported twice by LibreOffice, with only `<a:latin typeface>` changed:
  - Arial;
  - the measured face's open substitute (Centerview Cabin, Kroll Nunito Sans, Macquarie Lato, Citi Work Sans).

  The pairs are split as follows:
  - **dev:** wave 3 N's 4 refitted pairs plus 11 Q pairs;
  - **test:** 18 pairs from G, L and T.

I looked at the constructed PNGs, for example `controls/ex99c1_005-band.png` and the shrink of a Centerview page.

**Deviation, made before any scoring:** `_heading` searches only the top 30% of the page. Where its run reaches that
limit, the title has merged into a block below it, so the run is not a heading bottom. The body then starts at the
fallback 0.18 H. This was added after the first look at one page's control image, before any control was scored.

**Weakness of the density control as registered:** 5 of 59 dev pages and 5 of 61 test pages come out of it
unchanged. A frame or vertical rule joins all their rows into one run, so nothing is erased, and Δ = 0 counts as
"not lower". v2's 90.2% on test includes those 5 pages. On the pages that were actually thinned, v2 is lower on 55 of 56.

## 3. Design on dev (59 pages, 15 pairs)

| candidate (all keep title colour and palette) | AUC sf | shrink | band | density | face med / max |
|---|---|---|---|---|---|
| v1 | 0.904 | 0.44 | 0.34 | 0.46 | 3.7 / 25.2 |
| v1 − line_h | 0.911 | 0.46 | 0.31 | 0.48 | 2.5 / 30.8 |
| … + gap | 0.912 | 0.81 | 0.95 | 0.66 | 2.5 / 23.3 |
| … + gap, dark, row_fill | 0.906 | 0.78 | 0.95 | 0.78 | 3.1 / 15.4 |
| keep head rules + gap, row_fill, body_bottom | 0.904 | 0.83 | 0.92 | 0.70 | 3.4 / 37.1 |
| **v2: no rule terms + gap, row_fill, body_bottom** | 0.880 (0.895 full pool) | **0.98** | **1.00** | 0.88 | 2.5 / 6.5 |
| v2 + bands / ink / dark / lower | 0.86–0.88 | 0.92–1.0 | 0.98–1.0 | 0.85–0.86 | ≤ 3.2 / ≤ 7.7 |

AUC sf = same filing vs cross-bank AUC on dev pairs. The shrink, band and density columns give the share of pages scored lower.

Why the rule terms went:
- Shrinking a body region with ruled tables shrinks 50%-wide rules under the 40% cut-off. So the rule counts move
  either way.
- On the CITI-FF pair the head rule is found in Arial and lost in Work Sans. The pptx is the same and the boxes are
  the same, so the face alone decides whether a rule is "seen".

`body_bottom`'s pool IQR is about 0.001: almost every real page has ink up to the 0.88 H cut-off. So its spread is
floored at 0.01. Without the floor, a 0.002 move flipped the term (CV-FF pair, Δ −28).

Dev fails density, 0.88 against the 0.9 needed, because of the 5 no-op pages. No candidate passed every dev
requirement, so the best one was frozen, as the protocol allows ("smallest set that passes" did not exist).

## 4. Test result (registered; 61 pages, 18 pairs; AUC on the full pool)

| requirement | v1 | v2 | |
|---|---|---|---|
| 1. AUC same filing ≥ 0.85 | 0.909 | **0.895** | PASS |
| 2. shrink lower ≥ 90%, beats v1 | 64%, −4.6 | **100%, −31.9** | PASS |
| 3. typeface \|Δ\| ≤ 10 on ≥ 90%, median ≤ 5, below v1's | 94%, 2.5, max 11.6 | 100%, 3.1, max 6.1 | **FAIL** (median not below v1's) |
| 4. band lower ≥ 90%, beats v1 | 59%, −1.0 | **98%, −30.5** | PASS |
| 5. density lower ≥ 90%, beats v1 | 41%, 0.0 | **90.2%, −19.4** | PASS |
| 6. greyscale, palette ≤ −20; 1600 px \|med\| ≤ 5 | −36, −33, −1.7 | −54, −50, −0.9 | PASS |

Secondary:

| measure | v1 | v2 |
|---|---|---|
| same bank other filing AUC | 0.689 | 0.743 |
| whole-bbox shrink (a2) lower | 100%, −54 | 100%, −85 |
| title −4% lower | 85% | 92% |
| jitter lower | 74% | 79% |

**Verdict as registered:** v2 fixes the shrink, band and density defects by large margins. It does not beat v1 on
the typeface control's median. What v2 does do on typeface: it removes v1's outliers (worst pair 6.1 points against
11.6 on test, and 6.5 against 25 on dev). Its median movement is slightly larger. Do not cite v2 as "face-invariant
beyond v1".

## 5. Recomputation of waves G, K, L, Q, T (and N) under v2

Each page is scored against the same references and floor its wave used: G's `references` (never the target, never
its type), `floor_set` excluding the bank, E's frozen scale for v1 and `SCALE_V2` for v2. v1 reproduces the published
numbers to a median of 1.0 point (G), 1.1 (L), 0.1 (Q) and 1.0 (T); the largest gap is 5.4, on L's LE-PREC v1. The small gaps
are most likely the floor pages' features, recomputed here, against E's cache. **Wave 3 N is not reproduced**:
N scored against a reference folder that is not recorded. With the target filing's Citi pages, CITI14 reads
64.5 → 56.8 (published 69.5 → 62.2), the same fall. N's other pages are scored here on G's frames. **Wave 3 K**
reports no style % number: its headlines rest on `compose.difference`. Nothing to recompute.

### Wave 2 G

| claim | v1 (recomputed) | v2 | flips? |
|---|---|---|---|
| CV-FF ranking (style/100 + compose) | v1 table-below 1.84 > v2 strip 1.56: the reject on top | **strip 1.71 > table-below 1.69** | **yes**: v2 ranks the near page first |
| MO-FF ranking | table-below 1.66 > strip 1.64: the reject on top | **strip 1.52 > table-below 1.47** | **yes**: v2 ranks G's accept first |
| LE-DCF v2 (rows12) above its real page | 111.8 vs 100.6 | 148.3 vs 131.5 | no: still above the real page |
| variants median / real median | 76 / 95 | 84 / 87 | narrows: the 19-point gap becomes 3 |

### Wave 3 L

| claim | v1 | v2 | flips? |
|---|---|---|---|
| variant median | 62 (published 63) | **106** (real targets 88) | **yes**: v2 puts L's variants above the real pages |
| LE-FF "style 4.6%" | 4.0 | **83.7** | **yes**: the 4% came from `line_h`, the top rule and the foot rule, not the colours L named |
| KR-PREC v1 | 61.5 | 9.5 | falls: ends above Kroll's footer band |

### Wave 4 Q (in-sample: Q's pages were dev data for v2's design)

| claim | v1 | v2 | flips? |
|---|---|---|---|
| CV-COMPS real / before / after | 80 / 106 / 55 | 62 / 69 / 67 | partly: the shrunken render no longer wins by 50 points, but it is still level |
| CV-PREC real / before / after | 70 / 113 / 52 | **88 / −70 / 34** | **yes**: real > filled > shrunken |
| JPM-COMPS real / before / after | 71 / 93 / 100 | **108 / 14 / 87** | **yes**: the empty-band render is marked down |
| 13 pages, median before → after (real) | 92.5 → 86.6 (93.8) | **79.8 → 86.9** (87.6) | **yes**: a fall becomes a rise |
| rule 4 (test 7: a fall of more than 5 counts against the fixes) | 92.5 → 83.3: **failed** | 79.8 → 79.8: **passes** | **yes** |
| pages after > before / after < before | 3 / 5 | 4 / 4 | |

### Wave 4 T

| claim | v1 | v2 | flips? |
|---|---|---|---|
| valid-only median a / b / c | 64 / 59 / 64 | 72 / **77** / 75 | ordering: b goes from lowest to highest |
| (b) − (a), invalid = 0, 8 tasks | −21.1 (−54.3, +5.3) | −19.9 (−51.5, +4.3) | no |
| (c) − (a), 12 tasks | −0.2 (−10.5, +10.8) | +0.9 (−1.1, +3.1) | sign only; the interval still covers 0, so the registered decision ("neither arm materially raises quality") stands |
| critic a → c: LE-FF, LE-PREC, MQ-PREC, EV-COMPS | 39→48, 44→91, 98→59, 92→72 | 84→90, 132→125, 113→115, 119→129 | **yes**: the ±40-point swings T tabulated were v1 artefacts. But v2 raises EV-COMPS c, which T rejected by eye; v1 had lowered it |
| b vs a on the 4 shared tasks (LE-PREC, KR-PREC2, LE-FF, MQ-SUM) | 44/44, 66/66, 39/64, 63/54 | 132/124, 9/15, 84/104, 54/50 | LE-PREC and KR-PREC2 are no longer equal |

### Wave 3 N (not reproduced exactly; dev pairs)

| page | v1 before → after | v2 before → after |
|---|---|---|
| CITI14 | 64.5 → 56.8 | 122.3 → 122.5 |
| MQ-FF | 93.7 → 90.2 (published 108 → 82) | 82.7 → 84.0 |
| CV-FF | 60.4 → 61.4 | 84.5 → 81.5 |
| KR-PREC | 61.7 → 55.4 | 6.0 → 3.8 |

**N's finding flips under v2:** "style % falls on all four pages that changed" becomes +0.2, +1.3, −3.0 and −2.2.
That is within the typeface tolerance.

## What failed, and what v2 still cannot see

- **Registered failure:** the typeface median (3.1 against v1's 2.5 on test).
- **Density control:** 5 of 61 test pages are not thinned at all, so the 90% bar was nearly unreachable by construction.
- **v2 is blind to everything v1 is blind to, and also to rules and line height.** It now rates L's padded, filled
  variants above the real targets (106 vs 88). Filling the page with ink is what it rewards: the mirror image of
  v1's defect. T's EV-COMPS critic page (projections padding, unreadably small type) goes up.
- **Real pages with real white space score low:** the Macquarie summary scores 28.5 and Evercore premiums 29–58. The
  gap and body-bottom terms assume the house fills the page, which is usually but not always true.
- **Kroll renders fall to 9–15%.** They are right to be lower (an empty band at the bottom, by T's eye). But the size of
  the drop rests on one feature, `body_bottom`, whose pool spread is degenerate (floored at 0.01).
- **CV-COMPS** (the motivating page) is only half-fixed: before 68.7, after 67.2.

## Use

- v2 is opt-in: `fidelity.set_distance(f, refs, scale, version=2)`, `house.span(..., version=2)` and
  `house.variants(..., fidelity_version=2)`.
- Use it for layout and fit work, where v1 points the wrong way (Q, G's football-field ranking).
- Do not use either version to judge typefaces or padding.
- Neither version has a human anchor yet. Board 2 found that choices between acceptable pages are noise for the
  owner (1/6 consistency).

## Not checked

- No human or model judge on any v2 ordering. All eye calls (the T and G sheets, the constructed controls) are mine.
- v2's spreads come from the same 120-page pool that the AUC is computed on. This is label-free, as in E.
- The typeface pairs change the face only. Real face changes also change the fitter's sizes and breaks; N's 4 pairs
  do that and sit in dev.
- No re-run of `house.variants` with `fidelity_version=2` end to end (no generator calls were spent).
- The bank-level ceilings and floors in E's table were not recomputed under v2.

> Typeface control re-run on corrected renders (requirement 3 still fails; published numbers reproduce exactly): `docs/research/2026-12-23-fontfix-corrections.md`.
