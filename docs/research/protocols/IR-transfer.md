# IR registration: which style fields carry over from a bank's earnings deck to its board / fairness books?

Registered 2026-12-23, before any field below was measured on any page. Only file listings, page counts per adviser,
image sizes and the run time of the extractors on one page were looked at. Rules are frozen; later changes go in a
dated amendment at the end. Results go in `docs/research/2026-12-23-ir-transfer.md`, negatives included. No model
calls. Per-page data stays outside the repo in `<workspace>/firm-memory-tc/ir/`. Code: `scripts/ir_transfer.py`.

## Claim under test

The template-change challenge (TC, §6) found that only palette, head/foot rules and margins transfer from a bank's
earnings deck to its fairness books, on the swarm E layout yardstick. That yardstick does not see typeface, tables,
charts, notes or furniture. This arm tests those fields directly. The question is practical: if all we have of a bank
is its investor-relations material, which fields of its adviser book style can we take from it?

## Data

**Earnings (E).** `corpus/research/vintage-panel/raw/{bank}-deck-{yyyy}q{n}.pdf` for the five banks that also have
fairness pages: bac, bar, citi, gs, jpm. Decks 2025Q1–2026Q3 (7 per bank, contemporaneous with the 2025–26 books).
Pages: the existing 1000 px renders (`pdftoppm`, which applies `/Rotate`), page 3 onwards, every second page
(3, 5, 7, ...). Page 1 (cover) is skipped.

**Fairness (F).** `corpus/edgar/*/*/*.jpg` with the page JSON. Adviser = `norm_bank(bank)`, single advisers only (names
with `;`, `&`, `/`, `,` or ` and ` dropped). Pages whose `slide_type` matches `SKIP_TYPES` (cover, disclaimer, divider,
contents, ...) are dropped for every field except furniture. Advisers kept: ≥10 content pages. At most 60 pages per
adviser, evenly spaced over its sorted page list. D3 banks (both roles): Goldman Sachs, Citi, Bank of America,
J.P. Morgan, Barclays. All other kept advisers form the reference pool for the cross-adviser spread.

**Same pipeline for both roles.** Every page is resampled to 1000 px wide BMP (`sips`) and measured from pixels only.
OCR: `tesseract` (TSV word boxes) on the page upsampled to 2000 px. Native PDF fonts are used only to label the
earnings titles for the typeface classifier (below), never as a field value.

## Fields and measures

Per page, then per (bank, role): the median (continuous) or the mode (categorical) over pages where the field exists.
A (bank, role) cell needs ≥5 pages with the field, else it is missing.

**T. Title typography** (`style_extract.measure_page` title line)
- T1 family class, serif vs sans. Pixel feature on the first title line (cap band, title x to 95% of width): *foot
  ratio* = median over stems (horizontal runs in the middle 40–60% of the cap band) of the length of the run in the
  bottom row of the cap band that contains the stem centre, divided by the stem width (serif feet widen the stem
  foot). Calibration on E only: earnings title spans are labelled serif/sans from the native font of the largest span
  in the top 30% of the page (PyMuPDF; name contains serif-not-sans, Times, Tiempos, Georgia, Garamond, Minion,
  Caslon, Baskerville, Palatino, Cambria, Century, Bodoni, Didot, Charter, Sabon, Mercury, Publico). The threshold
  maximises Youden's J on the E pages of all nine banks (every second page, 2023–26). **Gate:** if the AUC of the foot
  ratio on those labels is below 0.75, T1 is reported as *untestable from pixels* and not scored. The secondary
  feature *stroke contrast* (stem width / median short vertical run) is reported but not used for the verdict.
- T2 size ratio = title cap height / body cap height (continuous).
- T3 title weight = `title.stroke` (stroke width / cap height; continuous).

