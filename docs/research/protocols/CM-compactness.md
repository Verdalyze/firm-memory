# CM-compactness: how compact bank pages are, how compact ours are, and which checks can run at export

Registered 23 Dec 2026, before any study page is measured. The code (`src/firm_memory/compactness.py`,
`scripts/cm_compactness.py`) may be written and unit-tested on synthetic images before this file is committed.
Neither may be run on a study page before then. Outputs go to `<workspace>/firm-memory-cmp/`, outside the repo.

## Builds on (not repeated)
- AUTO-bench (`auto-synthesis` branch): fill, cover, largest band and mid gaps in a fixed 15–90 % band, and
  numbers per page from model transcriptions. Those measures are recomputed here for continuity, and two
  limits are fixed: the band is replaced by a detected content frame, and numbers are counted by one OCR
  pipeline on both sides instead of transcriptions on one side and drawn text on the other.
- space-probe / paired-space: empty-window share. Reused as the "inside" measure, on the ink mask.
- DT-depth: 64 hand-coded bank pages with content boxes and exhibit boxes. Used here only as the calibration
  set (C), never as study data. Its per-exhibit series and comparison counts are the bank reference for
  "minimum data per chart".
- body-scale-probe / table-width-probe: visible word height as a share of page height. Reused as type scale.

## Samples
- **B (bank):** every page in `corpus/edgar` that has a model annotation with a `slide_type` and is not
  furniture under `wave4_r.form_of` (cover, divider, disclaimer, agenda and the like). Expected about 1,673
  pages, all filed 5 Jun 2025 to 14 Dec 2026. Each record keeps the filing date (manifest `date`) and the
  market-data "as of" date (the first `as of <date>` in the annotation text, else in the OCR text, else
  "not stated").
- **Exclusions:** documents listed in `corpus/research/voice-01/design.md` and
  `corpus/research/voice-01/issuer/design.md` (GS, William Blair, Houlihan Lokey, Jefferies, Lincoln, Stifel;
  Nexans, Stealth, Expro, Kobe). None is an EDGAR filing; any page whose issuer matches is dropped and counted.
  Pages that fail to load or OCR are dropped and counted.
- **O (ours):** every rendered page in `<workspace>/firm-memory-auto/bench/best/decks/` (AUTO-bench config
  "best", 48 decks, dev and held-out), with its PNG and spec JSON. Fallback pages are included and flagged.
- **No new EDGAR fetch** unless B has fewer than 300 pages after exclusions.
- **Sensitivity:** B without the three issuers whose content O redraws (Bumble, Surgery Partners, Soho House).

## Strata (controls)
- **Role:** the AUTO-bench `data_shape(title, text)` rule, copied verbatim and applied the same way to both
  sides (bank: annotation title and text; ours: spec title and all spec strings). Roles: range, peer,
  time series, composition, bridge, single kpi, text, other.
- **Canvas:** aspect after rotation. Portrait images get Tesseract OSD (`--psm 0`); a 90/270 rotation with
  confidence ≥ 2 is applied before every measure. Classes: wide (≥ 1.6), standard (1.2–1.6), portrait (< 1.2).
- **Layout:** panel count from the XY-cut below, binned 1 / 2 / 3+, and the first cut's direction
  (single, side by side, stacked).

## Measures (per page, on the ink mask at 400 px width; ink = min channel < 215 or chroma > 60)
1. **Outer margin:** 1 − area of the page ink box / page area.
2. **Title zone and footer zone:** the title zone ends at the first row gap ≥ 1 % of page height that starts
   above 22 % of height; the footer zone starts at the last row gap ≥ 1 % that ends below 85 %.
   **Content frame F** = ink box minus both zones. Fallback when a zone is not found: 15 % / 90 %.
3. **Panels:** recursive XY-cut of F on blank gaps ≥ g (share of page width for vertical cuts, of height for
   horizontal), depth ≤ 3, leaves with ink. g is chosen on C only (below).
4. **Between-panel share:** share of F not inside any panel box.
5. **Inside-panel empty share:** share of 4 % × 3 % windows (stride 1 %) inside panel boxes with no ink.
6. **Frame empty share (internal whitespace, headline):** the same windows over all of F.
7. **Frame ink cover:** share of 1 % × 1 % cells of F with ink.
8. **AUTO-bench continuity:** fill, cover, largest band, mid gaps (code copied from `auto_bench.space`).
9. **Detail (OCR):** Tesseract 5, grayscale, resized to 1440 px high, `--psm 11`, words with confidence ≥ 65.
   Inside F: words, numeric tokens (`\d+(?:[.,]\d+)*`, thousands separators kept in one token), distinct
   numeric tokens, text lines (Tesseract block/par/line ids). Per-area forms divide by F's share of the page
   (numbers per 10 % of page area).
