# CM-compactness: where our autonomous pages are less compact than bank pages, and which checks can run at export

- **Protocol:** [protocols/CM-compactness.md](protocols/CM-compactness.md). It was committed (bbc7847) before any
  page was measured. Amendment 1 records the calibration and was committed before any bank or generated page was
  measured.
- **Code:**
  - `src/firm_memory/compactness.py` holds the measures and checks. It is opt-in: nothing in the default path
    calls it.
  - `tests/test_compactness.py` has 11 tests, written before the code.
  - `scripts/cm_compactness.py` is the study driver (`calibrate`, `measure`, `analyse`).
- **Outputs:** `<workspace>/firm-memory-cmp/`:
  - `pages.jsonl`: one record per page, with filing date, "as of" date, role, canvas and every measure;
  - `results.json` and `calibration.json`.
- No model calls ($0). No new EDGAR fetch: the corpus had enough pages, against the protocol's floor of 300.

## Short version

**Our pages are not short of data, and their type is not too large. The empty space sits inside the exhibits.**

- **Detail:** our pages carry *more* numbers per area than bank pages, +3.7 per 10 % of page (CI 1.6 to 5.6).
  They also carry more words per area, +12 (CI 8 to 17).
- **Type:** our type is smaller. OCR word height is −0.0033 of page height (CI −0.0043 to −0.0018), about
  −26 % of the bank median of 0.0125.
- **Where the space goes:**
  - Whitespace inside blocks is higher: +5.1 pp (CI 1.9 to 9.5). This just meets the registered "material"
    bar.
  - Whitespace across the whole content frame differs little: +2.7 pp (CI −2.3 to 6.0). Bank pages use
    whitespace corridors between stacked exhibits, which ours lack: −5.1 pp between blocks (CI −11.5 to −1.4).
- **The owner's "weak compactness" is a layout effect, not a content shortage.** It comes from:
  - over-padded table rows;
  - cards that hold one value each;
  - football-field bars stretched across the full width with nothing beside them.
- **Range pages (valuation summaries) are the worst:**
  - the frame is 47.6 % empty on ours against 38.3 % on bank pages (raw medians);
  - the adjusted gap is +6.7 pp, but the CI (−5.5 to 13.9) is wide because there are only 35 bank range pages.
- **Our outer margins are larger,** +7.5 pp (CI 4.8 to 12.1). Most of it is above the title: the top margin is
  7.4 % on ours against 2.3 % on bank pages. The content frame starts at the same height on both (12.9 % and
  12.3 %), so this costs little content room.
- **Arm D:**
  - Two compactness checks pass the registered false-flag bar and are prototyped: "too little data" (9.2 % on
    the bank check half) and "enlarged type" (13.7 %).
  - "Too empty" fails the bar (21.9 %) and needs judgement.
  - The automatic checks flag almost none of our pages: 3.5 % "too little data" and 0.4 % "enlarged type". So
    the defect the owner sees is **not caught by any check that holds up on bank pages**. It needs a generator
    rule (below), not an export gate.

## Data

| | Bank (B) | Ours (O) |
|---|---|---|
| Pages | 1,673 analysis pages (furniture left out) | 378 pages, AUTO-bench "best", 47 decks with pages |
| Clusters | 28 filings | 47 decks (dev and held-out) |
| Filed | 22 Sep 2025 – 14 Dec 2026 (manifest date) | – |
| Market-data "as of" stated on the page | 754 of 1,673 (45 %) | 332 of 378 (88 %) |
| Canvas | standard 1,367, wide 305, portrait 1 (0 rotated) | standard 170, wide 208 |
| Roles (`data_shape`) | time series 685, other 600, peer 182, text 69, single KPI 62, range 35, composition 30, bridge 10 | time series 141, range 119, peer 104, other 14 |

- **Recorded on every page:** the filing date and the market-data "as of" date in `pages.jsonl`. Both are
  recorded because a book filed in December 2026 can carry market data from months earlier.
- **Exclusions:** no document from the voice-01 or issuer title lists is an EDGAR filing, so 0 pages were
  dropped. Pages that failed: 0.
- **Ours, valid and fallback:** 236 valid generated pages and 142 fallback pages. Both are kept.
- **Sensitivity checks:** the same gaps hold
  - without the three issuers our decks redraw (Bumble, Surgery Partners, Soho House);
  - on our valid pages only.
  Both are in the table below.

