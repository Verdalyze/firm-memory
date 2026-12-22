# Renderer ceiling: how close can a perfect spec get to a real bank page?

22 December 2026. No model calls. Reproduce with `env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/renderer_ceiling.py --v2`; outputs go to `<workspace>/firm-memory-renderer-ceiling/` (`v1/`, `v1-optin/`, `v2/`, `metrics.json`).

## Summary

The question is how much of the gap between our slides and bank pages belongs to the renderer and how much to the model. To separate the two, I hand-wrote the best spec I could (an "oracle") for four set-R pages, using values read off the page. I rendered each spec at the page's own shape and compared it with the real page by eye and with a cheap pixel measure.

- **With spec v1, the renderer is not the main gap on table pages, but it is on two of four page types.** The v1 oracles for the Goldman Sachs DCF and the Morgan Stanley precedents page are recognisably the same page: same tables, same order, same density. What v1 cannot express is the bank's structure: the implied-metrics strip, sensitivity grids, spanner headers, a commentary column, more than 3 panels. At default settings the Citi DCF page does not render at all. It renders with the column-fallback opt-in, but only by squashing its four grids into one table.
- **The model is the bigger gap where the page is half empty.** The model's native Goldman DCF has a 46% empty band and only 18% of its ink below mid-page; the real page has 4% and 47%. The model's native Citi page has 27% and 29%. The oracle for the same page leaves 3%. The renderer can fill the page; the model writes a short spec.
- **Spec v2 (opt-in) closes the structural gaps.** It adds a strip, grids, spanners, bullets, panel rows and dense tables. All four oracles render with every element on the bank page; Citi needs one compromise, the bridge placed beside the build because v2 rows cannot span. Text-and-rule density ("dark") rises on three of four pages, but stays at 0.3–0.5x the bank's, except Citi at 1.3x.

## Pages

| key | page | type | shape |
|---|---|---|---|
| MS9 | Morgan Stanley, Soho House, p9 (`0001140361-25-035726-…ciislide9`) | football field + implied-metrics strip | 1056x816 |
| GS6 | Goldman Sachs, Select Medical, p5 (`0001104659-26-043531-…cxiiiimg006`) | DCF build + three WACC x g grids | 1100x849 |
| MS19 | Morgan Stanley, Soho House, p19 (`…ciislide19`) | precedent transactions: deal table, take-privates, implied range, commentary | 1056x816 |
| CITI14 | Citi, Ulysses, p14 (`0001193125-26-362085-…p14g1`) | DCF build + four grids + firm-value bridge | 1200x675 |

The oracle specs are in `scripts/renderer_ceiling.py`: `MS9`, `GS6`, `MS19` and `CITI14` for v1, and `v2()` for v2. They are hand transcriptions, so they are as good as my reading of each page and no better. They are not checked against the facts (`spec.check` would reject some numbers, such as the strip values, that the proxy facts do not state).

## The measure (`src/firm_memory/fidelity.py`, stdlib only)

Each image is converted with `sips` to an 800 px-wide BMP. A pixel is ink if its minimum channel is below 215 or its saturation is above 60, and dark if its minimum channel is below 128. Each oracle is rendered to PNG at the real page's pixel width. JPEG-compressing our PNG at quality 60 left ink unchanged (0.107 → 0.108), so compression does not explain the gaps.

- `ink`: share of the page that is ink. Tinted fills count, so fill colour choice dominates it. GS's yellow rows count; our pale blue tint (E3EEF8) does not.
- `dark`: text, rules and solid bars. This is the better density proxy.
- `gap`: the tallest empty band between the first and last ink, as a fraction of page height. It catches half-empty pages.
- `bands`: runs of inked rows in the busiest vertical third. A rough proxy for line count; row rules and fills merge lines into one run.
- `lower`: share of the ink below mid-page.

**What it misses:** content, numbers, wording, alignment, type face and size, colour identity, and whether an element is the right kind of element. Two pages with the same density but different structures score alike. Real-page artefacts (logos, scan borders, off-white grounds) inflate `ink`. MS19's real ink of 0.203 against its dark of 0.044 is mostly that. Use it to flag half-empty or thin pages and to track a change, not to rank designs.

## Results

