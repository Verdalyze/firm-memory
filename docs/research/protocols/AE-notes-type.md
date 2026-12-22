# AE-notes-type: the notes zone and the type ladder (wave 5 AE)

Registered 23 December 2026 on branch `wave5-ae`, before any renderer change and before any outcome below was
measured. Driver: `scripts/wave5_ae_notes_type.py` (OCR helper `scripts/wave5_ae_ocr.swift`, Apple Vision, compiled
against the MacOSX26 SDK). Outputs: `<workspace>/firm-memory-wave5-ae/`.
No model call. Every render uses `FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf` (as wave 4 W); faces are
checked with `pdffonts`.

## Questions

1. Wave 4 W found our notes and footer zone at 0.21 to 0.23 of the page height on KR-COMPS, MO-PREM and MO-DCF
   against about 0.11 on the real pages. What over-reserves: type size, leading, padding, the gap above the notes,
   the notes' anchor, or the wrapping width? Fix it to the house's measurements.
2. The owner's recurring weak preference is fewer type sizes per page (board 2, H-type 15/20; board 1). Do our
   pages carry more distinct sizes than the real pages? Does a type ladder (every run snapped to at most 4 sizes)
   fix that without breaking fit?

## Seen before registration (diagnosis only)

- W's write-up, driver, sheets for KR-COMPS and MO-DCF, and W's `budget` output (notes share of the page:
  KR-COMPS 0.213, MO-PREM 0.233, MO-DCF 0.212, MS-DCF 0.157, EV-DCF 0.149, CITI-DCF 0.146).
- The profile notes fields of the 20 pages. The auto profiles put the notes bottom at 0.842 (KR), 0.881 (MO-PREM),
  0.906 (MO-DCF); the real pages run their notes to about 0.93 to 0.99. `style_extract.measure_page` misses notes
  that touch a corner shape or run in tight two-column leading (it found a table row as KR-COMPS's notes).
- Run sizes in W's 19 pptx files: 3 to 10 distinct sizes per page (title, subtitle, panel titles, spanners,
  table body, grids, notes, page number, comments and their marks).
- Vision OCR on MO-DCF's real page (line boxes, heights quantised at one pixel).

## Measures (the same code on real pages and on our renders)

**OCR lines.** Vision, accurate, no language correction: text, box, confidence per line.

**Notes block (target pages).** Notes text = the spec's source and footnotes. A line is a notes line if its top is
below 0.55 of the page height, it has at least 2 tokens (alphanumeric runs of 2+ characters, lower-cased) and at
least 60% of its tokens occur in the notes text. Starting from the lowest notes line, lines join the block while
the vertical gap to the block is at most 3 median notes-line heights. Measured: top, bottom, rows (line tops
merged within half a line height), columns (1, or 2 if two lines share a row), type (median line height / page
height), pitch (median distance between successive row tops / median line height), width (block x1 - x0).
**Notes zone = 1 - top.** Gap above = top minus the bottom of the lowest non-notes OCR line above the block.

**House notes (the fix's inputs, never the target page).** The same filing's pages from
`wave2_g_pipeline.references` (second list, up to 16, never the target, never its slide type). No spec there, so:
seed lines below 0.6 of the height that start with a note marker (`source`, `note`, `(1)`, `1.`, a superscript
digit, `*`); the block grows by lines below 0.6 whose height is at most 1.3x the seeds' median and that sit within
1.6 seed heights of the block; lines that are only digits, or contain "confidential", are dropped. House value =
median over pages with a block (bottom, type, pitch, x1, columns as the median_low), only if at least 2 pages have
one; else the profile's own values stay. The OCR box height is turned into profile units (em of page height) by
the ratio box height / drawn size measured on our own W renders' notes (known size), per face, median.

**Distinct type sizes.** OCR lines with at least 3 alphanumeric characters, confidence at least 0.5, and at least
50% of their tokens in the spec's text (so logos, page numbers and the footer firm are out on both sides). Heights
in pixels, sorted, clustered greedily: a new cluster starts when a height exceeds 1.18x the cluster's first
(smallest) height. A cluster counts if it holds at least 2 lines, or is the tallest cluster. Validation on our
renders: the same 1.18 rule applied to the pptx run sizes (same text filter by run name: no page number, footer,
logo, one-glyph marks); reported as exact agreement and mean |difference|. If they differ by more than 1 on over
30% of renders, outcome (b) is reported as unreliable.

## Arms (all on W's 20 transcribed specs, W's `draw`, profile scales and 40% floor)

- **W**: `wave4_w_fit.calibrated(key)`, re-rendered on this branch.
- **AE-notes**: W plus `fit.calib.notes` = the house notes measurement: notes bottom, type, leading (pitch in em),
  right edge x1, columns; the air above the notes in `_styled_notes` scaled like W's other allowances. Opt-in;
  absent = old behaviour.
- **AE** (primary): AE-notes plus `fit.calib.ladder` = 4: after the fit, every run is snapped down to the largest
  rung at or below its size. Rungs: the house title and subtitle sizes, the page's body size (the smallest panel
  body size within 10% of the largest the fit settled on), and the smallest size drawn on the page below that
  (one-glyph marks excluded). Never snapped up, so nothing grows. Panel sizes for W's primary are taken after
  snapping.

## Outcomes

- **(a) primary, notes:** median over pages where both the real page and the arm show a notes block of (arm's
  notes zone / real notes zone). Target AE <= 1.2. W reported beside it.
- **(b) primary, sizes:** pages (drawn, measured on both) where AE's distinct size count <= the real page's.
  Target >= 80%.
- **(c) primary, no loss:** W's registered primary (every panel at >= 95% of house type, clean: scale 1.0, no
  collision, no overflow, gap <= 0.15) on AE: at least W's count on this branch (11 of 20 at registration), and no
  page passing under W fails under AE.
- Secondary: layout distance (`wave4_q_teardown.residuals`) median and wins/losses AE vs W; style %; notes type,
  pitch, rows and width ours/real; pptx distinct sizes; gap above the notes.
- Contact sheets real | W | AE for all 20 pages; looked at before any visual claim.

Results are appended in `docs/research/2026-12-23-wave5-ae-notes-type.md`; this file is not edited after data
exists.
