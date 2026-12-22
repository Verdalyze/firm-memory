# Font-fix corrections: wave 3 N and wave 4 X re-run on corrected renders

22 December 2026. Branch `fontfix-rerun`. Driver `scripts/fontfix_rerun.py`; wave 3 N's own drivers (`scripts/wave3_n_measure.py`,
`scripts/wave3_n_type.py`) and wave 4 X's (`scripts/wave4_x_fidelity.py`) unchanged. Outputs, including the PNGs, PDFs and JSON:
`<workspace>/firm-memory-fontfix/`. No model calls. No protocol or earlier write-up text was edited.

The bug (fixed in 7340341, `render: carry installed font files into the private LibreOffice profile`): LibreOffice on this
machine draws only its bundled faces when it cannot see the user's fonts. Any other named face falls back to Linux
Libertine, a serif.

## Summary

1. **The published N and X numbers do not change. Their renders were not broken.** Both waves ran with
   `FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf`, and under that setting the old renderer already drew Work Sans,
   Cabin, Nunito Sans, Lato and the macOS Arial. The saved N PDFs say so (`pdffonts`, section 1). Re-run with the fix and the
   same setting, all 20 N PNGs and all 58 X PNGs are **byte-identical** to the published ones.
2. **The bug bites when `FONTCONFIG_FILE` is not set.** Then the old renderer draws every non-bundled face in Libertine
   (shown on the same CITI14 deck and on all 29 X pairs, section 1). The fix repairs this: in that setting the four
   non-Arial faces now draw correctly, and all 29 X "measured face" PNGs and the four N "after" PNGs are byte-identical to the
   published ones.
3. **One thing does move in that setting: the Arial leg.** Without `FONTCONFIG_FILE`, LibreOffice has no macOS Arial, so
   "Arial" is drawn in its metric twin Liberation Sans. All 29 X Arial-leg PNGs and 16 of the 20 N PNGs (every Arial-set one) differ from the published ones. This is a different baseline, not a font fallback. Its effect is in sections 2 and 3.
4. **Wave 4 X's registered typeface requirement still FAILS, with the fix, in both settings.** v2's median |Δ| is not below v1's.
   - Published and re-run with `FONTCONFIG_FILE`: v1 2.5, v2 3.1. Identical.
   - Re-run without it: v1 2.5, v2 2.8.
5. **The classifier's candidates used the intended faces and the identification does not change.** All 36 candidates draw as
   36 distinct faces. All ten banks keep their face and class; one margin moves (J.P. Morgan 1.07 to 1.05).

## 1. Evidence on the old outputs (`pdffonts`)

N saved PDFs for every page, so its faces can be read directly. X saved only PNGs, so its old renders were re-made two ways and
compared byte by byte.

| old output | what it drew | verdict |
|---|---|---|
| N `after/pdf/CITI14.pdf` | WorkSansRoman-Regular, -Bold | intended |
| N `after/pdf/CV-FF.pdf` | Cabin-Regular, -Bold | intended |
| N `after/pdf/MQ-FF.pdf` | Lato-Regular, -Bold | intended |
| N `after/pdf/KR-PREC.pdf` | NunitoSans-Regular, -Bold | intended |
| N `before/pdf/*.pdf` and the six Arial oracles | ArialMT family (macOS Arial) | intended |
| N `degrade/CITI14.pdf`, `degrade/CV-FF.pdf` | LinuxLibertineG, FrankRuhlHofshi-Bold | deliberate, N's "missing font" test |
| X `faces/*-face.png`, 29 files | byte-identical to a fixed re-run **with** `FONTCONFIG_FILE`; the re-run's `pdffonts`: Cabin 12, Lato 7, Nunito Sans 6, Work Sans 4 pairs | intended |

What the old renderer does without `FONTCONFIG_FILE` (old code from 7340341^, same decks, `pdffonts`):

| deck set | old renderer, no `FONTCONFIG_FILE` | fixed renderer, no `FONTCONFIG_FILE` | fixed, with `FONTCONFIG_FILE` |
|---|---|---|---|
| CITI14 "after" | LinuxLibertineG, FrankRuhlHofshi-Bold (12 faces) | WorkSansRoman-Regular, -Bold | WorkSansRoman-Regular, -Bold |
| X 29 "measured face" legs | Libertine on **29 of 29** | Cabin / Lato / Nunito Sans / Work Sans on 29 of 29 | the same |
| X 29 "Arial" legs | LiberationSans | LiberationSans | ArialMT (macOS Arial) |

I looked at one pair (L-KR-PREC variant 1): the old no-`FONTCONFIG_FILE` render is set in a serif; the fixed one is a sans.

## 2. Wave 3 N, the four changed pages

