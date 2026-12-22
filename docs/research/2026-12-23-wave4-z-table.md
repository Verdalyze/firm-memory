# Wave 4 Z: per-filing table micro-style from page pixels

23 December 2026. Branch `wave4-z`. Protocol, registered before any measurement: `docs/research/protocols/Z-table-style.md`
(commit 761a9d9). Hand labels committed before the extractor ran on any evaluation page (a808628). Extractor frozen at
238776c. No model calls.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
      uv run python scripts/wave4_z_table.py dev | agree | render before|after|reliable | compare | sheet

Outputs: `<workspace>/firm-memory-wave4-z/` (`agree-registered.json`,
`agree-summary-registered.json`, `agree-posthoc.json`, `compare.json`, `<KEY>/table-profile.json`, renders, and
`sheet-<KEY>.png`: real | before | after | reliable-only).

## Summary

1. **Primary (attribute agreement): not supported.** The filing profile predicted the hand label on 0.612 of 196
   page × attribute cells. The target was 0.75, and the majority-label baseline scores **0.735**. The extractor is
   worse than always guessing the commonest label.
2. **Before/after layout distance: not supported.** On the 17 of wave 4 Q's 20 pages that draw, the median paired
   difference is +0.000. 2 pages are closer, 5 farther and 10 tied. Q's `fill` defect count goes from 6 to 5 and
   `rules` from 9 to 6.
3. **One real gain.** A dark header band measured from the Moelis filing takes MO-PREM from 0.415 to 0.279. The
   secondary arm that applies only the attributes that reached 0.70 (header fill, width, negatives) has 2 closer,
   0 farther and 15 tied. That arm was not registered.
4. **Why it fails.** Per-page detection is the bottleneck: 0.526 pooled on the evaluation page itself. Dense bank
   tables have no white gap between rows. Text lines merge, and everything that hangs off a text line breaks with
   them: a fill read as "behind a row", bold, italic and indent. At 800–1333 px page width a regular stroke is
   1 px and a bold one 2 px, and a 1 px against 2 px rule is within JPEG blur. Within-filing variation adds to
   this: a book's comps page and DCF page often style their tables differently.
5. **The renderer side works and is opt-in.** New fields are `table.band_fill`, `table.subtotal_bold`,
   `table.ratio_italic`, `table.indent`, `table.max_width`, a null `table.header_rule` (no rule), and
   `numbers.negative` / `numbers.dollar`. The golden test is byte-identical and the full suite passes (1,136
   passed, 5 skipped, after merging `research/benchmark-validity`).

## What was built

