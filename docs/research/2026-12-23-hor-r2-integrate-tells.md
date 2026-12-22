# HOR-r2 integrate-tells: superscript markers, padding that shrinks with the type, merged reference lines

Protocol: [protocols/HOR-r2-integrate-tells.md](protocols/HOR-r2-integrate-tells.md). It was committed with the before inventory, before any after page was drawn.

Code (all opt-in, default off) is in `src/firm_memory/render_pptx.py`, with 4 tests in `tests/test_render_pptx.py`. The driver and every image are kept outside the repo, because they read bank pages, in `firm-memory-hor/r2-integrate-tells/`:
- `r2.py` and `r2.json` (the keys);
- `pages/<page>/{before,after}/`;
- `sheets/<page>.jpg` (before | after | real);
- `zoom-*.png` (before over after, around each marker);
- `check.json`, `kstats.json`, `exact-after.json`;
- `manifest.json` with `pages/<page>/ours.png`.

No judge was run. No owner label was opened.

## Short version
- **Baseline "r1-combined"** = AG best + r1 board4-tells keys + r1 bank-chart grammar (`restyle` / `profile` / `post` around every render), all four r1 branches merged.
- **A tell removed on 8 of the 17 base pages** (bar ≥ 6): **pass**.
- **0 new defects on the 20 pages**: **pass**. No collision, overflow or wrapped-cell count rose, no type share or least share fell, and no page stopped drawing.
- **Least share ≥ 0.80 on 3 of the 5 type-limited pages**: **pass, narrowly**. Two of the three were already there. The new one is MO-DCF (0.73 → 0.82). MS-DCF did not move (0.74).
- **0 invented numbers**: 0 foreign number tokens on all 19 drawn pages in both arms; 0 on the 592 K pick specs.
- **K's 478 frames:**
  - 214 zero-valid (the same as before);
  - 166 with ≥ 2 picks (was 164);
  - 131 with a choice of form (was 129);
  - 0 frames gained or lost a valid page.
- **Golden test and full suite green:** 1328 passed, 7 skipped, after a final merge of `research/benchmark-validity` (d724c23).

## The three fixes (opt-in keys; set on every page and on K's sweep, with no per-house reading)

| key | what it does |
|---|---|
| `notes.superscript` | A footnote marker attached to text is drawn as a superscript run, with its characters unchanged. A marker is "(n)" or "(n)(m)" after a word, ")" or "%", or one digit glued to a word's end ("Price1"). A lone "(7)" is a number and is never touched, nor are "FY2025" or "Q4". |
| `fit.pad_scale` | When the fit caps body type below the house size, the cell side padding shrinks in the same ratio, in both measuring and drawing. |
| `lines.merge` | Two football-field reference lines drawn closer than 0.05 in become one line, at the lower value, with a two-line label. Each value is printed as it would be alone ("Unaffected Share Price: $4.91" / "1M Unaffected VWAP: $4.92"). No value is moved or averaged. Groups of 3 or more are left alone. |

## What the trace found before the fix (registered)
The brief called five pages height-limited. The debug trace says otherwise: at the next size up, MO-DCF, MS-DCF, KR-COMPS, MO-PREM and EV-DCF fail on table or grid **width**, even when the panel is offered the whole page height.
- MO-DCF's growth-rate grid needs 3.46 in against the 3.30 in it gets at 9 pt.
- The padding stayed at its house-size value while the type shrank.

So fix (ii) is padding that scales with the type, not a notes-anchor move. AE's anchor correction is already in AG best for the auto-profile pages.

## Per page, read on the sheets and zoom crops

**Changed and better (8 base pages):**
- **MS-FF:**
  - The 4.91 and 4.92 lines are now one dashed line with one two-line label. Before, it was two lines reading as one thick stroke, with labels stacked in two tiers.
  - "(2)(3)", "(5)", "(4)", "(1)" and "(6)" are raised and small, as on the bank page.
- **MS-DCF:**
  - Markers in the bullets, the panel title ("Implied Share Price Build ⁽²⁾"), the Terminal Value labels and the FDSO row are raised.
  - The header "1H'29 / (7)" stays plain: a wrapped header puts the marker alone on its own line (a limit declared in the protocol).
  - Type unchanged.