## Calibration (Amendment 1, on the 64 hand-coded DT pages, not study data)

- **Content frame (page ink box minus the title and footer zones): accepted.**
  - Median edge error against the coded content box, in points: 0.5 left, 2.7 top, 0.5 right, 2.0 bottom.
- **Panel count by XY-cut: failed.**
  - Spearman ρ with the coded exhibit count was −0.19 to 0.06 at every gap tried.
  - As registered, layout control is **role × canvas** only. The XY-cut leaves are reported as "blocks".
- **Whitespace measures track the coded boxes:**

| Measure | ρ with the coded measure |
|---|---|
| Frame empty share | 0.89 |
| Inside-block empty share against inside coded exhibits | 0.93 |
| Between-block share against between coded exhibits | 0.47 (weak) |

- **OCR number recall on 20 of our pages** (against the spec): median 0.81, mean 0.76. This just passes the 0.8
  rule.
  - OCR undercounts our numbers. Our spec holds a median of 102 numbers per page; OCR finds 84 on time-series
    pages.
  - The "ours has more numbers" result is therefore conservative.

## Arm C: bank against ours

**Medians by role, raw.**
- Frame empty is the share of 4 % × 3 % windows of the content frame that contain no ink.
- Type scale is the median OCR word height as a share of page height.
- Numbers are counted per 10 % of page area inside the frame.

| Role | n B / O | Frame empty B / O | Inside blocks B / O | Numbers per 10 % B / O | Words per 10 % B / O | Type scale B / O | Outer margin B / O |
|---|---|---|---|---|---|---|---|
| range | 35 / 119 | 0.383 / **0.476** | 0.358 / 0.455 | 7.3 / 10.1 | 21 / 27 | 0.0125 / 0.0097 | 0.137 / 0.166 |
| peer | 182 / 104 | 0.355 / 0.385 | 0.296 / 0.352 | 6.2 / 10.9 | 20 / 36 | 0.0118 / 0.0104 | 0.114 / 0.160 |
| time series | 685 / 141 | 0.287 / 0.330 | 0.252 / 0.322 | 8.7 / 12.8 | 27 / 40 | 0.0125 / 0.0104 | 0.100 / 0.161 |
| other | 600 / 14 | 0.306 / 0.489 | 0.278 / 0.366 | 5.9 / 6.9 | 23 / 40 | 0.0125 / 0.0104 | 0.105 / 0.162 |

**Adjusted gaps (O − B), weighted over role × canvas strata, with 95 % cluster-bootstrap CIs.** Material means
the CI excludes 0 and the gap is at least 5 pp, or at least 15 % of the bank median.

| Measure | Gap | 95 % CI | Material | Without redrawn issuers | Our valid pages only |
|---|---|---|---|---|---|
| Frame empty share | +0.027 | −0.023 to 0.060 | no | +0.009 | +0.008 |
| Empty inside blocks | **+0.051** | 0.019 to 0.095 | yes (just) | +0.049 | +0.028 (CI −0.008 to 0.076) |
| Between blocks | −0.051 | −0.115 to −0.014 | yes (ours has less) | −0.057 | −0.049 |
| Frame ink cover | −0.016 | −0.046 to 0.019 | no | | |
| Outer margin | **+0.075** | 0.048 to 0.121 | yes | +0.060 | |
| Numbers per 10 % | **+3.7** | 1.6 to 5.6 | yes (ours more) | +3.8 | +4.1 |
| Words per 10 % | +12.0 | 8.0 to 16.8 | yes (ours more) | | |
| Type scale | **−0.0033** | −0.0043 to −0.0018 | yes (ours smaller) | −0.0025 | −0.0031 |
| Type to room | −0.006 | −0.020 to 0.019 | no | +0.001 | −0.011 |
| AUTO-bench fill (15–90 % band) | −0.144 | −0.195 to −0.051 | yes | | |

**By role (adjusted, 1,000 draws):**

| Role | Frame empty | Inside blocks | Outer margin | Numbers per 10 % | Type scale |
|---|---|---|---|---|---|
| range | +0.067 (−0.055 to 0.139) | +0.045 (−0.053 to 0.132) | +0.087 (0.000 to 0.152) | +1.7 (0.4 to 5.6) | −0.0043 (−0.0057 to −0.0014) |
| peer | −0.016 (−0.091 to 0.056) | **+0.062 (0.022 to 0.130)** | +0.064 (0.040 to 0.118) | +5.9 (3.4 to 8.4) | −0.0027 |
| time series | +0.016 (−0.034 to 0.058) | +0.048 (−0.007 to 0.094) | +0.074 (0.047 to 0.131) | +3.9 (−0.3 to 6.6) | −0.0029 |

