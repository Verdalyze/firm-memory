# How large is the text on a deal page?

Exploratory comparison, 22 December 2026. Open-reference measurements of an existing revision. No new generation, private votes, blind scores or release decision.

## Findings

The revised Seam financial pages had **59% taller body words** than the financial sample and **18% taller title words**. The middle band also contained roughly half as many recognized tokens. The large mismatch in body scale warrants testing tighter financial exhibits first. A blanket 37% reduction in type would be risky given the differences in page shape, content and intended reading conditions.

Each height is a percentage of full page height. Each cell shows the median and number of contributing pages in parentheses. These are visible OCR boxes, not PowerPoint point sizes. The last column counts qualifying tokens in the central band per page, including pages below the minimum for size estimation.

| Sample | Title | Body | Numerical body | Footer region | Tokens |
|---|---:|---:|---:|---:|---:|
| Financial, 20 issuers | 3.02 (81) | 1.15 (85) | 1.15 (84) | 0.97 (72) | 138 |
| Deal context, 24 issuers | 3.25 (136) | 1.41 (142) | 1.29 (101) | 1.04 (98) | 169 |
| Seam financial subset | 3.56 (8) | 1.82 (8) | 1.81 (8) | 1.18 (8) | 72 |
| Seam all substantive | 3.54 (28) | 1.81 (28) | 1.74 (22) | 1.18 (28) | 80 |

Differences use unrounded values. Seam financial includes pages 5, 17, 23–28, selected by topic. Its charts, sensitivities and bridges make this a looser match than a table-only comparison. No claim that increased density causes human preference or reveals authorship.

## Checks that changed the interpretation

- **Match the title itself.** All top-band text yielded 2.64% for financial pages. Requiring words present in the archived title gave 3.02%. Subtitles and running labels can inflate the apparent title mismatch.
- **Match page shape.** At width/height ≥1.75, body height was 1.67% across 27 measurable pages from five issuers, versus 1.81% on Seam. Only five of the 29 eligible widescreen pages were financial and 23 were from one issuer. A narrower 4:3 page and a 16:9 page should not inherit the same target without testing.
- **Check resolution and OCR.** Restricting to original images at least 720 pixels tall yielded body heights of 1.18% on 63 financial pages and 1.39% on 94 context pages. Raising confidence from 65 to 85 preserved both overall body medians and shifted the widescreen estimate to 1.60%. OCR can miss small type entirely. The token counts exclude short words and single-digit values, and are not counts of facts.
- **Check function.** Visual inspection of the archived Bumble Goldman Sachs/Morgan Stanley next steps pages g123773g07q07 and g123773g59p59 showed three large bullets on one and two small bullets on another. The former measured 3.82% body height, the latter lacked 12 qualifying tokens. Citi transaction terms g75151ex16cxxvp4g1 measured 1.46% with 277 qualifying tokens. Seam page 24 measured 1.81% with 72 tokens. Preserving sparse process pages can be appropriate.
- **Check firm coverage.** The exact Morgan Stanley tag alone returned 15 pages but just two issuers (body 1.15%). This cannot define a stable firm preference. Eight public pages in the broader sample have no bank tag.
- **Check visual role.** Bottom-band text includes credit lines and logos as well as notes. It misses notes placed higher on the page. Use this as a footer-region proxy. No automatic footnote shrinking follows from it.

## Reproduction

Use the preserved EDGAR images and annotations under corpus/edgar, with source URLs and filing IDs in the local manifest. Of 234 selected annotations across the exact topic labels in the script, removing byte-identical images left 229 from 25 distinct CIKs. The financial group contains forecasts, projections and financial summaries. The context group contains transaction, industry, executive, situation and market overviews, timelines and next steps. Existing tags may contain errors. All 229 original images and Seam pages 3–30 were processed. One 10,200-pixel-high source triggered a Pillow image-size warning and decoded normally.

Run from the repo root with Poppler, Pillow, Python 3.12 and Tesseract 5.5.2. Use a fresh cache when changing OCR versions or settings.

```sh
mkdir -p corpus/research/body-scale
pdftoppm -scale-to-y 1440 -scale-to-x -1 -png corpus/research/seam/second-output/Project-Seam-Revised.pdf corpus/research/body-scale/seam
python scripts/body_scale_probe.py
```

Use grayscale at height 1,440 and sparse OCR mode 11. Keep word boxes with three letters or two digits, height 0.35–7% and confidence ≥65. Match at least two title tokens in the first 14% of the page. Body spans 20–85% and requires 12 tokens. Numerical body requires eight tokens with two digits and fewer than three letters. The final 10% requires five alphabetic tokens. Take the median within each page, then within each issuer, then across issuers. Repeated content across books can persist after deduplication. This is a local descriptive audit with no external research or statistical significance claim.

For the next controlled comparison, hold evidence fixed and change only body scale and row pitch separately and together. Choose same-aspect references by function. Require a reader to retrieve a value and its unit at realistic zoom before recording preference. Shrinking text without changing the space allocated to it can leave even larger visible gaps.
