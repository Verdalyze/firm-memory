# Visual selection for deal exhibits

The figures below describe the first build. See the [expanded atlas and retrieval experiments](2026-12-21-atlas-expansion.md) for the current library and replay steps.

The offline atlas links a reader's question to visual forms, minimum inputs and review checks. Build it from the existing public archive in the repository root.

```sh
python3 scripts/business_examples.py
python3 scripts/research_visual_census.py
python3 scripts/visual_atlas.py
open 'corpus/research/atlas/Visual Atlas.html'
```

The HTML needs its neighboring local archive. Keep both outside Git and client systems. It loads images locally and links to public SEC exhibits. The manifest image number counts files and can differ from the printed slide number.

## How to use it

* **Reviewed examples** covers [22 inspected pages](2026-12-21-business-visuals.md). Try the first five before adding an arrow. Distinguish a dependency, a contingency, simultaneous events, an observed change and a sequence of steps.
* **Exhibit library** searches 1,668 distinct images after suppressing common untagged dividers and boilerplate. Filter by subject, visual and companion. Try DCF with sensitivity analysis and an ordinary table. Click the image to enlarge it. Left and right keys step through matches.
* **Visual guide** describes 42 visual choices. A valuation range needs method endpoints. A box plot needs quartiles and a stated whisker convention. Only the former had explicit tags in this archive. Inspect the image before trusting a tag. The Python helper `choose('Change', {'start', 'movements', 'end'})` screens for required fields. Review the values, signs and reconciliation independently.
* **Usage by question** compares issuer and page weights for [13 subjects](2026-12-21-visual-census.md). The separate census retains 834 subject-labeled pages. Its family rules and sorted-path deduplication differ from the browser's more granular search and manifest order. Search counts are for discovery.

Of the 1,668 pages, 1,342 matched at least one rule and 516 matched multiple rules. Multiple labels can describe a single graphic. Tag patterns matched 41 of the 42 guide entries. The box plot is a proposal. The [20-image audit](2026-12-21-visual-census.md) found that two of six sensitivity labels described other layouts than a two-input grid. The guide therefore treats sensitivity as a question and asks the analyst to select the appropriate form.

## Independent operating exhibit

A separate generator received two annual forecast series, fiscal years, units, source identity and a question about the change in growth. It saw no slide examples. The source was the standalone forecast in the Select Medical proxy, accession 0001104659-26-043531, page 69. The company was familiar to the wider project. This is a single authoring pilot with no reference score.

The first draft put revenue and margin contributions on two adjacent waterfalls with the same scale and detailed annual forecasts below. Review added an unchanged-margin scenario and annual incremental margins. Each bridge values revenue growth at the opening margin and assigns the interaction to margin change at closing revenue. The intervals span four and five years, so the bars measure total dollar changes. Compound rates allow comparison of annual growth. Incremental margin is the change in adjusted EBITDA divided by the change in revenue. It describes the forecast and cannot identify the underlying operating cause.

For the next reader test, randomize table alone versus table with paired bridges. Ask for the year of the slowdown, size and sign of the margin contribution, and the constant-margin outcome. Record time and errors separately. Keep source data, headline and typography fixed. Replicate on unfamiliar issuers before applying the result to a whole book.