| page | image | ink | dark | gap | bands | lower |
|---|---|---|---|---|---|---|
| MS9 | real | 0.169 | 0.090 | 0.03 | 21 | 0.57 |
| | oracle v1 | 0.082 | 0.027 | 0.02 | 41 | 0.53 |
| | oracle v1 + opt-ins | 0.126 | 0.054 | 0.02 | 38 | 0.53 |
| | **oracle v2** | 0.091 | 0.028 | 0.02 | 38 | 0.54 |
| | model native (H25 run) | 0.088 | 0.035 | 0.02 | 22 | 0.58 |
| | model HTML (xbank-v3b) | 0.132 | 0.062 | 0.02 | 67 | 0.48 |
| GS6 | real | 0.246 | 0.094 | 0.04 | 29 | 0.47 |
| | oracle v1 | 0.083 | 0.017 | 0.03 | 38 | 0.51 |
| | **oracle v2** | 0.107 | 0.039 | 0.06 | 36 | 0.56 |
| | model native | 0.058 | 0.022 | **0.46** | 22 | **0.18** |
| | model HTML | 0.200 | 0.150 | 0.06 | 28 | 0.39 |
| MS19 | real | 0.203 | 0.044 | 0.03 | 47 | 0.64 |
| | oracle v1 | 0.069 | 0.012 | 0.02 | 42 | 0.51 |
| | **oracle v2** | 0.075 | 0.014 | 0.02 | 39 | 0.43 |
| | model native | 0.072 | 0.018 | 0.02 | 46 | 0.54 |
| | model HTML | 0.133 | 0.083 | 0.02 | 41 | 0.48 |
| CITI14 | real | 0.140 | 0.036 | 0.01 | 28 | 0.62 |
| | oracle v1 | fails: build table (21 x 8) does not fit | | | | |
| | oracle v1 + opt-ins | 0.117 | 0.030 | 0.03 | 35 | 0.53 |
| | **oracle v2** | 0.139 | 0.048 | 0.03 | 34 | 0.61 |
| | model native | 0.108 | 0.062 | **0.27** | 22 | **0.29** |
| | model HTML | 0.181 | 0.115 | 0.05 | 34 | 0.39 |

The opt-ins (horizontal bands, column fallback) change only MS9, where wide navy band blocks raise dark, and CITI14, which renders with them. On the GS and MS19 tables, v1 output with and without opt-ins is identical.

## Page by page (read from the PNGs beside the real pages)

**MS9.** *v1 oracle:* every bar, alternative box, marker and reference line is in place, at the right values, and the layout is clean. Gaps: (1) the 6-row implied-metrics strip under the axis is missing, about 15% of the bank page; (2) the circled A/B/C and 1–4 badges are missing; (3) the "each 100 bp of margin ≈ $0.67" callout box is missing; (4) the bank colours methodologies teal and reference statistics navy, while ours are navy and grey; (5) the 4.91 and 4.92 lines stack their labels in tiers, where the bank labels them at different heights; (6) the bank's bars fill more of each row; ours leave air between rows. *v2:* the strip is drawn, one column under each axis value, with its header row replacing the tick labels and the equity and aggregate value rows tinted as on the bank page. Gaps 2–6 remain. Dark stays at 0.03 against the bank's 0.09: the bank's bars are thicker, its fills more saturated, and its label column carries more text.

**GS6.** *v1 oracle:* the 21-row build table is a close match for row order, bold key rows and right-aligned numbers. The three grids, flattened into one 10-column table, read badly. *v2:* "Management Projections" spans the years; there are three separate grids, each with a navy growth-rate header, a rotated WACC band and a tinted, bold centre case. This is the closest of the four to the bank page. Remaining differences: italic ratio rows; yellow key-row fills (we use pale blue); the logo and "INVESTMENT BANKING" header block; the circled "A"; the bank's tighter row pitch (~12 px against our ~18 px at the same width), which leaves the bank room above the grids; and a bottom gap of about 6% under our grids.

