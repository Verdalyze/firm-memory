# MK: does erasing native text from mixed pages destroy chart discovery?

23 December 2026. Protocol: [protocols/MK-masking.md](protocols/MK-masking.md), committed before any page was masked. Its
dated amendments are at the end of the protocol. Code: `scripts/mk_masking.py`. Renders, labels and scores are in
`<workspace>/firm-memory-mk/` (`sample.json`, `labels.json`, `results.json`, `explore.json`, contact sheets). This is an
independent replication: I read no other write-up of the question. No model calls.

```
P="env -u VIRTUAL_ENV PYTHONPATH=src uv run --no-project --python 3.12 --with pymupdf --with opencv-python-headless --with scikit-learn --with numpy python scripts/mk_masking.py"
$P select --corpus <checkout>/corpus; $P mask --corpus <checkout>/corpus; $P sheets
# label chart panels on the original contact sheets -> labels.json
$P score --corpus <checkout>/corpus; $P explore --corpus <checkout>/corpus
```

## Answer

**On native PDFs, erasing the text objects hides the numbers and keeps the chart marks. It breaks the repo's panel
boxes, though, and it costs most time-series detections.**

- **Disclosure: safe.**
  - `pdftotext` finds nothing on any of the 20 erased pages.
  - OCR reads back no number from the original page, in any condition.
  - What survives is logos ("citi", "wells fargo") and one sentence of a footnote that was pasted into the PDF as an image.
- **Chart marks: kept.** 95% of the horizontal rules (axes, gridlines) are found again, and 15 of 15 bar-chart
  detections survive.
- **Chart discovery: broken by the registered bar.**
  - Panel recall at IoU 0.5 falls to **0.39**, below the "destroyed" cut of 0.50.
  - 3 of the 5 time-series flags are lost.
  - The panel detector draws its box around the ink, and axis labels, values and legends make up most of a chart
    panel's extent. Once they go, the box shrinks to the plot area: the median panel keeps 44% of its area.
- **Neutral bars (iii) are worse than plain erasure.** They disclose no more, but form agreement falls to 0.50 and
  only 7 of 15 bar charts are still detected: the grey blocks read as bars.
- **A second rendering (iv) is about the same as (ii).** The drop in rule recall (0.95 to 0.70) comes mostly from
  the renderer. The *unmasked* page rendered by MuPDF recovers only 0.81 of the Poppler rules.

**On raster fairness books, masking by OCR boxes fails on both counts.** Tesseract's sparse-text boxes also cover
bars, so painting them out removes about half of the page's ink. Even so, numbers remain readable on 18 of 30 pages.

## Samples

| | A: native PDFs | B: EDGAR fairness books (raster) |
|---|---|---|
| source | earnings decks from `corpus/research/vintage-panel/raw`: BofA 4, Barclays 4, RBC 4, Citi 3, DB 3, Wells 2 | pages tagged bar, line, stacked, clustered, column or waterfall chart |
| pages | 20 (1 per deck; G3 flagged no GS, JPM or UBS page) | 30 pages from 12 filings, 16 issuers in the reserve list |
| labelled chart panels | 33 | 38 |
| OCR tokens on the originals | 4,161 (1,679 numeric) | 6,287 (2,202 numeric) |
| original pages with a G3 chart flag | 20 (series 5, bars 15) | 7 (series 4, bars 3; issuer-held-out folds) |

The corpus has no native-text fairness books: `corpus/edgar` holds JPEG pages only. So B can test only raster
analogues of the conditions: erase or grey out OCR word boxes, then re-encode.

## Results (registered scores, each condition vs the original)

Geometry:

| sample, condition | panel recall IoU≥.5 | median IoU | rule recall | horizontal bar recall | G3 form agreement | series kept | bars kept | non-text ink kept |
|---|---|---|---|---|---|---|---|---|
| A (ii) erased | **0.39** | 0.29 | **0.95** (98) | 0.75 (16) | 0.85 | 2/5 | **15/15** | 1.00 |
| A (iii) grey bars | 0.39 | 0.29 | 0.87 | 0.69 | **0.50** | 3/5 | 7/15 | 1.00 |
| A (iv) MuPDF render | 0.36 | 0.29 | 0.70 | 0.69 | 0.80 | 2/5 | 14/15 | 0.98 |
| B (ii) OCR boxes to background | 0.53 | 0.54 | 0.85 (382) | 0.81 (91) | 0.80 | 2/4 | 0/3 | 1.00* |
| B (iii) OCR boxes to grey | 0.50 | 0.52 | 0.83 | 0.76 | 0.80 | 2/4 | 0/3 | 1.00* |
| B (iv) re-encoded (ii) | 0.50 | 0.51 | 0.73 | 0.51 | 0.80 | 1/4 | 0/3 | 0.98* |

\* In B the OCR boxes include bars, so "outside the text boxes" excludes the bars. This measure says nothing for B;
see the total ink kept below.

Disclosure:

