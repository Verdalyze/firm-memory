# W-fit-calibration: where our fit model over-reserves, and a calibrated model (wave 4 W)

Registered 23 December 2026 on branch `wave4-w`, before any renderer change. Driver: `scripts/wave4_w_fit.py`.
Outputs: `<workspace>/firm-memory-wave4-w/`. No model call anywhere.

## Question

Wave 4 Q transcribed 20 real bank pages and drew them in the bank's own profile. 11 raised "does not fit" at the
house type; after Q's fixes 5 still raise and 3 never draw. The bank fitted the same content on one page, so our fit
model reserves room the bank does not use. Which budget items, and by how much?

## What had been looked at before this was written (diagnosis only, no fix)

- Q's 20 specs, profiles, renders and sheets, and the 14 real table pages by eye.
- The drawn body type of each page under Q's fixes, read from the renderer (`_USED`): 9 of 20 draw at 95% or more
  of the house body type; 5 raise; 6 draw at 60-86%.
- Advance widths as LibreOffice draws them, regular and bold, for the six faces in `render_pptx._FACES`
  (`wave4_w_fit.py faces`): Arial's bold digits are exactly as wide as its regular digits, and its bold lower case
  is 10% wider; the model charges 8% for any bold text and 5% headroom on everything.
- A first pixel measure of the main table of 9 real pages (`wave4_w_fit.py real`): type size, row pitch and
  column gaps in Arial ems.

No profile field, renderer constant or test existed for the fix when this was written.

## Measures

**Real page (pixels).** Inside a window set by eye round the body rows of the page's main table: row pitch
(autocorrelation of the row ink profile), columns (ink clusters split at gaps of 0.6% of the page width), and,
where the cluster count equals a spec table's column count, the Arial-equivalent em: the size at which the spec's
own widest string of each numeric column is as wide as the page prints it (median over columns). From these: type
size as a share of page height, row pitch in em, the smallest and median gap between neighbouring columns in em,
the label column in em. Pages whose columns do not match are reported as unmeasured, not dropped silently.

**Ours (renderer).** For each page, the largest body size (share of the house size, 0.5 pt steps, floor 40%) at
which the page draws: `s*`. The waterfall switches the calibrated items on one at a time in the fixed order below
and records `s*` after each; each item is also switched on alone against the baseline (Q's fixes). For the widest
table of each page the horizontal budget is also written out in inches at the house type: text as estimated, text
as drawn, cell padding, column allowance, against the panel width; and the vertical budget: title block, panel
titles, spanners, headers, rows x pitch, gaps, notes, against the page height.

Order of items: (1) text widths per face with bold tables, small headroom; (2) cell side padding and the per-column
allowance at the measured gap; (3) minimum label column; (4) vertical allowances (header, panel title, spanner,
gaps between panels) in em of the type, not fixed inches; (5) grid and labelled-panel allowances; (6) notes
block; (7) caps (18 rows, 6 panels); (8) label wrapping.

**Width model check.** Every word of the rendered pages is read back from LibreOffice's PDF (`pdftotext -bbox`)
and compared with the calibrated estimate. The calibrated model must never under-estimate a drawn word by more
than 0.5%.

## Fixes

Each fix is a profile field or flag, off by default. The golden byte-identical test and the full suite stay green.
A fix is kept only for a budget item whose measured over-reserve the waterfall shows. Constants come from the
measures above (per house where a house has a measured page, else the pooled median); they are not tuned on the
primary metric.

## Arms (all on Q's 20 specs, unchanged; the transcriptions are not edited)

- **Q-before:** the page's profile, nothing on. **Q-after:** `house.teardown` as Q ran it. **W:** Q-after plus the
  calibrated fit.

## Pre-registered criteria

1. **Primary.** Number of the 20 pages that draw at 95% or more of the house body type (the profile's body size:
   bundled or auto, exactly as Q used it), at scale 1.0 without raising, and pass all three checks:
   - no overflow: no paragraph of the slide is wider, at LibreOffice's drawn advance widths, than the box or cell
     it sits in, and no row of a table needs more lines than it was given;
   - `collide.collisions` is empty;
   - the tallest empty band of the rendered PNG (`fidelity` gap) is at most `house.MAX_GAP` (0.15).
   A page with no table, grid, bullets or labelled panel (football fields, bar pages) counts as "at house type" when
   it draws at scale 1.0 (its value type is set by the chart code, not the body size).
   **Success: W reaches 14 of 20 or more, and no page that passes under Q-after fails under W.** Q-before and
   Q-after are counted the same way and reported beside it. This is in-sample: the constants are measured on
   these pages.
2. **Type size against the real page.** On pages with a measured real em: ours / real (body size drawn over the
   real Arial-equivalent em). Reported per page for the three arms; success is a median nearer 1 under W than
   under Q-after, and reported is the count within 0.95-1.10.
3. **Layout distance** (`fidelity.layout_distance` to the page's own original; Q's measure). Median and a sign
   test W against Q-after on pages drawn in both. Style % is reported for continuity only and decides nothing
   (Q showed it rewards shrunken pages).
4. **Wave 3 K frames.** The 274 of 478 frames with no strict-valid variant (`sweep4/sweep.jsonl`,
   `new_picks == 0`): `compose.compose(slide, style, size, k=4)` under the strict limits with the profile as K
   ran it (expected 0), with Q-after, and with W. Reported: frames that gain at least one strict-valid variant.
   Frames in the default house (no profile) cannot carry a profile field and are counted as not reached.
   Prediction: W gains more frames than Q-after. No threshold: this is the out-of-sample number.
5. **Generator-free holdout** (as Q's rule 5): the surviving wave 2 G and wave 3 L specs, drawn with Q-after and
   with W against their real targets: pages drawn, body size drawn / house size, density, empty band, layout
   distance. Out of sample for the constants. W must not lose a page Q-after draws.
6. **Wrapped labels.** Table row labels that run to two or more lines, ours (counted in the slide XML) against the
   real page (the transcriber's `wrapped_labels`), three arms.

Negatives are reported. A fix that does not move its item is left off and reported as such. Contact sheets
(real | Q-after | W) are looked at before any visual claim; eye calls are the agent's, not the owner's.
Results go to `docs/research/2026-12-23-wave4-w-fit.md`; this file is not edited after data exists.
