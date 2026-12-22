# Wave 5 AE: the notes zone and the type ladder

Protocol: `docs/research/protocols/AE-notes-type.md`, plus the addendum `AE-notes-type-addendum.md` (an anchor-only
arm, registered after the first three arms were scored and before it ran). Driver: `scripts/wave5_ae_notes_type.py`.
OCR helper: `scripts/wave5_ae_ocr.swift` (Apple Vision; compiled against the MacOSX26 SDK, because the default SDK is
newer than this swiftc). Outputs, contact sheets (real | W | AE: `sheet-KEY.png`; real | W | AE-anchor:
`sheet-anchor-KEY.png`), `measure.json`, `score.json`, `house_notes.json`:
`<workspace>/firm-memory-wave5-ae/`. No model call.
Every render used `FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf` (W's setting). `pdffonts` on the AE PDFs shows
the intended faces: ArialMT, WorkSansRoman, Cabin, NunitoSans, each with its bold. JPM-FF, JPM-COMPS and MO-DCF also
show HiraMaruPro-W4, and MO-DCF LinuxLibertineGI, for the superscript digits ⁴ ⁵ ⁶, which Arial lacks. W's renders
of the same pages show the same faces, so this predates AE.

## Result in one paragraph

**The notes zone was not over-reserved by type, leading, padding or wrapping width. It was the anchor.**
- On W's renders the notes block matches the real page in type, rows, leading and width (median ours/real 1.04,
  1.00, 1.00, 1.00), and the gap above it is smaller than the real page's.
- On the four pages where the zone runs long (KR-COMPS, MO-PREM, MO-DCF, EV-DCF), the block is as tall as the real
  page's but ends 0.06 to 0.10 of the page height higher. The cause is the auto profile's `notes.bottom` (0.842,
  0.881, 0.906, 0.892 against the real 0.941, 0.985, 0.995, 0.974). `style_extract` misses notes that touch a
  corner shape or run in tight leading, and takes a table row for them.
- Moving the notes to the house's measured bottom fixes KR-COMPS, MO-PREM and MO-DCF:
  - notes zone over real: 1.55, 2.03, 1.80 to 1.10, 1.13, 1.15;
  - layout distance: 0.52, 0.43, 0.42 to 0.35, 0.35, 0.36.
- It does not fix EV-DCF (2.74 to 2.34). On the hand-made JP Morgan profiles it moves the notes up and costs JPM-DCF
  its primary pass. JP Morgan fixes the top of its notes, not the bottom (below).
- The registered outcomes:
  - (a) is met by every arm, W included, so it did not discriminate;
  - (b) failed its own validity gate;
  - (c) failed for every AE arm.
- **The type ladder is a negative result.** Our pptx pages already show a median of 3 perceptibly distinct sizes.
  Snapping to 4 rungs pulls sensitivity grids, memo tables and chart labels down to notes size (MO-DCF, MO-PREM,
  MS-FF: visibly worse).

## 1. Measures

- **OCR.** Vision line boxes on every image after upscaling to 2400 px on the long side. At the pages' own 600 to
  1,700 px, 5-px notes read as garbage: on MO-PREM no notes line matched its transcription.
- **Real notes blocks.** Found by matching the spec's source and footnotes. On 5 of 20 pages the matched block was
  wrong (the MS notes are about 5 px high; on CITI-DCF a body label matched). Those 5 tops were read off the OCR text
  of the first notes line ("Source: ...") and are fixed in `REAL_TOP`: MS-FF, MS-DCF, MS-PREC, CITI-DCF, JPM-FF.
  The other 14 were checked the same way and are right. EV-DCF's real notes were found only after upscaling.
- **Our notes blocks.** Measured by the same OCR and, as a check, by the drawn `Notes` shape in the pptx.
  - They agree within 0.005 on 49 of 57 drawn W/AE-notes/AE renders, and are 0.022 apart on CITI-PREM (2 renders).
  - Where they disagree further, the OCR is wrong:
    - MS-FF (W, AE-notes, AE-anchor) and MO-PREM (AE-notes, AE-anchor) match body text that shares words with the
      notes.
    - The AE-notes and AE notes on EV-DCF, and the AE notes on MO-PREM, are too small to OCR.
  - Below, "zone" is the drawn (pptx) value; the registered OCR value is given beside it.