- **MS-PREC:** "Take-Privates ⁽¹⁾" is raised.
- **CV-COMPS:** "Leverage⁽¹⁾" and "(Mgmt. Projections)⁽²⁾" are raised. The bank's page sets them this way.
- **CV-PREC:** "Foundation ⁽¹⁾", "Roche ⁽¹⁾", "Alere ⁽²⁾" and "Abbott ⁽²⁾" are raised.
  - With the tighter padding, two headers re-wrap: "Enterprise Value ($bn)" and "NTM Sales Growth %" now take 2 lines instead of 3.
  - The type is unchanged (0.82).
- **JPM-DCF:** "Implied share price⁸" and "(post-IFRS)⁴" are raised, matching the bank's ⁸ and ⁴.
- **MO-PREM:** "Share Price¹", "Market Capitalization²", "(as of 06/30/2026)³" and "Investors)⁴" are raised.
- **MO-DCF:** the three sensitivity grids go from 8 to 9 pt (least 0.73 → 0.82). They are visibly larger and fill their slots, closer to the bank's page. The main table is unchanged at 11 pt.

**Changed, with no visible effect:** KR-COMPS. Its cell padding is smaller at the same 8.5 pt. On the sheet it is indistinguishable from before.

**Byte-identical PNGs (9 pages):** CITI-FF, CITI-PREM, CV-DCF, EV-PREM, GS-DCF, GS-FF, GS-PREC, JPM-COMPS, JPM-FF.

**Outside the base 17:**
- **EV-DCF** now draws at profile scale 1.0, not 0.5: share 0.52 → 0.83, least 0.52 → 0.61.
  - The main projection table is clearly readable and close to the bank's.
  - The lower table and the grid are still small.
  - The "2H '25" header now wraps to two lines (the bank's does not).
- **CITI-DCF** still does not draw.

## Checks (check.json)
Before → after on the 19 drawn pages:
- **Collisions, table collisions, overflow:** 0 → 0 everywhere.
- **Wrapped cells:** unchanged (MS-DCF 2 → 2).
- **Share and least:** only rises: MO-DCF least 0.73 → 0.82; EV-DCF 0.52 / 0.52 → 0.83 / 0.61.
- **Foreign tokens:** 0 → 0.
- **Drawn number runs:** rise slightly on MS-FF (119 → 123), MS-DCF (162 → 165), MO-PREM and EV-DCF. A marker split into its own run counts as one more run. The joined text is identical, which a test asserts.

## Not fixed (recorded)
- **MS-DCF type (0.74).** Its "Discounted Cash Flow Build" table is still width-bound at 9.5 pt after the padding scales. The side bullet column takes the width. Fixing it needs a layout change, not a fit change.
- **MS-DCF and MS-PREC two note columns** (r1's D1): untouched. One column is taller and would shrink the body.
- **EV-PREM house size.** The 18 pt (the bank's is about 10 pt) comes from the auto profile (`style_extract` via `wave4_q_teardown.profile_of`), not from render_pptx.py. By eye, KR-COMPS and EV-DCF also draw larger than their bank pages, so their house sizes look overstated too. "Type share" on those pages measures against a wrong target.
- **CITI-FF reference-line labels** are still under the plot. Moving them above means re-laying `_football_columns`, which was out of this round's fix list.
- **The marker in a wrapped table header** stays plain (MS-DCF "1H'29 (7)").
- **Unicode superscripts already in specs** (¹ ² …: GS-DCF, JPM-*, MO-DCF) are still drawn from a fallback face (AE saw HiraMaruPro / Libertine). They were not converted, so the drawn characters stay exactly as written.
- **Inline note markers inside JPM's run-on notes** ("…; 1 $646mm…") stay plain. They cannot be told from numbers safely.

## What this does not show
- Whether the owner, or round 3's graded scorer, now tells the pages apart less often. `manifest.json` (17 rows: `ours_png` unmasked after, `real_png` = r1's masked `pairs/<page>/real.jpg`) is ready for that. Nothing is masked here.
- The eye check is mine alone and is not blind. For the T1 count I opened the zoom crops (before over after) for all 7 marker pages, plus the full sheets of MS-FF, MO-DCF, EV-DCF and KR-COMPS, and before | after for MS-DCF and MO-PREM. I did not open the full after sheets of the 9 byte-identical pages; a byte-identical PNG cannot have changed.
- Before | real for the inventory was opened on 10 pages. The marker inventory on the others came from the drawn text.
- The K check is layout counts and spec-level numbers (`wave5_ag.exact`), not rendered K pages. So the superscripts and merges are not seen there.
- PowerPoint rendering (LibreOffice only). PowerPoint's own superscript offset may look different.
