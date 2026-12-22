# HOR-r1 board4-tells: remove the renderer tells on board 4's pages (protocol)

Registered before any "after" page is rendered. Results are appended below the line at the end; nothing above it changes once data exists.

## Question
Board 4: the owner picked the real bank page on 14 of 17 pairs, with 4 of 4 repeats consistent. AG listed concrete renderer defects on the kept pairs. Can opt-in renderer fixes remove those visible tells without adding a defect or a number?

## Baseline ("before")
AG's best configuration on the 20 Q pages, re-rendered today with `scripts/wave5_ag.py`'s `page("best", ...)` (FONTCONFIG_FILE set). Before registering, I checked that all 19 drawn pages are byte-identical PNGs to AG's `firm-memory-wave5-ag/pages/<page>/best.png`. CITI-DCF does not draw.

## Inventory (by eye, before | real, all 20 pages, done before this protocol)
- **Duplicated label** (the label already carries the value, and the renderer appends it again):
  - CITI-PREM: "Median: 40%: 40%".
  - GS-FF: "Offer: $ 16.50: 16.50".
  - GS-PREC: "Rehab Median: 8.9 x: 8.9 x", plus Combined and LTAC the same.
  - MS-FF: four line labels drawn as label then value ("Offer Price: $9.00" over "9.00"); the inline "1M Unaffected VWAP: $4.92: 4.92"; "Average: $7.17: 7.17".
  - JPM-FF: "Offer price: $8.50: 8.50".
  - CITI-FF: "Current Share Price: $7.21: 7.21" and "Transaction Share Price $14.25: 14.25", drawn over each other.
- **Notes layout:**
  - A sentence split across two note columns, where the bank prints one column: CITI-PREM, CITI-FF, MS-PREC, MS-DCF.
  - Labels ("Source:", "Note:", "(1)", "1.") run inline, where the bank hangs them in a label column: CV-COMPS, CV-DCF, MO-DCF, MO-PREM. MO's bank pages also set the notes in two columns ending well short of the page edge. Ours run in one column to the page number.
- **Type below house size** (AG's log): CV-COMPS 0.62, EV-DCF 0.52, CV-PREC 0.75, MO-DCF 0.73 (least), MS-DCF 0.84/0.74, MO-PREM 0.82 (least), KR-COMPS 0.85.
  - Where the fit binds (my debug trace):
    - CV-COMPS: one 3-line header needs 4 lines, because spare width is spread evenly and the company column takes 2.8 in.
    - CV-PREC: the text columns (target, acquirer) are measured unwrapped. The bank wraps them to 2 lines.
    - KR-COMPS, MO-*, MS-DCF and EV-DCF: height binds (row count and the notes zone).
- **Other** (not targeted here; listed so they are not claimed):
  - EV-PREM type above house size, from a mismeasured house size.
  - Logos replaced by text (GS-PREC, JPM-COMPS).
  - Chart design (JPM-FF, MS-FF, CITI-PREM's legend and colours).
  - Missing A–D badges (GS-FF).
  - Mixed type sizes across the MO-PREM tables.

## Fixes (every one opt-in, default off; the golden byte-identical test stays green)
- **F1 `labels.dedupe`.** A reference-line, marker or bar-line label is drawn alone when it already shows the value's number, so there is no ": value" suffix and no second value line. Values are compared as numbers, at the value's printed precision.
- **F2 `notes.reflow`.** Note columns break only between whole paragraphs. The renderer uses the fewest columns (from 1 up to the profile's count) whose height fits `max_h`. The notes' right edge is clamped to the body's right margin (1 − margin).
- **F2 `notes.hang`.** A leading label (Source:/Sources:/Note:/Notes:/(n)/n.) is drawn in its own label column, with the text wrapped beside it.
  - Set only for houses whose real pages hang their labels, read by eye: CV, MO.
  - MO also gets `columns: 2` and `x1` from its real page.
  - These are by-eye house readings, declared here (like W's HOUSE_FACE).
- **F3 `fit.head_widths`.** Spare table width goes first to columns whose header would otherwise wrap past `header_lines`.
- **F3 `fit.wrap_text`.** Text columns other than the first may wrap to `cell_lines` when the unwrapped widths do not fit.
- **F3 `fit.header_lines`.** Read from the real page by eye (CV: 3).

"After" = AG best + F1 + F2 reflow on every page and in the K sweep profiles, plus F2 hang and F3 where stated. The exact keys are written to `firm-memory-hor/r1-board4-tells/tells.json` before the after render.

## Pages and checks
- **Pages:** the 20 Q pages, before and after, in identical conditions (same driver, profile, font configuration and size). The 17 board-4 base pages are the 20 minus CITI-DCF, CITI-FF and EV-DCF.
- **Eye check:** a contact sheet (before | after | real) for every page. I read every sheet and list per page the tells removed, the tells left, and any new defect.
- **New-defect checks** on all 20 pages:
  - collisions (collide, with and without tables);
  - overflow (W's `overflow`);
  - wrapped cells (W's `wrapped`);
  - type share and least share (must not fall);
  - scale (must not fall);
  - the eye check for clipping and unreadable type.
- **Numbers:** AG's `foreign()` on every drawn page against its spec (waves C/L/T/V check). Must be 0.
- **K's 478 frames:** an "after" sweep of AG best plus the opt-ins that apply to K profiles (F1, F2 reflow). Counts must be no worse than AG best: zero-valid ≤ 214, ≥2 picks ≥ 164, choice of form ≥ 129.
- **Proxy-ready set:** for each of the 17 base pages, `pairs/<page>/{ours.jpg,real.jpg}`, masked and resampled exactly as board 4 (`wave5_ag_board.prepared`, same boxes, JPEG q85). No judge is run here.

## Success bar (each reported pass/fail)
1. Visible tells removed on ≥ 5 of the 17 base pages, by the before/after eye check.
2. 0 new defects on any of the 20 pages (overlap, clipping, overflow, unreadable type).
3. Golden test green; full suite green.
4. 0 invented numbers.
5. K-frame counts no worse than AG best (214 / 164 / 129).

---
## Results (appended after the data)

Data: `firm-memory-hor/r1-board4-tells/`. Write-up: [2026-12-23-hor-r1-board4-tells.md](../2026-12-23-hor-r1-board4-tells.md).

**Deviation D1** (applied after the first after-render): `notes.reflow` takes fewer columns than the profile's count only when the block is no taller. The registered rule made the notes taller on MS-DCF (least type 0.74 → 0.68) and MS-PREC (1.00 → 0.95).

| criterion | registered rule | with D1 |
|---|---|---|
| 1. tells removed on ≥5 of 17 base pages | pass | **pass: 10 of 17** |
| 2. 0 new defects on 20 pages | **fail** (type shrank on MS-DCF, MS-PREC) | **pass: 0** |
| 3. golden test and suite green | pass | **pass: 1277 passed, 6 skipped** |
| 4. 0 invented numbers | pass | **pass: 0 on 19 pages; 0 on 590 K pages** |
| 5. K counts no worse than 214 / 164 / 129 | not run | **pass: 214 / 164 / 129, 0 gained / 0 lost** |

Proxy-ready pairs are built for the 17 base pages. No judge was run.
