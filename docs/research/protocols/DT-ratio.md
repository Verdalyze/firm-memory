# DT-ratio registration: why do two studies disagree on the bank title-to-body type ratio?

Registered 2026-12-22, before any page below was measured for this question. Rules are frozen; later changes go in a
dated amendment at the end. Results go in `docs/research/2026-12-23-dt-ratio.md`, negatives included.

## Hypothesis

Two studies report different title:body ratios for bank slides:

- `docs/research/visual-depth-and-type.md` (native study): **2.24**, median per page of heading em / body em, where body
  is the span-length-weighted modal em size of all text spans between 22% and 89% of page height (prose, labels and
  table cells pooled). 190 native pages from 10 public 2026 presentations and reports.
- `docs/research/2026-12-23-dt-type.md` (DT-B): **2.6**, median per page of title cap-height px / table-body
  cap-or-digit px at 1600 px wide. 45 raster pages from 8 SEC fairness books.

H1: the gap is definitional. "Body" in the native study is dominated by running prose (larger than table cells);
"body" in DT-B is the table cell. Splitting body into prose and table cells on the same pages should put the prose
ratio near 2.24 and the table ratio near 2.6 in both populations.

H0 (books): the populations differ (investor presentations vs fairness books), so the native pages give about 2.24
and the raster pages about 2.6 whichever body definition is used.

A third, smaller effect is measurement: em size vs ink cap height. Native pages let us compute both and calibrate.

## Pages

1. **Raster A, 20 pages.** The 20 SEC images in `docs/research/head-replication.md` (KBW/Bowhead, PWP/Baldwin,
   PJT/Clearwater, BofA/Mister Car Wash, Citi/Utz; image numbers for summary / peers / transactions / WACC as listed
   there, filing image order including covers). Fetched from the linked EDGAR exhibits (User-Agent
   `firm-memory-research admin@example.com`, at most 5 requests per second).
2. **Raster B, 16 pages.** The DT reviewer subsample (`reviewer_subsample` in `firm-memory-dt/sample.json`), images from
   `firm-memory-dt/pages/`.
3. **Native, 20 pages.** `random.Random(20261223).sample` of 20 rows from the 190 retained native pages in the native
   study's `clean.json` (the same PDFs, same page numbers). If a sampled page fails a measure it is reported as missing,
   not replaced.

Images and per-page data stay outside the repo in `firm-memory-dt/ratio/`.

## Measures (every page, at 1600 px wide)

Raster images are resampled to 1600 px wide (Lanczos). Native pages are rendered at 1600 px wide with PyMuPDF.
Tesseract (3x upscale) supplies word, line and character boxes; heights are the ink extent of the connected components
inside a character box at grey 128, with the Otsu threshold of the line as fallback when the extent disagrees with the
OCR box by more than 30% (the DT reviewer `measure.py` rule, reused unchanged).

- **Title cap px**: median ink height of up to 5 flat-topped capitals (H E T I L F) in the title line. Title line =
  the OCR line in the top 22% of the page with the tallest median word height, having at least 5 letters. If no flat
  capital is found, lining digits (not 4 or 7) stand in; flagged.
- **Prose line**: an OCR line between 22% and 89% of page height with at least 4 words, at least 20 characters, at
  least 70% letters among non-space characters and digits at most 15%. **Prose cap px** = median flat-capital height
  over prose lines; **prose x px** = median height of x z u v w n m r in prose lines.
- **Table cell**: an OCR word in the same band, not in a prose line, with at least 2 digits and at most 3 letters.
  **Table digit px** = median ink height of digits other than 4 and 7 in table cells (lining digits = cap height).
- Ratios per page: **title/prose** = title cap / prose cap; **title/table** = title cap / table digit.
  Also reported: title cap / prose x.

Native pages, additionally, from the text layer (PyMuPDF spans, Codex rules where they exist):

- **Title em** = size of the largest span in the top 22% with at least 5 characters (native-study rule).
- **Body mode em** = span-length-weighted modal size in the 22-89% band (native-study rule; reproduces 2.24 if our
  sample matches).
- **Prose mode em** = same mode over spans with at least 20 characters, at least 70% letters, digits at most 15%.
- **Numeric mode em** = same mode over spans with at least 2 digits and at most 3 letters (native-study rule).
- Em ratios: title/body-mode, title/prose-mode, title/numeric-mode. Ink ratios from the raster pipeline on the
  rendered page. Calibration: per page, ink ratio / em ratio for prose and for table.

Statistic: median of per-page ratios over pages where both terms exist. Secondary: the same on pages that have both
prose and table cells (paired).

## Decision rule

Let P_r and T_r be the median title/prose and title/table ink ratios on the 36 raster pages, and P_n and T_n the
median title/prose-mode and title/numeric-mode em ratios on the 20 native pages.

- **Definitional (H1 supported)** if |P_r - 2.24| <= 0.15 and |T_n - 2.6| <= 0.15: swapping the body definition
  moves each study onto the other's number.
- **Books (H0)** if neither holds and |T_r - P_r| < 0.15 and |T_n - P_n| < 0.15 (the definition does not move
  the ratio).
- **Mixed** otherwise; the report says which half moved and by how much.

Sanity checks reported but not part of the rule: T_r within 0.15 of 2.6 (our method reproduces DT-B on new pages);
native title/body-mode within 0.15 of 2.24 (our sample reproduces the native study).

## Output

`docs/research/2026-12-23-dt-ratio.md`: aggregates only, verdict per the rule, a concrete recommendation for
`src/firm_memory/render_pptx.py` `TITLE_PT, TITLE_FLOOR` (line 67) and the `fit()` title shrink (line 378). No code
change in this study.

## Amendment 1 (2026-12-23, after the first measuring pass, before any aggregate was computed)

The registered title rule failed on 16 of 36 raster pages: titles with no flat capital and no digit (e.g. "Selected
Companies Analysis") gave no value, and the tallest-line rule picked a logo, a numbered pill or a reversed band on 5.

- **A1.** Title line = the candidate line (top 22%, at least 5 letters) with the tallest measured capitals; flat caps
  where the line has any, otherwise any capital except J and Q (round and pointed capitals overshoot by a few percent;
  flagged `anycap`).
- **A2.** On the 16 reviewer pages the title is taken inside the reviewer-coded title region (`type-review-codes.json`,
  `region_1600`), inverted where the reviewer marked it reversed (Lincoln). On two PJT pages, whose titles sit in a
  left column below the 22% line, the region was drawn by hand.

Prose and table measures are unchanged. Both the registered and the amended title figures are reported.