**Detail against enlargement.** Each of our pages was set against its own bank stratum:

| Class | Pages | Share |
|---|---|---|
| "detailed" (numbers per area ≥ bank median, type ≤ bank p75) | 243 | 64 % |
| "detailed" but "sparse" (frame empty > bank p75) | 49 | 13 % |
| "sparse" only | 50 | 13 % |
| "enlarged" (type > p75, numbers < median) | 2 | 0.5 % |
| other | 34 | 9 % |

- Sparse pages concentrate in range (36 of 119) and time series (40 of 141).
- On bank pages, frame ink cover follows words per area (ρ 0.30), not type scale (ρ 0.07). Ours behaves the
  same way (0.54 and 0.10).
- **The idea that "we fill by scaling type up" is wrong for this generator.** We fill by spacing.

**Panels against type (bank, XY-cut blocks):**

| Blocks | Pages | Type scale | Frame empty | Numbers per block |
|---|---|---|---|---|
| 1 | 1,247 | 0.0125 | 0.28 | 49 |
| 2 | 272 | 0.0118 | 0.38 | 27.5 |
| 3+ | 154 | 0.0132 | 0.47 | 9 |

- Bank type does not change with the number of blocks.
- Banks do not enlarge type when a page has fewer exhibits; the empty space is carried by gutters instead.
- Blocks are not exhibits (ρ fails), so read this as layout, not exhibit count.

**Charts.** Ours, from the spec:
- series per chart: median 1 (p10 1);
- points per chart: median 11 (p10 6).

Bank references:
- DT-depth graph exhibits average 2.8 series and 2.15 comparisons;
- bank chart and mixed pages hold a median of 38 OCR numbers per block (p10 11).

Our charts are single-series where bank charts compare.

**What the sheets show.** I looked at a 75th-percentile valid range page and a DCF page, and at a median bank
range page:
- Our football field spreads the bars over the full width, with a 600 px empty field between the labels and the
  bars. The Barclays page puts a notes column in that width.
- Our DCF has table rows on a pitch of about 3.2 % of page height. This matches table-width-probe: 6.3 % on our
  pages against 3.2 % on bank pages.
- It also has six assumption cards, each holding one value in a box about 9 % tall, and an implied-value table
  that runs the full width with three short values.

### Predictions

| Prediction | Result |
|---|---|
| P1: frame empty above bank by > 5 pp | **Wrong overall** (+2.7, ns). Right in direction on range (+6.7, ns). |
| P2: our type 15 % larger | **Wrong in direction:** ours is about 26 % smaller. |
| P3: our numbers per area ≤ bank on range and time series | **Wrong:** ours is higher on both. |
| P4: between-panel share higher on ours | **Wrong:** lower. Ours has no corridors; the whitespace is inside blocks. |
| P5: no outer-margin gap | **Wrong:** +7.5 pp, mostly above the title. |

## Proposed generator rules (testable; all are targets on the same measures)

1. **Internal fill target per role.** After layout, the frame empty share should be at or below the bank role
   median:
   - range 0.38, peer 0.35, time series 0.29, other 0.31;
   - review above the bank p75: range 0.53, peer 0.44, time series 0.38.
   - Test: the share of our pages above p75 falls from 26 % (sparse plus sparse-and-detailed) to 25 % or less,
     with numbers per area not lower.
2. **Fill with a companion exhibit, never with type or padding.** Bank type scale is flat across block counts.
   When a single-exhibit page is above its role median empty share:
   - add a second panel that answers a neighbouring question: a notes or methodology column beside a football
     field, or a sensitivity grid or implied-value strip under a DCF;
   - do not raise row pitch or type.
   - Test: row pitch at or below 1.2 × the type line height (table-width-probe: bank 3.2 %); type scale at or
     below house size.
3. **Cap stretch.** A table or bar field should not span more than 1.10 × its natural width (packing-probe W).
   The width freed goes to the companion panel in rule 2. A range page with more than 30 % of its width between
   the labels and the bar minimum is a violation.
4. **No one-value cards.** Two or more cards with a single short value each become one labelled two-column
   strip. Test: the number of cards with ink cover below 0.2 is 0.