10. **Type scale S:** median height of OCR word boxes in F as a share of page height.
11. **Type-to-room ratio T:** S / sqrt(F share / words in F). Above 1 means words are large for the room
    each has. Fill from enlargement raises S and T at a fixed word count. Fill from detail raises words
    per area at a fixed S.
12. **Ours only, exact:** numbers drawn (spec strings), chart series and points per chart panel. Compared with
    DT per-exhibit series and comparisons for graphs.

## Calibration (C, 64 DT pages, before B and O)
- Frame: median absolute error of each F edge against `content_bbox_pct`. Accept if ≤ 5 points (the coder's
  grid) on all four edges. Otherwise F is the fixed 15–90 % band and the frame measures are reported as
  band measures.
- Panel gap g ∈ {1.5, 2.5, 3.5, 5} %: pick the one with the highest exact agreement of panel count with
  `n_exhibits`; ties go to the larger g. Report agreement and Spearman ρ. If ρ < 0.4, layout control uses
  role and canvas only, and the panel count is reported as a descriptive measure.
- OCR check on O: on 20 random O pages (seed 0), recall of spec numeric tokens by OCR. Below 0.8, per-area
  counts on both sides are reported as OCR counts, and exact spec counts for O are shown beside them.

## Comparison
- Per role: medians and IQR for B and O.
- **Adjusted gap:** over strata s = (role, canvas, panel bin) with ≥ 5 pages on each side, the O-page-weighted
  mean of median_O(s) − median_B(s). 95 % CI from 2,000 cluster bootstrap draws (filings in B, decks in O,
  seed 0).
- **Material gap:** CI excludes 0 and |gap| ≥ 5 points for share measures, or ≥ 15 % of the bank median for
  counts, sizes and T.
- **Detail versus enlargement, per O page against its stratum in B:**
  - *enlarged*: S > bank p75 and numbers per area < bank median;
  - *sparse*: frame empty share > bank p75;
  - *detailed*: numbers per area ≥ bank median and S ≤ bank p75.
  - Within B, Spearman of frame ink cover with words per area and with S.

## Predictions (directional, reported, not bars)
- P1: O's frame empty share is above B's (adjusted gap > +5 pp).
- P2: O's S is above B's by ≥ 15 % on table-heavy roles (peer, time series).
- P3: O's numbers per area are at or below B's on range and time series, although numbers per page are
  higher (AUTO-bench: 97 against 73).
- P4: O's between-panel share is above B's.
- P5: no material gap in outer margin.

## Rules proposed (arm C output)
Each rule must state a target that can be tested: an internal fill target per role (bank median frame empty
share and its IQR); when to add a second panel instead of enlarging (from the B relation between panel count,
S and empty share); a minimum data per chart (DT per-exhibit series and comparisons, and B numbers per panel).

## Arm D: export checks
- List every compactness, annotation and evidence check; classify it as automatic at export or as needing
  judgement.
- **Automatic** needs: deterministic; a threshold set on the B "fit" half (AUTO-bench `half()` filing split),
  per role, at p90 for "too empty" and p10 for "too little data"; a false-flag rate on the B "check" half
  ≤ 15 %; and, for frame-based checks, calibration accepted.
- Automatic checks are prototyped test-first in `src/firm_memory/compactness.py` with tests in
  `tests/test_compactness.py`. They are opt-in and wired into no default path. The golden renderer test and the
  full suite must pass. `deck`, `cli`, `preflight`, `render_check` and `chart_integrity` are not touched.

## Limits known in advance
- The ink mask counts a sparse table and light fills as ink, so cover overstates use. The empty-window
  share is the guard against this.
- OCR misses chart-embedded numbers in low-contrast fills on both sides alike. Bank JPEG compression and our
  anti-aliased PNGs differ.
- Role labels come from a keyword rule, not human coding.

## Amendment 1 (after calibration on C, before any B or O page is measured)
Calibration on the 64 DT pages (`calibrate`, plus a check of the frame-based measures against the coded boxes):
- **Frame accepted.** Median absolute edge error: left 0.5, top 2.7, right 0.5, bottom 2.0 points (p75 top 6.7,
  bottom 5.0). Title zone found on 57 of 64 pages, footer zone on 48.
- **Panel count fails.** Exact agreement with `n_exhibits` is 0.25 / 0.31 / 0.375 / 0.375 for g = 1.5 / 2.5 /
  3.5 / 5 %, and Spearman ρ is between −0.19 and 0.06. By the tie rule g = 5 %. As registered, the layout control
  is role and canvas only, and the XY-cut count is reported as "blocks", descriptive only.
- **Frame-based whitespace measures track the coded boxes.** Frame empty share on the detected frame against the
  same windows on the coded content box: ρ = 0.89 (medians 0.33 and 0.32). Empty share inside XY-cut blocks
  against inside the coded exhibit boxes: ρ = 0.93 (0.29 and 0.28). Between-block share against between-exhibit
  share: ρ = 0.47 (0.02 and 0.035), so "between panels" is reported with that caveat.