**MS19.** *v1 oracle:* the deal table with quartile rows matches well. The commentary column cannot be expressed (it would be a 4th panel), and headers read "Premium Paid: 1-Day Prior", which forces two-line headers. *v2:* a commentary column at left (about 30% width) and the deal table at right, with a "Premium Paid" spanner. Beneath sit the take-privates table and the implied share price table side by side, with spanners "Applied Premium Range" and "Implied Share Price". This is the bank's arrangement. Remaining differences: the red circles and the "High / Low shown on p. 9" cross-reference; the bank's smaller type and denser deal table; the bank's commentary uses en-dash sub-bullets and bold-underlined emphasis.

**CITI14.** *v1:* fails at default settings. With column fallback it renders, but the four grids collapse into one 6-column table with no labels per grid. *v2:* all content is present: build table (dense rows), firm-value bridge, and four labelled grids with growth-rate headers, WACC bands and base cases. The bank puts the bridge to the right of a 2x2 grid block; v2 rows cannot span, so the bridge sits beside the build. That pushes the build table into dense 7 pt rows while the bridge has air. The bank's thin outer margins (3% vs our 5.7%) and two-column footnotes are the main reasons it fits more.

## What v2 added (all opt-in; v1 default output byte-identical, golden test green)

| feature | gap it closes | test |
|---|---|---|
| `strip` on football fields | MS9 implied metrics | `test_strip_cells_sit_under_their_axis_values`, `test_strip_needs_one_cell_per_value` |
| `grid` panel | GS6, CITI14 sensitivity grids | `test_grid_has_a_column_spanner_a_rotated_row_band_and_a_highlighted_base_case` |
| table `spanners` | MS19, GS6, CITI14 grouped headers | `test_spanners_label_and_rule_their_columns` |
| panel `row`s, min-height row sharing | MS19, GS6, CITI14 mixed arrangements; >3 panels | `test_panel_rows_sit_side_by_side_and_rows_stack` |
| `bullets` panel | MS19 commentary column | `test_bullets_panel_writes_each_point` |
| dense rows (v2 tables only, after normal padding fails) | CITI14 21-row build at 16:9 | `test_v2_tables_tighten_row_padding_before_failing` |
| `spec.check`: ≤ 6 panels in v2, v1 still ≤ 3 | | `test_v1_still_rejects_a_fourth_panel_and_v2_allows_up_to_six` |

`test_v2_keys_are_inert_in_a_v1_spec` pins the guarantee that a v1 spec carrying v2 keys renders exactly as before. I did not build "vertical fill" (task item d). With a full spec, no oracle left more than 6% of the page empty; the half-empty pages come from model specs, which is a content problem.

## Remaining gaps, ranked by how much of a real page they account for

1. **Spec content from the model** (not the renderer). The model's native GS and Citi pages are 27–46% empty because the spec carries a fraction of the page's content. No renderer change fixes that. The prompt and schema must ask for the build table and grids. H26-strip's computed strip is one route.
2. **Density and margins.** Bank row pitch is ~1.25x the type size, against our ~1.9x; side margins are 3–5% against our fixed 5.7%; footnotes run in two columns. Dark ink stays at 0.3–0.5x the bank's on MS9, GS6 and MS19.
3. **Badges and cross-references.** Circled section letters and numbers tie pages to the football field (A–C, 1–4), together with "shown on p. 9" circles. They are not expressible.
4. **Callout boxes** with a pointer, such as MS9's margin sensitivity.
5. **Spanning layouts.** A panel spanning two rows (Citi's bridge beside the 2x2 grids) is not expressible.
6. **Row typography.** Italic ratio rows; key-row fills in a second colour family; bar colour by category (teal vs navy).
7. **Bank furniture:** logo and header block, confidentiality marks.
8. **Chart types beyond the football field.** Goldman's precedent page (img008) is a bar chart with median lines and logos; no spec layout can express it. That page was not among the four.

## What I could not verify

- PNGs come from LibreOffice only; none were opened in PowerPoint. Text in LibreOffice renders lighter than on the banks' JPEGs, which may account for part of the `dark` gap.
- The oracle values were transcribed by eye from 96 dpi JPEGs. I did not check every cell against the proxy text.
- The measure has no human anchor: nobody has checked that lower `gap` or higher `dark` is judged "closer to a bank page".
- The v2 features are exercised only by these four oracles and the unit tests. No model has written a v2 spec, and `spec.SCHEMA` (the prompt) still describes v1.