Setting A is the published run. Setting B is the fixed renderer with `FONTCONFIG_FILE`: **identical to A on every number below**
(20 of 20 PNGs byte-identical, so title ratio, w/h, line count and every style % repeat exactly). Setting C is the fixed
renderer without `FONTCONFIG_FILE`. Only the "before" legs change in C, because they are set in Arial. The "after" legs are
byte-identical to A.

Title height ratio (drawn / real), title ink width / height (real page in the first column), line count (`pdftotext`):

| page | | h-ratio A=B | h-ratio C | w/h real | w/h A=B | w/h C | lines A=B | lines C |
|---|---|---|---|---|---|---|---|---|
| CITI14 | before | 0.944 | **1.056** | 38.43 | 37.50 | **33.62** | 277 | 277 |
| CITI14 | after | 1.000 | 1.000 | 38.43 | 38.14 | 38.14 | 277 | 277 |
| CV-FF | before | 1.00 | 1.00 | 11.24 | 9.00 | 9.00 | 63 | 63 |
| CV-FF | after | 1.04 | 1.04 | 11.24 | 8.39 | 8.39 | 63 | 63 |
| MQ-FF | before | 0.963 | **1.000** | 14.40 | 8.83 | **8.55** | 78 | 78 |
| MQ-FF | after | 0.926 | 0.926 | 14.40 | 8.97 | 8.97 | 78 | 78 |
| KR-PREC | before | 0.543 | 0.543 | 10.55 | 15.65 | 15.65 | 94 | 94 |
| KR-PREC | after | 0.543 | 0.543 | 10.55 | 15.00 | 15.00 | 94 | 94 |

Changes from the Arial baseline alone: CITI14 and MQ-FF "before". The N write-up's CITI14 claim (title height ratio 0.94 to 1.00,
w/h 37.5 to 38.1 against the bank's 38.4) holds on the macOS-Arial baseline it used. Against a Liberation Sans baseline the
Arial title is already 1.056 high and 33.6 wide, and Work Sans moves it to 1.00 and 38.1. The after-state, which is what the
profile uses, is the same in both.

Style % before to after. "N published" is N's own folder score (its reference folder was not kept, so I could not reproduce
it; it is unchanged because the PNGs are byte-identical). v1 and v2 are scored in wave 4 X's frame (same references and floor
as X's `recompute`); X's recomputed numbers for these pages are reproduced exactly in B.

| page | N published (A=B) | v1 A=B | v1 C | v2 A=B | v2 C |
|---|---|---|---|---|---|
| CITI14 | 69.5 to 62.2 | 64.5 to 56.8 | 56.1 to 56.8 | 122.3 to 122.5 | 120.6 to 122.5 |
| CV-FF | 45.0 to 42.2 | 60.4 to 61.4 | 59.0 to 61.4 | 84.5 to 81.5 | **58.0** to 81.5 |
| MQ-FF | 108.2 to 81.6 | 93.7 to 90.2 | 92.4 to 90.2 | 82.7 to 84.0 | 80.3 to 84.0 |
| KR-PREC | 54.8 to 53.4 | 61.7 to 55.4 | 61.1 to 55.4 | 6.0 to 3.8 | 5.2 to 3.8 |

Reading: the fix changes none of the published N or X numbers. The setting without `FONTCONFIG_FILE` moves the "before" legs
because of the Arial baseline, not because of a bad face:

- CITI14 v1 "face lowers style %" becomes 56.1 to 56.8, a slight rise. In A and B it is a fall of 7.7. N's reading that a
  better face lowers v1 style % holds on the macOS-Arial baseline only. It was already reported as a `line_h` artefact.
- CV-FF v2 "before" drops from 84.5 to 58.0. Cause: the right-margin feature on the Arial leg jumps from 0.035 to 0.124 (one
  right-edge glyph's ink crosses the detector's threshold), which is the margin term's known fragility, not a face effect.

## 3. Wave 4 X, the typeface control (requirement 3), 18 test pairs