5. **Minimum data per chart.** Each chart needs at least 2 series, or 1 series plus a labelled benchmark line
   (median, offer or unaffected), and at least 10 labelled values (the bank chart-page p10 is 11 per block).
   Test: the share of our charts that are single-series with no benchmark falls from most to 0.
6. **Top margin.** Start the title within 3 % of the top edge on house templates that allow it (bank median top
   margin 2.3 %, ours 7.4 %). This is a template choice, so it ranks below rules 1–5.

## Arm D: checks at export

| Check | Kind | Automatic at export? | Threshold and evidence |
|---|---|---|---|
| Too little data (numbers per 10 % below role p10) | compactness | **yes**, prototyped | peer 1.94, time series 3.56, composition 2.55, other 1.53. Bank check-half false flags 9.2 % (45/488). Ours 3.5 % (9/259). |
| Enlarged type (OCR word height above role p90) | compactness | **yes**, prototyped | peer 0.0167, time series 0.0156, composition 0.0174, other 0.0163, single KPI 0.0236. Bank check half 13.7 % (67/488). Ours 0.4 %. |
| Too empty (frame empty above role p90) | compactness | **no: judgement** | Bank check half 21.9 % (107/488), above the 15 % bar. Exploratory p95: 12.1 % bank and 9.7 % ours, not registered. |
| Range pages, any threshold | compactness | **no** | Only 35 bank range pages, so no role threshold could be set. Range is our weakest role. |
| Largest band > 0.15, mid gaps (AUTO-bench) | compactness | descriptive only | Band > 0.15: bank 10.8 %, ours 12.2 %. Mid gap: bank 20.7 %, ours 18.3 %. These do not separate the two sides. |
| Between-panel share, panel count | compactness | **no** | Fails calibration: ρ 0.47 for between-panel share; panel count does not track exhibits. |
| Companion panel answers the right question | compactness | **no: judgement** | Content choice. |
| Footnote marker in body with no note | annotation | **yes**, prototyped | Threshold 0. Only single-digit markers right after a word count, so negative cells "(6)" and deal counts "(16)" do not. Ours 0/378 after that rule. Bank false-flag rate cannot be measured, because annotations do not separate body from notes. |
| Market data with no "as of" on the page | annotation | **page level: judgement**; deck or section level could be automatic (not built) | 25.5 % of bank pages with market terms state no "as of" date on the page. Ours 30/364. |
| Callout or label correctness, highlight choice | annotation | judgement | Covered by the annotation arm. |
| Every number traceable to the source (invented = 0) | evidence | **yes** (already in AUTO-bench and `compact.kept`) | 0 invented on all arms so far. |
| Derived values recomputable (premium, implied value) | evidence | automatic where the formula is known; otherwise judgement | Covered by the evidence-chain arm. Not built here. |
| Overflow and collision | export | **yes** (exists in `render_check`, not touched) | |

**API** (all opt-in):
- `compactness.load(path)` returns the ink mask.
- `measure(mask)` returns the frame, outer margin, blocks, between and inside empty share, frame empty and cover.
- `detail(words, frame)` returns numbers and words per area, type scale and type-to-room.
- `check(m)` applies the default `THRESHOLDS`. Those carry no "too empty" key by design.
- `unresolved_footnotes(body, notes)` and `missing_as_of(texts)` are the annotation checks.

**Tests:**
- 11 in `tests/test_compactness.py`.
- Full suite: 1513 passed, 14 skipped (`python -m pytest tests`).
- The golden renderer test passes.
- `deck`, `cli`, `preflight`, `render_check` and `chart_integrity` are not touched.

## Limits

- **Roles come from a keyword rule.** "Other" is 36 % of bank pages, and range has only 35 bank pages. The range
  findings have wide CIs.
- **The bank sample is 28 filings, many books with many pages each.** Clustered CIs account for this. Bank pages
  are model-annotated for roles only; all measures are pixel or OCR.
- **The ink mask counts light fills as ink.** That is why the empty-window share is the headline and cover is not.
- **Outer margin on bank pages is understated** where scans touch the image edge (23 % of pages). Without those
  pages the bank median is 0.124, so the gap holds.
- **OCR recall on our pages is 0.81,** so our number counts are low. The direction of the detail result is safe.
- **This is one configuration (AUTO-bench "best").** The AUTO-space arm, which lowered bands, is not re-measured
  here.
