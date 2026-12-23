# IR: what carries over from a bank's earnings deck to its fairness books?

23 December 2026. Protocol: [protocols/IR-transfer.md](protocols/IR-transfer.md), committed before any field was
measured. Code: `scripts/ir_transfer.py` (`measure`, `furniture`, `analyse`). Per-page data: `<workspace>/firm-memory-tc/ir/`
(`pages.json`, `results.json`). Pixels and OCR only, one pipeline for both roles. No model calls.

```
env -u VIRTUAL_ENV PYTHONPATH=src uv run --with pymupdf python scripts/ir_transfer.py measure --corpus <checkout>/corpus
env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/ir_transfer.py furniture
env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/ir_transfer.py analyse
```

## Summary

The template-change challenge found that only palette, head/foot rules and margins carry over from earnings material to
fairness books. This arm tested the fields that yardstick cannot see. **Of 17 fields, one transfers: title stroke
weight (4/4 banks).** Nothing else in typography, tables, charts, notes or page furniture does, or it cannot be told
apart from what every adviser does.

| field | verdict | same bank passes | other-bank rate | note |
|---|---|---|---|---|
| T1 title family (serif / sans) | **untestable from pixels** | – | – | gate failed: AUC 0.04 on 1,944 labelled earnings titles, only 6 serif |
| T2 title / body size ratio | does not transfer | 1/4 | 0.25 | books set titles larger against body: 2.5–3.6× vs 2.0–2.3× |
| T3 title weight (stroke / cap) | **transfers** | **4/4** | 0.42 | the only new field that carries over |
| B1 table header fill | does not transfer | 2/4 | 0.67 | |
| B2 table header rule | uninformative | 4/4 | 1.00 | 61% of adviser pairs agree ("none") |
| B3 table body rows | uninformative | 3/4 | 0.75 | 71% agree ("none") |
| B4 header rule weight | untestable | 0 | – | <5 fairness pages with a header rule except GS |
| B5 number alignment | untestable | 1/2 | 0.50 | too few fairness tables read |
| C1 chart series colours | does not transfer | 2/3 | 0.83 | passes, but other banks' decks pass more often (navy everywhere) |
| C2 chart gridlines | does not transfer | 0/3 | 0.33 | decks 0–6% of charts, books 14–50% |
| C3 chart labels on the fill | does not transfer | 0/3 | 0.00 | decks 6–34% of labels inside bars, books 1–4% |
| N1 source line | does not transfer | 1/4 | 0.25 | decks ≈0%; books 50–91% (Citi 0% both) |
| N2 note label | uninformative | 2/4 | 0.67 | 79% of adviser pairs agree |
| N3 footnote marker style | uninformative | 3/4 | 0.75 | 69% agree |
| P1 page number present | does not transfer | 0/4 | 0.58 | post-hoc reader: 0/4 |
| P2 page number position | does not transfer | 0/4 | 0.25 | post-hoc reader: 1/4 (GS) |
| P3 confidentiality marker | does not transfer | 1/4 | 0.25 | decks' hits are false positives (below) |

By group: **typography partial** (weight yes, size ratio no, family untestable); **tables no evidence** (one field
fails, two cannot separate advisers, two unread); **charts no**; **notes and sources no**; **furniture no**.

## Data

| role | material | pages |
|---|---|---|
| E | earnings decks 2025Q1–2026Q3 of GS, Citi, BofA, JPM, Barclays, every second page from page 3 | 544 (GS 53, Citi 126, BofA 110, JPM 46, Barclays 209) |
| E (calibration) | the same sampling over all nine banks, 2023–26, titles only | 1,944 labelled titles |
| F | fairness / board books, single advisers with ≥10 content pages, ≤60 pages each | 893 over 18 advisers |
| F, D3 banks | GS 60, Barclays 58, Citi 35, BofA 25, **J.P. Morgan 0** | |

**J.P. Morgan has no fairness cell.** Its single-adviser books hold fewer than 10 content pages, so every field is
scored on at most four banks. Under the registered rule, "transfers" then needs 4 of 4.

Fairness cells are thin for some fields: BofA has 5 table pages and 2 chart pages, Citi 11 and 13. C1–C3 are scored on
GS, Citi and Barclays only.

## Results by field

Values are the bank's median (continuous), share (shares) or mode (categorical); spread = median |F_x − F_y| over all pairs of
advisers with a cell (up to 153 pairs of 18 advisers).

**Typography**

| | GS | Citi | BofA | Barclays | spread |
|---|---|---|---|---|---|
| T2 title/body cap, E | 2.00 | 2.22 | 2.00 | 2.13 | |
| T2 title/body cap, F | 3.24 | 2.46 | 3.50 | 3.57 | 0.64 |
| T3 title stroke, E | 0.214 | 0.158 | 0.136 | 0.176 | |
| T3 title stroke, F | 0.208 | 0.118 | 0.118 | 0.160 | 0.050 |

- **T1, family.** The serif test failed its gate. The earnings titles are almost all sans. Of 1,944 labelled earnings
  titles, 6 are serif, all JPM 4Q24 (JPMC Tiempos). The foot-ratio score ranks them *below* the sans titles (AUC 0.04; stroke contrast 0.26). At 1000 px a
  title cap is 15–25 px high, too coarse for foot serifs. Native title faces in the 2025–26 decks are
  all sans: BofA Connections, Barclays Effra, Citi Sans Display, JPM Arial, and GS Arial Bold (41 of 53 sampled
  pages) with GS Sans Condensed (6). So the earnings side would predict "sans" for every bank. Whether the books agree
  cannot be read from these rasters.