- `style_extract.measure_table(path)`, from pixels:
  - table boxes come from wave 4 P's `measure_layout`;
  - per box: rule, fill and band runs (rows ≥ 45% non-white, split where the row's dominant colour changes);
  - the column-header boundary: the first rule or band with text above it, chained through stacked banners and
    header fills;
  - the header fill (none / light / dark) and its colour, and the header rule (none / thin / thick, from a
    darkness-weighted thickness);
  - body-row separation (none / rules / banded) and tinted body rows with their colour;
  - bold rows (mean stroke run ≥ 1.3× the table median) and italic rows (column-profile sharpness sheared forward
    over sheared backward, ≥ 1.08);
  - indented labels, and the main table's width against the content width.
- `style_extract.number_format(texts)`: negatives in parentheses or with a minus, and the dollar sign on all
  amounts, first and total rows only, or none (share of amounts carrying `$`, from stored page text).
- `style_extract.extract_table(pages, texts)`: votes the pages into opt-in `table` and `numbers` fields, plus
  `labels` and `confidence`.
- `render_pptx`, all opt-in:
  - `band_fill`;
  - `subtotal_bold: false`;
  - `ratio_italic: false`;
  - `indent` (share of slide width; 0 = none);
  - `max_width` (share of content width, never under the natural width);
  - `header_rule: null` (no rule under the header);
  - `numbers.negative` (`parens` / `minus`);
  - `numbers.dollar: first_total` (strips `$` except on the first and subtotal/highlight rows).
- Tests: `tests/test_table_style.py`. A synthetic BMP table covers header band, fill, bold, italic and indent, and
  so does a plain variant. Further tests cover voting into fields, the number format, and each render field off
  and on.

The existing fields `subtotal_fill` (Q), `max_stretch` and `align` (H) were reused, not duplicated.

## Measure 1: attribute agreement (20 pages, 14 banks)

PWP (Perella) was dropped by the protocol rule: the drawn page is a bar-chart grid, not a table. JEF is a
labelled-text terms table with no column header, so A1 and A2 are undefined there. Fit pages: 5–6 other table
pages of the same book.

| attribute | filing profile vs hand (registered) | detector on the page itself | majority label |
|---|---|---|---|
| A1 header fill | **13/18 (0.72)** | 10/18 | none 13/18 |
| A2 header rule | 8/19 (0.42) | 9/19 | thin 11/19 |
| A3 body rows | 13/20 (0.65) | 10/20 | none 14/20 |
| A4 tinted body row | 10/20 (0.50) | 8/20 | yes 18/20 |
| A5 bold rows | 13/20 (0.65) | 12/20 | yes 19/20 |
| A6 italic rows | 10/20 (0.50) | 9/20 | yes 11/20 |
| A7 indent | 10/20 (0.50) | 11/20 | yes 12/20 |
| A8 full width | **18/20 (0.90)** | 12/20 | yes 16/20 |
| N1 negatives (text) | **14/20 (0.70)** | 12/20 | parens 14/20 |
| N2 dollar (text) | 11/19 (0.58) | 10/19 | first_total 16/19 |
| **pooled** | **0.612** | 0.526 | **0.735** |

Rule: supported needs ≥ 0.75 and +0.10 over the baseline. **Neither holds.** By the protocol, A2–A7 and N2 are
"not reliable" and must not be switched on by default in a profile built from them. Even the three that pass
0.70 only tie the majority label: A1 13 against 13, N1 14 against 14, and A8 18 against 16.

**Post hoc (after looking; not the registered result).** A tinted row was counted only when a whole detected text
line sat inside it. Counting any fill run below the header instead raises A4 to 15/20, pooled to 0.638 and the
detector's A4 to 11/20. The verdict stands. This fix is in the code (`agree-posthoc.json`). The before/after
renders below used the frozen extractor.

### Hand labels (hand, with the filing profile's prediction in brackets where it differs)

Labels are the agent's, from full-resolution images and zoomed crops. "first" means $ on first and total rows
only; "?" means undefined or ambiguous and is not scored.

| page | A1 | A2 | A3 | A4 | A5 | A6 | A7 | A8 | N1 | N2 |
|---|---|---|---|---|---|---|---|---|---|---|
| GS-DCF | none | thin (thick) | none (rules) | yes (no) | yes | yes (no) | yes (no) | yes | paren | first |
| MS-DCF | none | thin | rules | yes (no) | yes (no) | yes (no) | yes (no) | no | paren | first |
| MS-PREC | none | thin | rules | yes (no) | yes (no) | no | no | no | paren | ? (first) |
| CITI-DCF | none (dark) | thin (none) | none | yes | yes (no) | yes (no) | yes | yes | paren | first |
| JPM-COMPS | none | thin (none) | rules | yes (no) | yes | no (yes) | no | yes | paren | first (all) |
| JPM-DCF | light (none) | thin | none (rules) | yes (no) | yes | yes | yes (no) | yes | paren | first (all) |
| CV-COMPS | none | thick (thin) | banded (none) | yes | yes | no (yes) | yes | yes | none (paren) | first |
| CV-DCF | none | thick (thin) | none | yes | yes | yes | yes | yes | paren | first |
| CV-PREC | none | thick | none (rules) | yes (no) | yes (no) | no | no (yes) | yes | paren | first |
| EV-PREM | none | thick | none | yes (no) | yes (no) | no | no (yes) | yes | none (paren) | first |
| EV-DCF | none | thin (thick) | none | yes (no) | yes | yes | yes (no) | yes (no) | paren | first |
| KR-COMPS | light (none) | thin | none | no | yes | no (yes) | no | yes | minus (paren) | none (first) |
| MO-PREM | dark | none | rules | yes | yes | yes (no) | yes (no) | yes | paren | first (all) |
| MO-DCF | dark | none | none | yes | yes (no) | yes | yes (no) | yes | paren | first |
| HL | none | thin (none) | none (rules) | yes (no) | yes | yes (no) | yes | yes | paren | first (all) |
| CIBC | none (dark) | thick (none) | none (rules) | yes | yes | no (yes) | no (yes) | yes | none (paren) | all |
| BARC | none | thin (thick) | none | yes | yes | yes | yes | yes | paren | first (all) |
| PJT | ? (none) | thin (none) | none | yes | yes | yes | yes (no) | no | paren | first (all) |
| LE | light (dark) | thick (none) | none (rules) | yes | yes | no | no | yes | none (paren) | first |
| JEF | ? (dark) | ? (thick) | rules | no (yes) | no (yes) | no (yes) | no | no (yes) | none (paren) | none (all) |

Patterns in the errors:
- **Fills and bold are under-called.** These are the attributes the eye finds most obvious: GS's yellow key rows,
  MS's blue total rows. The cause is merged text lines (see Summary 4).
- **Banners and section bars read as dark header fills** (CITI-DCF, CIBC, LE, JEF).
- **A thin header rule (1 px) and a thick one (2 px) are not separable** at these resolutions (A2 0.42).
- **Italic is near chance** (0.50) at 7–9 px x-height.
- **N2 over-calls "all"** on 6 filings. On a 6-page sample the dollar-share threshold (0.7, set on development
  pages) sits close to the real shares, which are 0.5–0.8.

The labels are also skewed (A4 yes 18/20, A5 yes 19/20). A prior "every bank shades and bolds its total rows" beats
this measurement.

## Measure 2: before/after layout distance (wave 4 Q's 20 pages)

Before is Q's after arm (spec as transcribed, `house.teardown` fixes, Q's scale search), redrawn on this branch.
It reproduces Q's numbers: GS-DCF 0.142, MO-PREM 0.415, and the same three pages that do not draw (MS-PREC,
CITI-DCF, EV-DCF). After writes the extracted `table` and `numbers` fields over the profile; hand profiles are
overridden too.