**B. Table styling** (`style_extract.measure_table`, pages with ≥1 table box)
- B1 header fill: none / light / dark (categorical).
- B2 header rule: none / thin / thick (categorical).
- B3 body rows: none / rules / banded (categorical).
- B4 header rule weight: `header_rule_eff` (continuous; pages with a header rule).
- B5 number alignment: OCR numeric words inside the main table box, grouped into columns by x overlap; per column of ≥3
  numbers the spread (SD) of right edges, centres and left edges; the column is right / centre / left by the smallest
  SD if it is under 0.7× the next; page = majority over its columns (categorical).

**C. Chart styling** (chart page = `measure_layout` has a `figure` box of ≥10% of the page area holding ≥3 OCR numeric
words; measured inside those boxes)
- C1 series colours: the two most frequent colours (RGB quantised to 8 levels per channel) among pixels that are not
  near-white (L > 225), not near-black (L < 50) and not grey (max−min < 25); field distance = mean RGB distance (/441.7)
  between the first and between the second colours of the two (bank, role) modes (continuous).
- C2 gridlines: share of chart boxes with ≥3 light (L ≥ 150) horizontal rules spanning ≥50% of the box width
  (`_slabs` rules) (continuous share).
- C3 label placement: share of numeric OCR words in chart boxes whose surrounding box (word box grown by 2 px, minus
  ink) has a median luminance < 200 or saturation > 60, i.e. the label sits on a fill (inside bar) (continuous).

**N. Footnote and source conventions** (OCR text of content pages)
- N1 source line: share of pages with a line starting `Source:` / `Sources:` (continuous share).
- N2 note label: mode of `Note:` / `Notes:` / none (first match per page; categorical).
- N3 footnote marker style: lines in the bottom 25% that start with `(1)`-style parenthesised digits vs bare `1` / `1.`
  digits vs none (categorical).

**P. Page furniture** (OCR, all pages, covers included)
- P1 page number present: a token of 1–3 digits alone in the bottom 8% or top 6% of the page within 15% of a side
  or centred (continuous share).
- P2 page number position: bottom-right / bottom-centre / bottom-left / top-right / none (categorical mode).
- P3 confidentiality marker: share of pages whose OCR text matches `confidential|for discussion|draft|preliminary|
  privileged|not for distribution` (continuous share).

## Transfer criterion (per bank, per field)

- **Continuous:** the bank passes if |E − F| for that bank is below the **cross-adviser fairness spread**, the median
  |F_x − F_y| over all pairs of kept advisers (D3 and reference pool).
- **Categorical:** the bank passes if the E mode equals the F mode. **Informativeness:** if ≥60% of adviser pairs in F
  share the same mode, the field cannot tell advisers apart and is reported as *uninformative* (a match proves nothing).
- **Lift (secondary):** the same test with each bank's E against the other four banks' F (20 pairs). A field transfers
  only if the same-bank pass rate exceeds this cross-bank rate.

## Verdicts

Over the D3 banks with both cells present: **transfers** if ≥4 of 5 pass (or all available, with ≥4 available) and
lift > 0; **partial** at 3/5; **does not transfer** at ≤2/5; **untestable** if fewer than 3 banks have both cells.
Verdicts are reported per field and per group (T, B, C, N, P; a group transfers if most of its scored fields do).

## Known limits, stated in advance

- F is thin for BofA (~25 pages) and J.P. Morgan (~17 pages), and Goldman's books span three deal templates.
- Fairness pages are rasters of uneven quality (700–4000 px); resampling to 1000 px equalises scale, not sharpness.
- Pixel and OCR measures are noisier than native ones; the earnings side is cleaner, which biases towards *no match*.
- Earnings decks contain no confidentiality markers by design; P3 tests the purpose difference, not the template.

## Amendment (23 December 2026, after measurement)

Deviations are listed in full in the write-up (§ Deviations):
- chart pages found by a pixel bar detector, because `measure_layout` labels chart panels as text;
- OCR in two tesseract modes, with a pixel fallback for page numbers;
- share fields aggregated as means, as defined above;
- post hoc, a second page-number reader (P1b/P2b), reported beside the registered one.
