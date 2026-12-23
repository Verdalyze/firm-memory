# Where bank analytical pages put the title (TP)

23 December 2026. Protocol: [protocols/TP-title-position.md](protocols/TP-title-position.md), committed before any page was coded. Data and scripts are kept outside the repo in `<workspace>/firm-memory-dt/tp/`. That folder holds `codes.tsv`, `sample.json`, contact sheets, overlays, `measure.json`, `stats.py`, `evalx.py` and `pjt.py`. The sample was drawn by `scripts/tp_sample.py`.

## Answer

Of the 20 advisers sampled, 19 put the title at the top of every analytical page. **PJT Partners is the exception.** All of its analytical pages, in two books from different years, put the title in a left-hand column with the body beside it. No sampled page put the title at the bottom, rotated it, inset it in a mid-page band or left it out. Outside PJT, 1 of 201 pages was an exception: one Morgan Stanley page carries a table pasted into the top-right corner above the title.

On the PJT pages the raster extractor does mislocate the title and the body grid. It does so on every one, while getting every matched normal page right. A failing test now records this.

## Sample

| Part | Pages | Source |
|---|---|---|
| DT | 64 | All registered pages in `firm-memory-dt/sample.json`: 8 books from 8 advisers, mostly filed in early 2025 |
| Corpus | 154 | Seeded (20261223) draw of up to 9 analytical pages per adviser stratum from `corpus/edgar`, filed 2025-06 to 2026-12. There are 18 single-firm strata and one `joint` stratum (Goldman Sachs + Morgan Stanley). Rothschild had only 1 eligible page and JPMorgan 9 |

No sampled page was excluded on sight. Two Goldman/Morgan Stanley process pages are heavily redacted but keep their titles, so they were kept. Pages come in clusters: most strata draw from one or two exhibits, so the effective number of independent books is about 25, not 218.

## Rates

Exception = `SIDE`, `BOTTOM`, `INSET`, `ROTATED` or `NONE` (protocol). Wilson 95% intervals.

| Set | Exceptions | Rate | Wilson 95% |
|---|---|---|---|
| DT pages | 9/64 | 14.1% | 7.6%–24.6% |
| Corpus pages | 9/154 | 5.8% | 3.1%–10.7% |
| Pooled | 18/218 | 8.3% | 5.3%–12.7% |
| Pooled, PJT removed | 1/201 | 0.5% | 0.1%–2.8% |

Code counts: `TOP` 200, `SIDE` 17, `INSET` 1, all others 0. No page was `TOP_LOW`: every title starts between 3% and 14% of page height. On 18 pages (8%) the title sits inside a filled band at the top: Lincoln (dark band), Goldman/Morgan Stanley Bumble books (yellow) and one Morgan Stanley football field (yellow).

| Adviser | n | Exceptions | Wilson 95% |
|---|---|---|---|
| PJT Partners | 17 | 17 | 82%–100% |
| Morgan Stanley | 17 | 1 | 1%–27% |
| Centerview, Citi, Houlihan Lokey, Moelis | 17 each | 0 | 0%–18% |
| Barclays, BofA, Evercore, Goldman Sachs, GS + MS joint, JPMorgan, Jefferies, Macquarie, Perella Weinberg, Stifel/KBW, William Blair | 9 each | 0 | 0%–30% |
| Lincoln International, Qatalyst | 8 each | 0 | 0%–32% |
| Rothschild & Co | 1 | 0 | 0%–79% |

Supplementary check (not in the protocol): the other 22 analytical pages of the 2026 PJT book were also all `SIDE`. The book's appendix divider was not counted.

**Decision rule (protocol).** The pooled upper bound, 12.7%, exceeds 5%, and one adviser has two or more exceptions, so the rule calls for a non-top title placement. The evidence for it comes from PJT only.

## Exception list