Same pairs, same references and floor, same frozen v1 (E's scale) and frozen v2 (`SCALE_V2`). Only the renders are redone.
Registered requirement: v2 |Δ| ≤ 10 on ≥ 90% of pairs, median |Δ| ≤ 5, and v2's median below v1's.

| render setting | v1 median / within 10 / max | v2 median / within 10 / max | requirement 3 |
|---|---|---|---|
| published (X) | 2.5 / 94% / 11.6 | 3.1 / 100% / 6.1 | **FAIL** (median not below v1's) |
| fixed, with `FONTCONFIG_FILE` | 2.46 / 94.4% / 11.6 | 3.14 / 100% / 6.1 | **FAIL**, identical |
| fixed, without `FONTCONFIG_FILE` | 2.54 / 94.4% / 10.4 | 2.81 / 100% / 7.6 | **FAIL** (2.81 is not below 2.54) |
| old renderer, without `FONTCONFIG_FILE` (the bug, counterfactual) | 5.82 / 72.2% / 22.6 | 3.28 / 83.3% / 33.3 | FAIL (within 10 under 90%) |

The dev pairs (N's four plus Q's 11) under the same settings:

| render setting | v1 median / within 10 / max | v2 median / within 10 / max |
|---|---|---|
| published (X) | 3.7 / 86.7% / 25.2 | 2.5 / 100% / 6.6 |
| fixed, with `FONTCONFIG_FILE` | 3.69 / 86.7% / 25.2 | 2.48 / 100% / 6.6 |
| fixed, without `FONTCONFIG_FILE` | 2.94 / 80.0% / 26.5 | 2.76 / 93.3% / **23.5** |

The 23.5 is N's CV-FF pair, the margin-term jump above. It is on the Arial leg of a dev pair, and dev is not the registered
test.

**Verdict.** The registered typeface requirement fails on the corrected renders, as before, and by the same margin in the
setting X ran in. Without `FONTCONFIG_FILE`, v2's median is 2.81 against v1's 2.54: still not below. The registered 5 of 6
verdict in X's write-up is unchanged. Nothing in X flips. (X's other five requirements do not depend on typeface renders.)

## 4. The classifier's candidate renders (wave 3 N step 1)

The classifier renders each of 36 candidate faces through `render_pptx.to_png`, so it was exposed to the same bug.

- **N's candidate PNGs were not kept** (only `cls.log` and `type.json`), and the 22 open fonts it used had to be fetched again
  (Google Fonts, main branch, and Gillius ADF from the Debian package), so the re-run uses upstream's current files. The
  scratch directory and a `fonts.conf` that includes `/opt/homebrew/etc/fonts/fonts.conf` stand in for N's.
- **Faces drawn.** `pdffonts` on a re-run candidate deck (sample 1, one word per line, with `FONTCONFIG_FILE`) gives **36
  distinct faces, one per candidate**, including Gill Sans, Gillius ADF, Istok Web, Work Sans, Cabin, Lato, Nunito Sans,
  Verdana and Georgia. No Libertine. N's own `type.json` agrees: the candidates' features differ, which a fallback would
  not allow.
- **Without `FONTCONFIG_FILE`** the fixed renderer draws 13 faces: Cabin, Lato, Nunito Sans, Work Sans, Gill Sans, Futura, Avenir Next, Georgia,
  Verdana, Noto Sans, Liberation Sans, Carlito and, for Times New Roman, Liberation Serif. The other 23 candidates are not
  installed and would fall back. So the classifier needs the candidate directory on `FONTCONFIG_FILE`, as N's header says.
- **Identification re-run on the 14 title lines** (`scripts/wave3_n_type.py`, all 36 candidates, with `FONTCONFIG_FILE`):

| bank | published top class (face), margin | re-run top class (face), margin | changes |
|---|---|---|---|
| Morgan Stanley | Arial/Helvetica (Helvetica), 1.18 | same | no |
| Goldman Sachs | Arial/Helvetica (Arial), 1.03 | same | no |
| J.P. Morgan | Arial/Helvetica (Liberation Sans), 1.07 | same, **1.05** | margin only |
| Citi | Verdana / Sora / Work Sans, 1.02 | same | no |
| Centerview | Gill (Gill Sans), 1.24 | same | no |
| Leerink | Arial/Helvetica (Arial), 1.03 | same | no |
| Evercore | Arial/Helvetica (Helvetica), 1.26 | same | no |
| Moelis | Arial/Helvetica (Helvetica), 1.00 | same | no |
| Macquarie | Lato, 1.01 | same | no |
| Kroll | Nunito Sans, 1.08 | same | no |

**No bank's identified face changes.** Per-sample, the top three faces and their distances are identical on all 14 lines to
two decimals except Kroll's first line (5.22 to 5.23). Ranks 4 and 5 differ on two lines (J.P. Morgan's italic line: Open
Sans 11.7 and Istok Web 12.1 became Istok Web 11.6 and Public Sans 11.8; Citi: Nunito Sans 11.8 and Figtree 12.2 became
Figtree 12.2 and Mulish 12.8). I attribute those to the re-fetched font files, not to the fix: their distance to the winner is
unchanged. I cannot rule out a small effect of the different file versions on the margins elsewhere.

## Not done

- N's original style-% folder numbers (69.5 to 62.2 and so on) were not recomputed, since N's reference folder is gone. They
  are carried by the byte-identical PNGs.
- PowerPoint and Keynote were not used; this is LibreOffice only.
- The wave 4 Q and T fonts were not audited. X's pairs read from Q's and T's decks, but those waves' own PNGs and style numbers were
  not re-rendered. If they ran without `FONTCONFIG_FILE`, their non-Arial faces were Libertine; I did not check.
- The fix keeps Arial, Helvetica, Calibri, Cambria, Times and Courier on LibreOffice's bundled twins by design. Any run
  without `FONTCONFIG_FILE` therefore draws "Arial" as Liberation Sans, which is a different baseline from the published runs.