## 2. Where the zone goes (W's renders against the real pages)

| page | real notes top to bottom | W notes top to bottom | rows real / W | zone W / real |
|---|---|---|---|---|
| KR-COMPS | 0.870 to 0.941 | 0.798 to 0.845 | 3 / 3 | 1.55 |
| MO-PREM | 0.890 to 0.985 | 0.776 to 0.881 | 7 / 7 | 2.03 |
| MO-DCF | 0.887 to 0.995 | 0.797 to 0.906 | 9 / 9 | 1.80 |
| EV-DCF | 0.949 to 0.974 | 0.863 to 0.889 | 2 / 2 | 2.74 |

Over the 19 drawn pages, W against real (medians):
- notes type 1.04, rows 1.00, leading 1.00, block width 1.00;
- gap above the notes 0.015 against 0.027;
- zone 1.04, with 12 of 19 pages at or under 1.2.

The registered (a) target was median ≤ 1.2. W already meets it, so the defect sits on these 4 pages, not across the
set.

**House notes edges.** The reference pages of each filing, by OCR, show which edge of the notes block a house keeps
fixed:
- Moelis and Citi fix the bottom: Moelis bottoms 0.97 to 0.99, Citi all 0.998.
- J.P. Morgan fixes the top: tops 0.941 to 0.946, bottoms 0.938 to 0.998.
- Goldman mostly fixes the top: tops 0.934 to 0.940 on 10 of 15 pages.

Our renderer only knows bottom-aligned notes, so a median house bottom places a top-anchored house's notes too high.
This is why the JP Morgan pages got worse.

## 3. Arms and the registered outcomes

- AE-notes: house notes bottom, type, leading, right edge and columns, from OCR of the filing's other pages.
- AE: AE-notes plus the 4-rung ladder.
- AE-anchor: the house bottom only (addendum).

| | W | AE-notes | AE | AE-anchor |
|---|---|---|---|---|
| pages drawn | 19 | 19 | 19 | 19 |
| **(a)** notes zone ours/real, median (drawn) | 1.04 | 1.00 | 1.00 | 1.04 |
| (a) registered OCR value: n, median | 19, 1.13 | 18, 0.97 | 17, 0.95 | 19, 1.10 |
| pages over 1.5 (drawn) | EV-DCF, KR, MO-PREM, MO-DCF | GS-DCF, JPM-FF, JPM-DCF, EV-DCF | same as AE-notes | same as AE-notes |
| **(b)** OCR sizes ≤ real (unreliable, see below) | 15/19 | 12/19 | 13/19 | 12/19 |
| pptx sizes: clustered at 1.18x, median; raw distinct median (max) | 3; 5 (7) | 3; 5 (8) | 3; **3 (4)** | 3; 5 (7) |
| **(c)** W's primary (all panels ≥ 95% of house type, clean) | **11/20** | 9/20 | 9/20 | 10/20 |
| primary lost against W | | MS-PREC (1 collision), JPM-DCF (0.93) | same | JPM-DCF (0.93) |
| layout distance median (better / worse against W) | 0.217 | 0.216 (11 / 8) | 0.217 (8 / 11) | 0.212 (10 / 8) |
| style %, median | 85.9 | 81.8 | 77.7 | 82.2 |

1. **(a) met, and so is the baseline.** The target was median ≤ 1.2. Every arm meets it, so it does not separate
   them. The registered OCR median moves from 1.13 (W) to 0.95 (AE).
2. **(b) unreliable by its own gate.** On our renders the OCR count exceeds the exact pptx count by more than 1
   size on 79% of renders (gate: 30%; mean +2.5). OCR box heights split one point size into several clusters (digits
   against descenders), so an OCR count of the real pages cannot be trusted either.
   - Two looser variants tried afterwards (1.3x tolerance, letters only) still miss by more than 1 on 26 to 37%.
   - As registered, W is at or under the real count on 15/19 pages and AE on 13/19, both below the 80% target.