| sample, condition | pdftotext pages with text | original tokens recovered by OCR | numeric tokens recovered | pages with a recovered number (either OCR / Vision only) |
|---|---|---|---|---|
| A (ii) | 0/20 | 0.7% (28) | **0** | **0/20** / 0/20 |
| A (iii) | 0/20 | 0.7% | 0 | 0/20 / 0/20 |
| A (iv) | (same PDF as ii) | 0.7% | 0 | 0/20 / 0/20 |
| B (ii) | n/a | 7.9% | 10.3% (226) | **18/30** / 18/30 |
| B (iii) | n/a | 8.2% | 10.0% (220) | 18/30 / 18/30 |
| B (iv) | n/a | 4.5% | 5.5% (122) | 18/30 / 17/30 |

Registered verdicts:

| | geometry | disclosure |
|---|---|---|
| A (ii) | **destroyed by the panel criterion** (0.39 < 0.50); rules and form agreement are above their 0.80 bars | **safe** (20/20 pages clean, pdftotext empty) |
| A (iii) | **destroyed** (panels 0.39, form agreement 0.50) | safe |
| A (iv) | **destroyed** (panels 0.36); rules 0.70 | safe |
| B (ii)–(iv) | neither kept nor destroyed (panels 0.50–0.53, rules 0.73–0.85, form agreement 0.80) | **not safe** (60% of pages leak numbers) |

## What explains it (exploratory)

**Panel boxes shrink; they do not vanish.** The registered IoU criterion punishes boxes that shrink to the plot
area. A softer measure, the share of a labelled panel covered by condition boxes lying ≥80% inside it, gives:

| | A (ii) | A (iii) | A (iv) | A: original rendered by MuPDF | B (ii) | B (iii) | B (iv) |
|---|---|---|---|---|---|---|---|
| panel coverage, median | 0.44 | 0.44 | 0.42 | **1.00** | 0.66 | 0.64 | 0.58 |
| panels ≥80% covered | 21% | 18% | 21% | 94% | 29% | 29% | 21% |
| rule recall | 0.95 | 0.87 | 0.70 | **0.81** | 0.85 | 0.83 | 0.73 |
| all ink kept, median | 0.81 | 0.75 | 0.80 | 0.95 | **0.51** | 0.47 | 0.49 |

- **Panels.** The renderer alone keeps panels intact (coverage 1.00), so erasure is what shrinks them. A panel
  detector that is meant to survive masking must take its extent from the marks (axes, bars, gridlines), not from
  the bounding box of all ink.
- **Rules.** About 0.19 of the (iv) rule loss is the renderer, seen on the unmasked page. Calibrate the rule
  detector per renderer before comparing masked and unmasked pages.
- **Series flags.** The time-series flags (G3, pixel ExtraTrees) depend on label ink. All three lost flags are RBC's
  FX-rate line pages. The two Barclays VaR pages keep theirs. The bar flags do not depend on label ink (15/15).
- **Raster masking.** In B, masking by Tesseract's sparse-text boxes (`--psm 11`) erases about half of all ink,
  bars included (see the b01 render: most bars are gone). The numbers it misses are white-on-dark headers and
  small labels.

**What leaks in A.** Residual OCR tokens after erasure: logos ("citi" 3, "wells fargo" 2) and OCR noise. On one Citi
page (2024Q2, p. 24) one line of a footnote remains: "related to its Russian subsidiary, which is only recognizable in
Citi's". It sits in an embedded image (`Im1`), not in a text object, so text redaction cannot reach it and
`pdftotext` misses it. On this sample no number leaked. In general, though, text in images, outlined glyphs and
pictures of charts all survive text-object erasure. A disclosure gate needs OCR of the render, not only a
text-extraction check.

## Implications

1. **For native PDFs, erase text objects. Do not paint neutral bars.** The bars add no protection here: (ii) and
   (iii) leak the same 0.7% of tokens and no numbers. They make chart-form detection worse (agreement 0.85 → 0.50)
   because the grey blocks look like bars.
2. **Do not reuse panel boxes from a masked page as panel geometry.** Detect panels on marks, or keep the panel bbox
   from a private pass on the original.
3. **Do not count on time-series discovery from erased pages** (2 of 5 kept). Bar discovery holds.
4. **Gate disclosure with OCR on the render.** `pdftotext` returned nothing on every page that still showed a
   readable sentence or logo.
5. **Raster books need a different mask.** OCR word boxes are not text-only on chart pages. Painting them out
   destroys the bars and still leaks 10% of the numbers.

## Limits

- **A is selection-biased toward pages the pixel classifier already flags.** Selection used G3 on the originals, so
  form agreement is measured on positives only. No GS, JPM or UBS page qualified. 20 pages, 33 panels.
- **The panel labels are mine.** One reader, unblinded to the source, labelled them on the originals before any
  masked page was scored. Large boxes often hold 2–4 charts; each box counts once.
- **G2 measures horizontal rules and bars only.** Vertical axes and column bars are seen only through G3 and the
  ink measures.
- **The OCR token rule is runs of ≥2 alphanumerics.** Single digits and one-letter labels are not counted, and
  "recovered" requires a match to the original's OCR, so the leak counts are lower bounds.
- **B is an analogue, not the experiment asked for:** there are no native-text fairness books in the corpus. Its
  G3 flags rest on 7 positive pages.
- **Exploratory measures were added after the registered scores were seen** (protocol amendment 4).