| Id | Adviser | Accession | Exhibit | Page | Code | What it is |
|---|---|---|---|---|---|---|
| D20 | Morgan Stanley | 0001193125-25-079623 | d946494dex99c15 | p8 | INSET | An LTM EBITDA bridge table is overlaid at the top right. It starts at the top edge, above the title, and runs beside it. The title is still top-left. |
| D25 | PJT Partners | 0001140361-25-009909 | ny20040790x19_excx | p8 | SIDE | Left column: title, then a share-price stats table. Chart on the right. |
| D26 | PJT Partners | 0001140361-25-009909 | ny20040790x19_excx | p15 | SIDE | Title in left column; football field on the right |
| D27 | PJT Partners | 0001140361-25-009909 | ny20040790x19_excx | p6 | SIDE | Title in left column; bid-evolution table on the right |
| D28 | PJT Partners | 0001140361-25-009909 | ny20040790x19_excx | p16 | SIDE | Left column: title and key assumptions. DCF table on the right. |
| D29 | PJT Partners | 0001140361-25-009909 | ny20040790x19_excx | p20 | SIDE | Title in left column; analysis-at-various-prices table on the right |
| D30 | PJT Partners | 0001140361-25-009909 | ny20040790x19_excx | p22 | SIDE | Title in left column; broker forecast tables on the right |
| D31 | PJT Partners | 0001140361-25-009909 | ny20040790x19_excx | p5 | SIDE | Title in left column; three-column process timeline on the right |
| D32 | PJT Partners | 0001140361-25-009909 | ny20040790x19_excx | p13 | SIDE | Left column: title and forecast drivers. Chart and table on the right. |
| C109 | PJT Partners | 0001193125-26-067535 | d95008dex99cii | image 8 (g95008ex99_c2p8g1.jpg) | SIDE | Left column: title and key assumptions. Two charts on the right. |
| C110 | PJT Partners | 0001193125-26-067535 | d95008dex99cii | image 12 (…c2p12g1.jpg) | SIDE | Left column: title and legend. Two-panel chart on the right. |
| C111 | PJT Partners | 0001193125-26-067535 | d95008dex99cii | image 29 (…c2p29g1.jpg) | SIDE | Title in left column; LBO table on the right |
| C112 | PJT Partners | 0001193125-26-067535 | d95008dex99cii | image 25 (…c2p25g1.jpg) | SIDE | Title in left column; precedents table on the right |
| C113 | PJT Partners | 0001193125-26-067535 | d95008dex99cii | image 30 (…c2p30g1.jpg) | SIDE | Left column: title and key assumptions. Three tables on the right. |
| C114 | PJT Partners | 0001193125-26-067535 | d95008dex99cii | image 15 (…c2p15g1.jpg) | SIDE | Title in left column; projections table on the right |
| C115 | PJT Partners | 0001193125-26-067535 | d95008dex99cii | image 23 (…c2p23g1.jpg) | SIDE | Left column: title and a comps table. Charts on the right. |
| C116 | PJT Partners | 0001193125-26-067535 | d95008dex99cii | image 26 (…c2p26g1.jpg) | SIDE | Left column: title and key assumptions. DCF and sensitivity on the right. |
| C117 | PJT Partners | 0001193125-26-067535 | d95008dex99cii | image 14 (…c2p14g1.jpg) | SIDE | Title in left column; FDSO/TEV tables on the right |

The PJT template is the same in both books. A header row carries the section badge, a "PJT Partners" label and the logo. The title, usually two to four lines, starts at about 13.7% of page height and 1.6% of width. An italic coloured subtitle follows. The body sits in a tinted panel from about 26% of width, and its top (about 12.7%) is level with the title or slightly above it.

## Extraction check

`style_extract.measure_page` and `fidelity.heading` were run on all 18 exceptions. Each was compared with one matched `TOP` page. D20 was matched with D19, the nearest page in the same exhibit. **Deviation:** no PJT page is `TOP`, so the protocol's same-adviser match was impossible. Each PJT page was instead paired index-wise with the next book's page: D25–D32 with Qatalyst D33–D40, and C109–C117 with Perella Weinberg C118–C126.

How the true positions were set:
- **PJT pages.** True positions come from the overlays (`firm-memory-dt/tp/overlay/`) and are constant across the template: title top 0.137, x 0.016, body top 0.127. Body left is 0.015 where the left column holds body content (assumptions, a legend or a table) and 0.257 otherwise.
- **Matched normals.** The detected lines were checked by eye on the overlays and all sat on the title, the first body element and the body edge. Their truth is therefore the measured value, so the normals' 0% failure rate is a visual check, not an independent measurement.

| Measure | Exceptions failing | Matched normals failing |
|---|---|---|
| Title, pre-registered rule (top off by > 0.02, or none found) | 12/18 | 0/18 |
| Title, also counting a detection > 0.05 of width away from the title (amendment, see below) | 17/18 (all 17 PJT) | 0/18 |
| `fidelity.heading` top | 13/18 | 0/18 |
| Body grid (`content_top` off by > 0.03 or `margin` off by > 0.02) | 17/18 | 0/18 |

What the extractor locks onto on PJT pages:
- **The section badge or the "PJT Partners" header line** at about 0.03–0.04 of height (D25–D28, D31, D32).
- **The "For reference only" box** (D29, D30, C109, C111, C113).
- **The body panel's header band** at about 0.13 of height and x 0.26–0.63 (C110, C112, C114, C116, C117). In these five cases the top lands within 0.02 of the true title top by coincidence, which is why the pre-registered rule passes them. The element found is still the navy table header, not the title, so its size, colour and x are all wrong. The amendment counts a detection more than 0.05 of width away from the true title x as a failure. It was added after seeing these cases and is reported alongside the pre-registered figure.
- **Nothing**, on C115.

