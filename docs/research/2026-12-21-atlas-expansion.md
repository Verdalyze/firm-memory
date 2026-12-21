# How to find a second example from another company

Open the local Visual Atlas. Select **Exhibit library** to scan thumbnails. Choose a page, scroll below the image and click another company's thumbnail to compare. The initial matches use wording and geometry. **Match layout only** helps when you want a similar composition for another subject. Compare the axis placement, legend, source notes and heading before adopting the arrangement.

## Coverage

| Measure | First build | Expanded |
|---|---:|---:|
| Byte-distinct pages | 1,668 | 7,599 |
| Visually reviewed examples | 22 | 113 |
| Pages with automated visual matches | 1,342 | 2,097 |
| Pages with multiple automated matches | 516 | 529 |

The old index required annotations. It also omitted some covers, disclaimers and section dividers. The new index exposes 6,951 images from public deal exhibits and **648 investor-day pages** in their own collection. The total includes ancillary pages, standalone graphics and different versions of the same design. Deduplication removes byte-identical images. The 113 reviewed examples span 41 filing identifiers or investor-day companies. They illustrate design choices and analytical risks. Selection favors diversity.

The 12 investor presentations come from [JPMorganChase](https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/events/2025/jpmc-2025-investor-day/full-presentation.pdf), [Bank of America](https://investor.bankofamerica.com/events-and-presentations/investor-day), [Citi](https://www.citigroup.com/global/investors/events-and-presentations/investor-day-2026) and [Goldman Sachs](https://www.goldmansachs.com/investor-relations/investor-day-2023). The usage tab retains its [original deal census](2026-12-21-visual-census.md). New labels and investor-day pages are excluded from those rates.

Search text covers 7,584 pages. After deduplication there are 5,317 HTML, 1,630 local OCR and 637 PDF text layers. Opening text and original labels suggest a subject on 2,219 pages. Search full text when subject and visual filters miss a page. Always check the original because text layers can contain stale labels and reading-order errors.

## Retrieval experiment

For each of 1,342 pages with mapped original tags, rank the other labeled pages, excluding the same filing company. A hit means at least one shared visual label. Geometry uses the ink and color distribution across the page. Words use 1,800 frequent terms weighted by inverse document frequency. No chart tags enter these features. The vocabulary and geometry center use the whole library. We tried several settings on this archive, so this is an exploratory comparison.

| Weight on words | First result hit | At least one hit in first five |
|---|---:|---:|
| 0% | 22.3% | 48.4% |
| 25% | 35.0% | 58.8% |
| 50% | 45.4% | 69.3% |
| 75% | 55.5% | 79.4% |
| 85% | 56.5% | 79.8% |
| 100% | 53.7% | 77.3% |
| 85% with at most two per company | 56.5% | **82.1%** |

Capping repeats within the first 40 candidates increased mean distinct companies in the first five from 2.94 to 3.60. The browser applies the cap to both modes and shows up to nine results. It searches a larger and less labeled pool than this test. High agreement on common tags does not establish close typography or analytical equivalence. For a future test, have reviewers judge usefulness on previously unseen companies and distinguish similar content from similar composition.

## What we dropped

* Merging OCR modes reduced token agreement. Keep [accurate OCR](2026-12-21-atlas-ocr.md) for pages without filing text.
* The blend of shape and layout lost bar detections. Use shapes alone for bars. Use both for time series and let words recover additional series.
* The [table classifier](2026-12-21-atlas-pixels.md) returned plausible but incorrect peer and operating pages on visual inspection. Its proposed table tags stay out of the atlas.
* Equal weighting in retrieval gave weaker visual matches than words alone. Geometry gets a smaller weight in the default and a dedicated mode for composition.

## Replay

Keep the public EDGAR corpus and generated outputs local. Follow the linked OCR and pixel notes for their environments and commands. Investor import uses Pillow and pypdfium2 and downloads public source files only when missing. The neighbor build uses Pillow and NumPy. Run from the repository root.

```sh
python scripts/atlas_investor.py
# Run the OCR, pixel and fusion stages linked above before computing neighbors.
python -m scripts.atlas_neighbors
python scripts/visual_atlas.py
open 'corpus/research/atlas/Visual Atlas.html'
```

The last build command also works offline without optional enrichment files. It imports original reviewed commentary directly and skips missing source pages. Keep the HTML alongside the archive and the thumbnails.