3. **(c) fails for every AE arm.**
   - JPM-DCF: the house bottom raises its notes, and the table drops to 0.93 of house type.
   - MS-PREC (AE-notes and AE): the OCR-measured 2-column notes collide once.
   - The ladder costs no primary pass beyond those, but it lowers the least panel type on MS-DCF, MO-PREM and MO-DCF
     (0.74, 0.82, 0.73 to 0.68, 0.59, 0.55).

**Exploratory, not registered: anchor on auto profiles only.** This composite takes AE-anchor on the 8 pages with an
auto profile (CV, EV, KR, MO), where `notes.bottom` comes from `style_extract`, and W on the 12 pages with a hand
profile. It is computed from the renders above, not run as an arm:
- primary 11/20, none lost;
- notes zone median 1.03, with only EV-DCF over 1.5;
- layout distance on KR-COMPS, MO-PREM, MO-DCF: 0.52, 0.43, 0.42 to 0.35, 0.35, 0.36.

## 4. Looking at the sheets

- **MO-DCF and MO-PREM, anchor:** the notes now sit at the page foot as on the real page, and the table and grids
  use the freed height. They are clearly closer to the real page.
- **KR-COMPS:** the notes move down from 0.80 to about 0.85. The real page's notes sit lower still, at 0.87 to 0.94:
  the Kroll references' bottoms spread from 0.85 to 0.98.
- **JPM-DCF:** the notes rise slightly, and the change is barely visible.
- **AE with the ladder:**
  - On MO-DCF the three sensitivity grids and their titles drop to notes size and are hard to read.
  - On MO-PREM the memo tables do the same.
  - On MS-FF the chart's method labels, values and the strip below shrink to the smallest size on the page.

  The page has fewer sizes and reads worse. A 4-rung ladder (title, subtitle, body, small) cannot hold a page whose
  real version itself shows a table size, a grid size about 0.7 of it, and a notes size. MO-DCF's real page does.

## 5. Code (all opt-in; the golden byte-identical test stays green)

- `render_pptx.py`:
  - `fit.calib.notes` (dict) overrides the profile's notes fields for the page: `bottom`, `size`, `x1`, `columns`,
    and the new `pitch` (the notes leading, in em). A calibrated notes block that would cover the page number wraps
    short of it instead of raising.
  - `fit.calib.ladder` (N) snaps every run down to at most N rungs after the fit, and maps `_USED` the same way.
- `tests/test_house.py`: three tests: notes anchor, leading and columns; the ladder never grows a run and leaves at
  most 4 sizes; the short wrap.
- Full suite after merging `research/benchmark-validity`: 1195 passed, 6 skipped. The merge touched no renderer,
  house or W/Q driver file, so the renders were not redone.

## 6. Deviations from the protocol

All four were made before any AE outcome was measured.
- OCR on images upscaled to 2400 px.
- The house notes detector was rebuilt. The registered seed-and-grow rule grew into tables; the replacement takes the
  lowest chain of marker lines and everything below them. It agrees with the spec-matched detector within 0.02 on 76
  of 84 images.
- The OCR-box-to-em factor is pooled over faces (1.297), not taken per face. The per-face factors rested on 1 to 4
  renders of 6-px notes (Work Sans 0.86 to 0.97).
- The house right edge is the widest block, not the median.

After the scoring:
- 5 real-page notes tops were corrected by reading the OCR text.
- The anchor arm was registered as an addendum.
- The auto-only composite is exploratory.

## 7. Not checked

- PowerPoint rendering (LibreOffice only).
- The wave 4 W holdout and wave 3 K frames under AE-anchor.
- A top-anchored notes option, which J.P. Morgan and Goldman would need; it is not built.
- Why EV-DCF still runs long: its references' notes bottoms spread from 0.91 to 0.98.
- A size-count method that can be trusted on the real pages.
- Any human judgement beyond the author's reading of the KR-COMPS, MO-DCF, MO-PREM, JPM-DCF and MS-FF sheets.
