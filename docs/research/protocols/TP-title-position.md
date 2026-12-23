# TP: where do bank analytical pages put the page title?

Registered 2026-12-23, before any page in this sample was coded for title position. Rules below are frozen: later changes go in a dated amendment at the end and never edit this text. Negatives are reported.

## Question

The frame renderer places the title at the top and clamps the body below it. The raster extractor (`style_extract.measure_page`, and `fidelity._heading` which it mirrors) looks for the title as the first tall text line in the top 30% of the page, between 16% and 75% of the width. Do recent bank analytical pages ever put the page title anywhere else? If they do, does the extractor mislocate the title or the body grid on those pages?

## Sample

Two parts, analysed separately and pooled.

1. **DT pages.** All 64 registered pages in `<workspace>/firm-memory-dt/sample.json` (sha256 `2e4d003de14d3859053113badf0ffab879f2f91c2a2198d41a02a457d01cfe1d`), images in `firm-memory-dt/pages/`. Already analytical by construction (see `DT-sample.md`). No exclusions beyond the rule in "Exclusions on sight".
2. **Corpus pages.** Slide-reading JSONs under `corpus/edgar/<accession>/<exhibit>/<image>.json` listed in `corpus/edgar/manifest.jsonl` (sha256 `8d8ed09be8fc0f90baad57d9ba7edeadeeb3d0fafa7632550c81428df4e0c78f`; 2025-06 to 2026-12 filings).
   - Adviser = `reference_firms.identify(json["bank"])`. Pages with an empty result (off-roster or unresolved credit) are out of frame. Single-firm credits form one stratum per firm; every multi-firm credit forms one `joint` stratum.
   - Excluded by the reader's `slide_type`: `cover`, `section divider`, `appendix divider`, `disclaimer`, `agenda`, any type containing `table of contents`, `contents` or `divider`, and `unknown`.
   - Allocation: up to 9 pages per stratum (all pages if a stratum has fewer). Seed `20261223`: `random.Random(seed)`, strata in sorted name order, candidates sorted by path, `rng.sample`.
   - Images are copied to `firm-memory-dt/tp/` (outside the repo).

**Exclusions on sight.** If a sampled page turns out on viewing to be a cover, divider, disclaimer, table of contents or blank/redacted page, it is excluded and not replaced. The count is reported.

## Definition of the page title

The single text element that names the page as a whole: usually the largest or most prominent heading that states the analysis or the takeaway. It is not:
- running furniture: project name, section tab or breadcrumb, "Preliminary draft / Confidential" legends, logos, page numbers, footers;
- a panel, chart or table heading that names only part of the page.

A page whose top heading is followed by a larger headline treats the larger one as the title (kicker above headline). If both a topic label and a takeaway line are stacked together, the block counts as one title.

## Categories (one per page)

| Code | Rule |
|---|---|
| `TOP` | Title sits above every body element and its top lies within the top 25% of the page height. A title inside a filled band or bar at the top counts here (band is noted as an attribute). Furniture above the title is allowed. |
| `TOP_LOW` | Title above every body element, but its top lies below 25% of page height. |
| `SIDE` | Title occupies a left or right column whose vertical span overlaps the body; body sits beside it, not below. |
| `BOTTOM` | Title lies below the body. |
| `INSET` | Some body content (a chart, table, KPI strip or text block, not furniture) lies above the title and some below it or beside it; includes a title inside a band at mid-page. |
| `ROTATED` | Title text is set vertically or at an angle, whatever the position. |
| `NONE` | No page-level title: only panel headings, or no heading at all. |

**Exception** = `SIDE`, `BOTTOM`, `INSET`, `ROTATED` or `NONE`. `TOP_LOW` is not an exception to the renderer's assumption (the body is still below the title), but it is reported separately because it falls partly outside the extractor's 30% search window.

Attributes recorded for every page: title-in-band (yes/no), approximate title top as a fraction of page height (to 0.01), title left edge as a fraction of width (to 0.01).

## Coding procedure

One coder (Claude), from the page image (contact sheets first, full resolution for any page that is not plainly `TOP`, and for every exception). The reader JSON's `layout` sentence is not used to code. Codes, attributes and exclusions are stored with the image id in `firm-memory-dt/tp/codes.json`. Single-coder: the report states this limitation.

## Analysis

- Exception rate with Wilson 95% CI: DT pages, corpus pages, pooled. Also per adviser (counts and Wilson CI).
- Full exception list: accession, exhibit, 1-based page position in the exhibit (DT) or image name (corpus), adviser, code, one-line description.

**Decision rule for the renderer.** If the pooled upper Wilson bound is below 5% and no adviser has two or more exceptions, the top-title assumption stands and no new layout mode is recommended. Otherwise a non-top title placement is recommended for the advisers concerned, with the exception list as its evidence.

## Extraction check

On every exception page and a matched set of `TOP` pages (for each exception, the nearest `TOP` page by position in the same exhibit, else the same adviser), run `style_extract.measure_page` and `fidelity.heading`. Hand-code on each such page the true title top (fraction of height) and the true body top and left edge (first body element; fractions).

- **Title mislocated**: the detected title top differs from the true title top by more than 0.02 of page height, or a title is detected on a `NONE` page, or none is detected where one exists.
- **Body grid mislocated**: `content_top` differs from the true body top by more than 0.03, or `margin` differs from the true body left edge by more than 0.02.

Report the failure rate on exceptions versus matched normals. If the extractor fails on exceptions, add a failing test (marked `xfail(strict=True)`) on a small fixture that reproduces the failure, and describe the fix; fix only if trivial.