**Body grid.**
- `content_top` falls inside the title column or below the panel header.
- `margin` is set by the left column's title lines and source notes (about 0.016) on pages where the body actually starts at 0.257.

**D20.** The title is found correctly. `fidelity.heading` takes the overlaid table's top edge, 0.01, as the title. `content_top` (0.204) ignores that table, which counts as a body-grid failure only under the strict reading that the overlay is body.

**Consequence for a house profile.** `extract()` was run over the 8 DT PJT pages. It returns title top 0.038, x 0.014, maroon, with `title.top` confidence 1.0. The real title (black, about 0.045 of height) was filed as the subtitle. On the 9 corpus pages it returns title top 0.127, x 0.363, navy (the table header), confidence 0.44, with margin 0.017. A PJT-style house would therefore get a confidently wrong profile, and the renderer would place a top title at the badge's position in the badge's colour.

**Test.** `tests/test_style_extract.py::test_side_column_title_is_found_and_body_grid_starts_right_of_it` is marked `xfail(strict=True)`. It uses a synthetic page with a section badge, a three-line left-column title, a body panel to the right and source notes under the title. It reproduces both failures: the title found is the panel header (x 0.26, navy) and the margin is 0.015, not 0.26. The rest of the file still passes (14 passed, 1 xfailed).

## Recommendations

**Renderer.** Keep top-title framing as the default. The evidence supports it for 19 of 20 advisers, with an exception rate outside PJT of 0.5% (CI to 2.8%). Add one opt-in frame mode, `title.position: side`:
- the title column is about 0.21 of width, starting at x 0.015;
- the body panel runs from about 0.26 of width;
- the body top is level with the title top (about 0.13), not clamped below it;
- assumptions, legends and small tables may sit under the title in the left column.

Do not build bottom, rotated or mid-band modes: none appeared in 218 pages. The D20 overlay is a one-off paste-up and does not need a mode.

**Extractor.** The fix is not trivial, so it was not made. In order:
1. **Abstain before guessing.** Treat a page as side-titled when a vertical gutter clear of ink spans most of the page height between x ≈ 0.17 and 0.26 of width, and the column left of it opens with the largest type below the header row. In that case do not run the top-band search. Read the title from that column, set the body margin right of the gutter, and write `title.position: side` with the column width.
2. **Reject false candidates even without side detection.** Reject a title candidate that is a filled band's own colour on a band, or that sits inside a dashed or ruled box near the top edge. These are the badge and "for reference only" cases. Lower `title.top` confidence when the candidate's x differs from the page's left text edge by more than 0.05.
3. **Apply the same guard in `fidelity._heading`.** It shares the top-30% window and fails on the same pages, so `title_top` in the fidelity feature vector is wrong for PJT-style pages.

The xfail test should start passing after step 1.

**Coverage.** The PJT finding rests on two books, filed 2025 and 2026, for two deals; within those books it holds on 39 of 39 analytical pages checked. Before more houses are relied on, check that another adviser has no side-title template. This sample had about 25 independent books and one coder. A second coder or another book per adviser would tighten the 0%–30% upper bounds for the nine-page strata.

## Limitations

- **One coder.** Contact sheets were read first, and full resolution was used only for D20 and the extraction overlays. The approximate title tops in `codes.tsv` were estimated from thumbnails.
- **Deviations from the protocol.** Codes are stored as `codes.tsv`, not `codes.json`. Matched normals for PJT come from another adviser. The x-distance title rule was added after seeing results and is reported alongside the pre-registered rule.
- **Truth for normals equals the extractor output after visual confirmation.**

## Fix (23 December 2026)

`style_extract.measure_page`, `style_extract.extract` and `fidelity._heading` now handle side titles. The renderer is unchanged.

