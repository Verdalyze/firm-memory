# HOR-r2 integrate-tells: the remaining renderer tells, on top of r1's fixes (protocol)

Registered before any "after" page is rendered. Results are appended below the line at the end; nothing above it changes once data exists.

## Question
Board 4: the owner picked the real bank page on 14 of 17 pairs (4 of 4 repeats consistent). HOR-r1 removed duplicated labels and fixed notes layout (board4-tells), and drew charts in the filing's grammar (bank-chart). Can three more opt-in renderer fixes remove a visible tell on at least 6 of the 17 base pages, with no new defect and no invented number?

## Baseline: "before" = r1-combined
Branch `hor-r2-integrate-tells` = `research/benchmark-validity` (30ed350) + `hor-r1-board4-tells` + `hor-r1-bank-chart` + `hor-r1-fill-density` + `hor-r1-owner-proxy` (merges clean). Driver: `firm-memory-hor/r2-integrate-tells/r2.py` (outside the repo: it reads bank pages).
- Profile: AG best (`wave5_ag.page_profile("best", key)`), then r1's keys from `r1-board4-tells/tells.json` (`all`, then the house entry), then `chart_style.profile(prof, g)` where the filing has a grammar.
- Spec: `chart_style.restyle(slide, g)` where the filing has a grammar.
- Draw: `wave5_ag.page("best", ...)`, with `chart_style.post(pptx, g)` after every render call.
- FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf.

Before numbers (check.json, before arm): 19 of 20 pages draw (CITI-DCF does not); 0 collisions, 0 table collisions, 0 overflow on all 19; wrapped cells 2 on MS-DCF, 0 elsewhere; 0 foreign number tokens on all 19. Type share / least share below 1.0: MS-DCF 0.84/0.74, CITI-FF 0.83/0.83 (scale 0.8), CV-COMPS 0.81/0.81, CV-PREC 0.82/0.82, MO-PREM 1.0/0.82, KR-COMPS 0.85/0.85, MO-DCF 1.0/0.73, EV-DCF 0.52/0.52.

## Before inventory (by eye on before | real, plus the drawn text)
Base pages = board 4's 17: GS-FF, GS-DCF, GS-PREC, MS-FF, MS-DCF, MS-PREC, CITI-PREM, JPM-FF, JPM-COMPS, JPM-DCF, CV-COMPS, CV-DCF, CV-PREC, EV-PREM, KR-COMPS, MO-PREM, MO-DCF. Outside: CITI-FF, CITI-DCF, EV-DCF.

Pages I opened before | real for this inventory: MS-DCF, MS-FF, MO-DCF, MO-PREM, KR-COMPS, EV-PREM, EV-DCF, CV-COMPS, JPM-DCF, CITI-FF. The marker tell on the other pages was read from the drawn text of the before pptx (every `<a:t>` run), not by eye.

- **T1: footnote markers drawn as plain text.** A marker attached to its label in the same run, drawn at full size on the baseline. The real pages set them as superscripts (seen on MS-DCF "(7)", CV-COMPS "(2)", JPM-DCF "⁸", MO-PREM "¹").
  - MS-DCF: "Terminal EBITDA (1)", "EBITDA Multiple (5)", "Implied Share Price Build (2)", "(/) FDSO (MM) (3)", bullets "projections(7)", "(5)", "(1)", "(7)".
  - MS-FF: "A Recent Unaffected Range (2)(3)", "B Analyst Price Target (5)", "Equity Value ($Bn) (4)", "Aggregate Value ($Bn) (1)", "… Multiple (5)", "(6)" in a basis and a label.
  - MS-PREC: "Take-Privates (1)".
  - CV-COMPS: "'25A/E Net Leverage(1)", "Mister Car Wash (Mgmt. Projections)(2)".
  - CV-PREC: "Foundation (1)", "Roche (1)", "Alere (2)", "Abbott (2)".
  - MO-PREM: digits glued to the label: "Share Price1", "Market Capitalization2", "(as of 06/30/2026)3", "Investors)4".
  - JPM-DCF: "Implied share price8", "Implied firm value ($mm) (post-IFRS)4".
  - Not counted (already Unicode superscripts in the spec): GS-DCF, JPM-COMPS, JPM-FF, MO-DCF.
  - Known limit, declared now: a marker that a wrapped table header puts alone on its own line (MS-DCF "1H'29 / (7)") stays plain, because a lone "(7)" cannot be told from a negative 7.
- **T2: type below house size.** Least share: MO-DCF 0.73 (the three sensitivity grids), MS-DCF 0.74 (the Terminal Value and sensitivity panels), EV-DCF 0.52, MO-PREM 0.82, KR-COMPS 0.85.
  - Diagnosis (debug trace before this protocol): the brief calls these height-limited, but the trace says otherwise.
    - On MO-DCF the grid row fails at the full page height at 9 pt, so it is width-bound: the "Implied Perpetuity Growth Rate" grid needs 3.46 in against 3.30 in.
    - On MS-DCF the "Discounted Cash Flow Build" table fails at 9.5 pt at full height, also width-bound.
    - KR-COMPS, MO-PREM and EV-DCF also fail on table width at the larger sizes.
  - In each case the cell side padding stays at its house-size value (W's `pad`, em of the house body) while the type shrinks.
  - By eye, KR-COMPS and EV-DCF draw larger than the bank's own page: their house size, from the auto profile, looks overstated. This is not a renderer defect.
- **T3: near-duplicate reference lines.** MS-FF draws a dashed line at $4.91 and another at $4.92, which read as one thick line, with two stacked labels above them.
- **Not targeted** (listed so they are not claimed):
  - T4, MS-DCF and MS-PREC: two note columns where the bank prints one (r1 deviation D1). One column is taller and would shrink the body.
  - T5, EV-PREM: the house body size is 18 pt where the bank's is about 10 pt. It comes from the auto profile (`style_extract` on the filing's other pages, via `wave4_q_teardown.profile_of`), not from render_pptx.py, so it is recorded, not fixed.
  - T6, CITI-FF: the reference-line labels sit under the plot, not above it.
  - From r1: chart design (JPM-FF), logos as text (GS-PREC, JPM-COMPS), GS-FF badges, CV's green headers, MO-PREM's repeated "($ in mm, except per share)" header and its two note columns (the bank prints one on that page), and MS-FF's notes, which lose their "1."–"6." numbering.