| | n | median diff | closer | farther | tie (≤0.002) | median before → after | fill defects | rules defects |
|---|---|---|---|---|---|---|---|---|
| **after, all (registered)** | 17 | +0.000 | 2 | 5 | 10 | 0.208 → 0.210 | 6 → 5 | 9 → 6 |
| after, auto profiles | 7 | +0.000 | 2 | 3 | 2 | 0.257 → 0.256 | 4 → 3 | 6 → 3 |
| reliable-only (not registered) | 17 | +0.000 | 2 | 0 | 15 | 0.208 → 0.208 | 6 → 6 | 9 → 9 |

Rule: supported needs a median ≤ −0.005 and more closer than farther pages. **Not supported.** No page lost its
render.

Per page, before → after:
- closer: MO-PREM 0.415 → 0.279 and MO-DCF 0.389 → 0.376 (a dark header band, as Moelis draws);
- farther: MS-DCF 0.106 → 0.128, CV-PREC 0.178 → 0.195, KR-COMPS 0.493 → 0.518, GS-DCF 0.142 → 0.148,
  CV-DCF 0.173 → 0.176;
- everything else within 0.002, including the four football-field and bar pages, which these fields do not reach.

**Font check (controller note).** `research/benchmark-validity` was merged (b603a68) and every arm re-rendered.
`pdffonts` on CITI-PREM shows Work Sans Regular and Bold drawn. The auto-profile pages draw Arial (Liberation
Sans), as in Q, because Q's cached auto profiles hold `font: Arial`. The PNGs are byte-identical to the
renders made before the merge, so no number changed.

**By eye** (sheets real | before | after | reliable, every sheet built; MO-PREM, CV-PREC and MS-DCF viewed at
full size):
- MO-PREM after has the navy header bands of the real page, but on all four tables. The real page has one band
  over the first table and lighter heads elsewhere. That is closer by distance, and still not the book.
- CV-PREC and MS-DCF: before and after are hard to tell apart at page scale. The visible gap to the real page is
  type size and spread (our tables are small and set high on the page), not table micro-style.
- No bank name, logo or wordmark appears on any of our renders. All show Kestrel Lane Advisory.

## What this says

1. At the corpus's resolution, pixels do not reliably give per-row micro-style (bold, italic, indent, which rows
   are tinted, rule weight). Coarse attributes come out at about the baseline: header band yes or no, table
   width, and sign convention (from text). The pixel route needs either higher resolution or a better line
   segmenter for gapless tables; for example, split ink runs at row-profile minima, which this wave did not try.
2. Even with perfect attributes, layout distance barely moves. Wave 4 Q's measure is dominated by where the ink
   sits on the page, and these fields change ink by tints and hairlines. The judge of this work has to be a
   table-level comparison, for example crops of one table, real against ours. Page-level layout distance is not.
3. The useful product is the renderer fields. A human can fill them in from one look at a book: one profile,
   about ten values. That is cheaper than this extractor and right more often.

## Not checked

- The hand labels are one reader's (the agent's), with no second rater. A2 (1 px against 2 px) and N2 were the
  hardest to call.
- Native .pptx tables (`extract_pptx`) were not used for table style.
- Header caps, header alignment and units placement are not measured.
- Decimals are recorded nowhere and not applied, because rounding would change facts.
- The renderer applies `$` stripping only; it never adds `$`.
- `graphify update .` was not run: the graph lives only in the main checkout.
- No owner or judge rating.