**What changed.**
- **Side detection** (`fidelity.side_gutter`). A page counts as side-titled when three things hold. First, a run of columns between 15% and 30% of width has no ink from 2% to 92% of page height. Second, that run is at least 0.6% of width wide. Third, there is ink on both sides of it. The title is then read from the column left of the gutter. If that column holds no title, the top-band search runs as before.
- **Word-space guard** (`fidelity.same_line`). A word space in a top title can leave an empty band of columns when nothing below it crosses that x. One Perella Weinberg page (C121) and one Macquarie page (C083) did this during development. So the side reading is dropped when the strip just right of the gutter holds a text run (not a near-solid band) that starts on the title line's top row and is 0.7 to 1.5 times its height.
- **Badge guard** (`fidelity.boxy`, both detectors). A title candidate is rejected if it is under half the page wide and at least 80% of its own span is ink, at the median row. Heavy bold titles reach about 65%; the PJT section badge is about 91%. A first-and-last-row "box border" rule was tried and dropped: it rejected a real title (C049) and never matched the dashed "For reference only" box. That box is now only avoided because it sits right of the gutter.
- **Profile.** In side mode, `measure_page` makes three changes. It sets `title.position` to `"side"` and records the gutter's left edge in `title.column`. It takes `content_top` as the first ink right of the gutter, starting 0.02 above the title's top. It takes `margin` as the first inked column right of the gutter. `extract` writes `title.position` by majority, with its confidence, and the median `title.column`.
- **Confidence.** `title.flush` is false when other ink sits more than 0.05 of width left of the title on the title's own rows. That is what happens when the panel header is found next to the real title. `extract` then scales `title.top` confidence by the share of flush pages. The study's "page left text edge" was read as the left edge of ink on the title's own rows, not the body margin. The existing fixture puts its title 0.15 to the right of its body and must keep confidence 1.0.

**Before and after.** Same 18 exceptions and 18 matched normals, same truth and rules as the Extraction check above. The script is `evalx.py` run on `measure_fix.json`. All 218 pages were re-measured.

| Measure | Exceptions before | Exceptions after | Normals before | Normals after |
|---|---|---|---|---|
| Title, pre-registered rule | 12/18 | 0/18 | 0/18 | 0/18 |
| Title, also counting x off by > 0.05 | 17/18 | 0/18 | 0/18 | 0/18 |
| `fidelity.heading` top | 13/18 | 1/18 (D20) | 0/18 | 0/18 |
| Body grid, study truth | 17/18 | 9/18 | 0/18 | 0/18 |
| Body grid, panel-edge truth for side pages | — | 1/18 (D20) | — | 0/18 |

- **Body-grid rows.** The study's truth puts the body's left edge at 0.015 on the 8 PJT pages whose left column holds body content (D25, D28, D32, C109, C110, C113, C115, C116). The fix instead sets `margin` to the panel edge (about 0.26), as the side-frame recommendation asks. Under the study's truth those 8 pages still fail; under the panel-edge definition they pass. The row "panel-edge truth" uses 0.257 for them.
- **D20** (Morgan Stanley inset) is unchanged. Its title is correct. `fidelity.heading` still takes the overlaid table's top edge, and `content_top` still ignores the table.
- **All 218 pages.** `title.position` is `side` on exactly the 17 PJT pages and on none of the 201 others. `measure_page`'s title, `content_top` and `margin` are byte-identical to before on all 201 non-PJT pages. `fidelity.heading` changed on one non-PJT page, C016 (BofA Securities): it went from 0.128 to none. 0.128 was a filled bar 0.40 of width wide, now rejected as a badge. The true title is at 0.065, so that page was already wrong before the fix.
- **House profile.** `extract()` was re-run over the 8 DT PJT pages and, separately, the 9 corpus PJT pages.

  | PJT pages | Title top | x | Colour | `title.top` confidence | position | column | margin |
  |---|---|---|---|---|---|---|---|
  | 8 DT | 0.138 | 0.017 | black | 1.0 | `side` | 0.24 | 0.265 |
  | 9 corpus | 0.135 | 0.018 | black | 1.0 | `side` | 0.24 | 0.263 |

  Before the fix, the DT pages gave the badge (0.038, maroon, confidence 1.0) and the corpus pages gave the table header (0.127, x 0.363, navy). The corpus subtitle is now the navy italic line, as it should be.

**Tests.** The strict-xfail test now passes and its marker is removed. It also checks `position`, line count, colour and the body top beside the title. New tests cover:
- the extracted side profile;
- `fidelity.heading` on the side page;
- a badge in the top window, in both detectors, with `_page` unchanged;
- a top title over a legend/chart gutter, which must not be read as side;
- the flush confidence.

`tests/test_style_extract.py` and `tests/test_fidelity.py` pass, and so does the golden renderer test. One fixture changed: `tests/test_table_style.py` drew its stand-in title as a solid 0.34-width block, which the badge guard now rejects. It is now drawn as glyph stems, like the other fixtures.

**Limits.**
- **Narrow margins.** The two closest calls were a 0.0045-width word space (C083, rejected by the 0.006 minimum) and PJT gutters as narrow as 0.008 of width (C116). A house with tighter side gutters would be missed, and a top title whose word space is wider than 0.006 of width, over a gutter, depends on the word-space guard alone.
- **Tuning is not independent.** The thresholds were tuned on these 218 pages, so their zero false-positive rate is in-sample.
