# MK registration: does erasing native text from mixed transaction pages destroy chart discovery?

Registered 2026-12-23, before any page below was masked, rendered or scored. Only file listings and the EDGAR page-tag
inventory were read. Rules are frozen; later changes go in a dated amendment at the end. Results go in
`docs/research/2026-12-23-masking-replication.md`, negatives included. Independent replication: the author did not
read any other write-up of this masking question. No model calls. Renders and per-page data stay outside the repo in
`<workspace>/firm-memory-mk/`. Code: `scripts/mk_masking.py`.

## Question

To protect disclosure, a pipeline may erase the text of a mixed page (chart + labels + numbers) before a style
learner sees it. Two separate questions:

1. **Geometry:** after masking, does the repo's own chart detection still find the same panels, axes, gridlines and
   bars / lines it found on the original page?
2. **Disclosure:** after masking, can any of the page's words or numbers still be read (text extraction or OCR)?

They are scored separately. A mask that keeps geometry but leaks numbers fails; one that hides numbers but destroys
the chart also fails.

## Data (a deviation from the brief, stated up front)

The brief asks for fairness books in `corpus/edgar`. Those exhibits are **JPEG page images** (plus page JSON with
tags and text); they hold **no native text objects**, so "erase native text and re-render" cannot be run on them.
Therefore two samples:

- **A, native (primary).** Quarterly earnings-deck PDFs, `<checkout>/corpus/research/vintage-panel/raw/*-deck-*.pdf`
  (9 banks, 2023Q1–2026Q3): the only public mixed vector PDFs with native text in the corpus. Candidate pages: ≥20
  text spans and ≥30 vector drawing items (PyMuPDF `get_text("dict")`, `get_drawings()`). Decks are visited in an
  order shuffled with `random.Random(20261223)`; per deck, candidate pages are scored on the original render by the
  pixel chart classifier (G3 below) and the first page flagged Bars or Time series is taken. At most 1 page per deck,
  at most 4 per bank, stop at 30 pages.
- **B, raster (secondary, analogue only).** EDGAR fairness-book pages whose page JSON `chart_types` contains one of:
  bar chart, line chart, stacked bar chart, clustered bar chart, column chart, waterfall chart. Shuffled with the
  same seed, at most 2 pages per exhibit, 30 pages. Text here is pixels, so the conditions are raster analogues.

**Chart panels.** On each original render, the panel boxes of G1 (below) with area ≥3% of the page are drawn on a
contact sheet; I label each box chart / not chart by eye, **on originals only, before any masked page is scored**.
Each sample must hold ≥20 chart panels; if not, the sample is extended in the same shuffled order.

## Conditions

| | A (native PDF, single-page extract) | B (raster JPEG) |
|---|---|---|
| (i) original | `pdftoppm` render, 1000 px wide | the JPEG |
| (ii) text erased | PyMuPDF redaction over the whole page with text removed, images and line art kept (`apply_redactions(images=NONE, graphics=NONE)`), no fill; then `pdftoppm` | Tesseract word boxes on the original (dilated 2 px) filled with the median colour of the box border (local background) |
| (iii) neutral bars | (ii) plus a grey (#BFBFBF) filled rectangle over every original text-span bbox; `pdftoppm` | the same boxes filled #BFBFBF |
| (iv) second rendering | the erased PDF of (ii) rendered by MuPDF (PyMuPDF) instead of Poppler, same width | the image of (ii) re-encoded: 80% downscale, JPEG q 60, upscaled back |

## Detectors (repo code, used as is)

- **G1 panels:** `firm_memory.style_extract.measure_layout` boxes (XY-cut panel bbox and `kind`).
- **G2 axes, gridlines, horizontal bars:** `firm_memory.style_extract._slabs` (kind `rule` = axis / gridline /
  separator; `bar`). Vertical axes and column bars are not measured by G2 (known limit).
- **G3 chart forms:** `scripts/atlas_pixels.features` with the same ExtraTrees recipe (160 trees, seed 42),
  trained on every tagged EDGAR page except those of sample B's issuers; flags Time series ≥0.50 (combined model) and
  Bars ≥0.70 (shape-only model), as in `atlas_pixels.run`.
- **G0 non-text ink kept:** share of original ink pixels lying outside the original text boxes that are still ink.

## Scores (each condition vs the original)

Geometry, per sample:
- **panel recall:** share of labelled chart panels with a G1 box of IoU ≥0.5 in the condition; plus median best IoU.
- **rule / bar recall:** share of original G2 rules (and bars) with a same-kind slab within 0.5% of page height and
  ≥50% horizontal overlap.
- **form agreement:** share of pages whose G3 flags (series, bars) equal the original's; recall of original positive
  flags.
- **G0** median.

Disclosure, per sample:
- **A only:** `pdftotext` on the masked single-page PDF: pages with any text; tokens left.
- **OCR:** Tesseract and macOS Vision (`scripts/atlas_ocr.swift`, accurate) on each render. A token = a run of ≥2
  alphanumerics; numeric = contains a digit. Recovered = condition tokens that also occur in the original's OCR token
  multiset (either OCR engine), so hallucinated tokens do not count. Report the share of original tokens recovered and
  the share of pages with ≥1 recovered numeric token. In B the erase boxes come from Tesseract, so the Vision count is
  the independent one.

## Pre-set bars

- Geometry **kept** if panel recall ≥0.80, rule recall ≥0.80 and form agreement ≥0.80; **destroyed** if panel recall
  or form agreement <0.50.
- Disclosure **safe** only if ≥95% of pages have no recovered numeric token and pdftotext (A) returns nothing.

## Expectations (written before running)

(ii) keeps axes, gridlines and bars, and panels shrink a little where labels bounded them; G3 may drop some flags
because labels are part of its pixel features. (iii) adds bar-like blocks, so G2 bars and G3 flags change more than
(ii). (iv) ≈ (ii). Disclosure leaks where text is not a text object: outlined glyphs, text inside images, Type 3 fonts.

## Amendments (23 December 2026, during the run)

1. **G3 training split.** The first selection pass held every sample-B issuer out of one shared model. That left
   only 403 of 2,308 tagged pages for training. Changed **before any page was masked**: A (bank decks) uses the
   model trained on all 2,308 tagged EDGAR pages. Each B page is scored by one of 5 issuer folds that never saw its
   issuer.
2. **Sample A is 20 pages, not 30.** The registered rule (1 page per deck, at most 4 per bank, first G3-flagged
   candidate) ran out of decks. G3 flagged no candidate page in any GS, JPM or UBS deck. The 20 pages hold 33
   labelled chart panels, above the bar of 20, so no further extension was needed.
3. **Vision OCR build.** The local Swift compiler did not match the default SDK. `scripts/atlas_ocr.swift` was
   compiled unchanged against the macOS 26 SDK.
4. **Exploratory, added after the registered scores were seen:**
   - split-tolerant panel coverage;
   - a renderer-only baseline for A: the original page rendered by MuPDF;
   - total ink kept;
   - a list of the residual tokens.
   These are labelled as exploratory in the report.