## Fixes (each opt-in, default off; the golden byte-identical test stays green)
- **F1 `notes.superscript`.** A footnote marker attached to text in the same run is drawn as a superscript run (`baseline="30000"`), with its characters unchanged. Two cases count as a marker:
  - "(n)", one or two digits, right after a letter, ")" or a space that follows a letter or ")". Repeated markers "(2)(3)" count too.
  - A single digit glued to the end of a word, after a lowercase letter or ")" ("Price1", "2026)3").
  - Never a run that is only "(n)", and never a digit after a digit or an uppercase letter ("FY2025", "Q4").
  - The text of the runs, joined, equals the original string, so the drawn number tokens are unchanged.
- **F2 `fit.pad_scale`.** When the fit caps the body type below the house size (`_type_cap`), the cell side padding (CELL_MX) scales by the same ratio, and is restored after. Tables and grids drawn at that size use the scaled padding in both measure and drawing.
- **F3 `lines.merge`.** Reference lines on a football field whose drawn positions are closer than 0.05 in (they read as one stroke) are drawn as one line with one label.
  - Merge only, and only pairs (a group of 3 or more is left as it is).
  - The line is drawn at the lower value's position. No value is changed or averaged.
  - The label holds both items, one per line, each as the renderer would print it alone (`label: value`, or the label alone where `labels.dedupe` finds it already shows the value). So each keeps its exact source value text.
- These three keys go on every page (`all`) and on K's sweep. No per-house reading is added.

## Bars (all must hold)
1. At least one inventory tell (T1–T3) is visibly removed on **≥ 6 of the 17 base pages**, compared with r1-combined, judged by me on the before | after | real sheets, which I must open.
   - T1 counts on a page when its listed markers are drawn raised and small.
   - T2 counts when the least share rises by ≥ 0.05 and the panel is visibly larger.
   - T3 counts when there is one line and one label.
2. **0 new defects on the 20 pages:** collisions, table collisions, overflow and wrapped cells are no higher on any page; type share and least share are no lower on any page; no page stops drawing; and on the sheets no new clipping, overlap or unreadable text.
3. **Least share ≥ 0.80 on ≥ 3 of the 5 type-limited pages** (KR-COMPS, MO-DCF, MO-PREM, MS-DCF, EV-DCF). The baseline already has 2 of 5 (KR 0.85, MO-PREM 0.82), so this needs one of MO-DCF, MS-DCF or EV-DCF to reach 0.80 while those two hold.
4. **0 invented numbers:** 0 foreign number tokens on every drawn page (`wave5_ag.foreign` on every drawn `<a:t>`, against the page's source spec, as r1 used).
5. **K's 478 frames no worse than** 214 zero-valid, 164 with ≥ 2 picks and 129 with a choice of form (AG best + r1's K keys + F1–F3).
6. The golden test and the full suite are green, after a final merge of `research/benchmark-validity`.

## Outputs
In `firm-memory-hor/r2-integrate-tells/`:
- `sheets/<page>.jpg`: before | after | real;
- `pages/<page>/{before,after}/best.{pptx,png,json}`;
- `pages/<page>/ours.png`: after, unmasked;
- `manifest.json` as `[{page, ours_png, real_png}]`, with real_png = `r1-board4-tells/pairs/<page>/real.jpg`, for round 3's graded scorer. No masking is done here.
- `check.json`, `kstats.json`.

No judge and no owner label are used.

---
## Results (appended after the data)

Full write-up: [../2026-12-23-hor-r2-integrate-tells.md](../2026-12-23-hor-r2-integrate-tells.md). There were no deviations: the fixes, keys and bars are as registered above.

| bar | result | verdict |
|---|---|---|
| 1. A tell visibly removed on ≥ 6 of 17 base pages | **8 of 17**. T1 on MS-FF, MS-DCF, MS-PREC, CV-COMPS, CV-PREC, JPM-DCF and MO-PREM; T3 on MS-FF; T2 on MO-DCF (least 0.73 → 0.82, grids 8 → 9 pt). | pass |
| 2. 0 new defects on 20 pages | 0: no metric is worse on any page; no page stops drawing; nothing new seen on the sheets | pass |
| 3. Least ≥ 0.80 on ≥ 3 of 5 | **3 of 5** (KR 0.85, MO-PREM 0.82, MO-DCF 0.82). MS-DCF stays at 0.74; EV-DCF goes 0.52 → 0.61. | pass |
| 4. 0 invented numbers | 0 foreign tokens on all 19 drawn pages, both arms | pass |
| 5. K no worse than 214 / 164 / 129 | 214 zero-valid, 166 with ≥ 2 picks, 131 with a choice of form; 0 frames gained or lost against AG best | pass |
| 6. Golden test and full suite green | 1328 passed, 7 skipped, after merging `research/benchmark-validity` (d724c23) | pass |