- **T2, size ratio.** The books' titles are larger relative to their body text than the decks' (2.5–3.6× vs 2.0–2.3×).
  Only Citi falls within the spread. This agrees with TC's finding that title-to-line-height differs by role at GS and Barclays.
- **T3, weight.** All four banks are within the spread, against 42% for other banks' decks. GS is heavy in both
  roles (0.21), and BofA and Citi are light in both (0.12–0.16).

**Tables.** Modes, E / F: header fill GS none/none, Citi dark/none, BofA none/dark, Barclays none/none. Header rule
"none" nearly everywhere. Body rows "none" except BofA books (rules). Number alignment: right/right at Citi, centre/right at
Barclays. The pixel table reader often misses tables in both roles: on GS's 1Q26 deck it reads the banded table
of page 5 as one text box. Most cells are therefore "none" by default, and B2/B3 are uninformative for that reason
as much as by design.

**Charts.**
- Series colours: E and F are close at GS and Barclays, but every bank's charts are navy and blue, so another bank's deck matches as often (0.83).
- Gridlines: decks almost never draw them (0–6% of chart pages); books often do (GS 14%, Citi 46%, Barclays 50%).
- Data labels sit on the bars in the decks (GS 22%, Barclays 34%) and outside them in the books (1–4%).

**Notes and sources.**
- A `Source:` line is a book convention: GS 74%, Barclays 91%, BofA 50% of pages, against 0–2% in the decks. Citi has none in either role.
- `Note:` labels and `(1)` markers are rare in both roles and alike across advisers.

**Furniture.**
- **Page numbers:** the decks number almost every page bottom-right (GS 96%, Citi 95–97%, BofA 76–93%, JPM 100%). The books' numbering differs by bank: Barclays 97%, bottom-left; GS 33% (registered reader) to 70% (post-hoc reader); Citi 9–26%; BofA 4–40%.
- **Confidentiality markers** ("draft", "for discussion", "confidential") are on 36–73% of book pages. The decks' 0–24% hits are false positives of the registered pattern: "preliminary" in BofA's capital-ratio notes and "draft" inside "overdrafts". With word boundaries the decks would be near 0, and BofA's one pass would fail.

## Deviations from the registration (all before the verdict table was read, except where noted)

1. **Chart detection.** A smoke test on three earnings pages, before the full run, showed that `measure_layout` labels chart panels as `text`. The registered "figure box" test would therefore find almost no charts. It was replaced by a pixel bar detector (`chart_bars`):
   - solid single-colour column bars of 0.8–15% of the width and ≥5% of the height, with bridges over labels printed on the bar;
   - row bars of 0.8–5% of the height;
   - excluded: pale tints, band slices, gradients and repeated table-row fills.

   The chart box is the bars' bounding box plus 5%. C1 uses the bars' colours by area, and C3 counts a label as "on the fill" if its centre lies inside a bar. Line charts are not detected.
2. **OCR** runs in two tesseract modes: layout (`--psm 3`) for lines, notes and sources, and sparse (`--psm 11`) for isolated labels and page numbers. Page numbers also fall back to a pixel rule: a small isolated blob at a page edge, because small digits at 1000 px are often misread.
3. **Shares** (C2, C3, N1, P1, P3) were first aggregated as medians of 0/1 values, a coding error that made the spread 0 or 1. They are aggregated as means, as the protocol defines them. Verdicts were read after this fix only.
4. **Post hoc (after reading results):**
   - **P1b/P2b** add a page-number reader for "Investment Banking | 6" style footers (a number ending an OCR line at a page edge), seen on an audited GS page. Both verdicts are unchanged.
   - **The P3 false positives** were found by reading the matched deck text.

## Caveats

- **One reader built the measures and inspected a handful of pages; there is no human label set.** The table and chart readers miss items on both sides. Misses push cells to "none" and towards agreement, so B2, B3, N2 and N3 "uninformative" partly reflect reader limits.
- **Fairness rasters are uneven (700–4000 px)**, resampled to 1000 px. The decks are cleaner renders, which biases towards *no match* on fine fields: rule weight, label position.
- **Thin cells:**
  - JPM has no fairness cell.
  - BofA has 5 table pages and 2 chart pages, so it is missing for C1–C3.
  - GS's books span three deal templates (TC §4). Its sampled deck titles are Arial Bold on 41 pages and GS Sans Condensed on 6.
- **The lift condition decides C1:** 2 of 3 banks pass, but other banks' decks pass more often.
- **Purpose differences are part of the answer, not noise.** Earnings decks carry no "draft / for discussion" stamps, rarely cite sources and seldom grid their charts. A deal book does all three.

## What this means for building a house style from IR material

Take only palette, rules, margins (TC) and title weight from a bank's investor deck. Do not take:
- title size relative to body;
- table header treatment;
- chart gridlines or label placement;
- source-line habit;
- page-number placement;
- confidentiality furniture.

Those must come from the adviser's own books. For typeface, the decks say "sans" for every bank. Confirming it on books needs native-text book PDFs or higher-resolution scans, not these rasters.
