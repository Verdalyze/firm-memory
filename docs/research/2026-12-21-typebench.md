# Calibrating title height from an existing book

Use up to three approved content pages from the same book to estimate the ink height of the heading. For a new issuer with no samples, scale a global median by the square root of page area. The strongest result depends on access to earlier reference pages. The pure cross-issuer improvement is modest.

## Evidence and protocol

The [house transfer study](2026-12-21-house-transfer.md) supplied measured public exhibit images, normalized adviser labels, inferred roles and cached OCR. Original images, SEC HTML and text remain local. This is an open-reference measurement study. There is no generated slide or blind preference score.

We required unambiguous image order in the exhibit HTML and an ordered OCR line prefix with at least two distinct title tokens and half of the title tokens. We retained 1,294 of 1,310 previous measurements. Of the previous 357 targets, 349 remained across 79 books and 24 issuer CIKs. The broad topic filter still includes some financial projections on valuation pages.

A spot check of the worst raw errors exposed a measurement flaw. In DoubleDown Interactive, accession 0001193125-26-455784, d469729dex99c2 images 5 and 7 have matching headings. OCR sometimes included the subtitle, yielding 55 pixels for a 26-pixel title word. Within each word box we now threshold grayscale halfway between the tenth and ninetieth percentiles, then take the contiguous row band with the most ink, ignoring rows below 5% of peak ink. The median band height across words divided by page height gives the target. This changes 193 of 349 estimates by over 0.01 percentage points relative to the original study. Inspecting the remaining largest differences showed visually similar titles in several cases. Descenders, short words and OCR box edges can still move the estimate. Native point size, weight, tracking and font family remain unmeasured.

Errors below are mean absolute percentage points of page height, averaged within issuer and then equally across issuers. Negative differences favor the candidate. Intervals resample paired issuer errors 10,000 times with seed 57. They reflect variation in evaluated issuers conditional on the fitted archive. Shared advisers, near-duplicate revisions, exploratory tuning and overlapping training pools limit generalization.

## Cross-issuer prediction

Exclude the entire target CIK from references. Compute medians within each issuer, then across issuers. For area normalization divide measured pixel height by the square root of page area before aggregation and undo that scaling on the target. Width normalization uses page width instead. Aspect filtering permits relative ratio differences below 2.5%. Adviser and aspect falls back to aspect, then global.

| Rule on 349 targets | Error | Issuer wins vs global | 95% interval for difference |
| --- | ---: | ---: | ---: |
| Global | 0.453 | | |
| Width | 0.422 | 14 | −0.151 to +0.098 |
| Square root of area | 0.371 | 15 | −0.147 to −0.012 |
| Adviser | 0.473 | 6 | −0.112 to +0.177 |
| Aspect | 0.389 | 15 | −0.156 to +0.032 |
| Adviser and aspect | 0.384 | 15 | −0.168 to +0.033 |

## Calibration with local examples

For 296 targets in 71 books and 23 issuers we had earlier measured pages in the same book with the same adviser. Their order follows the HTML. Only the earlier pages supply calibration. Book order does not establish when pages were authored.

| Rule on those 296 targets | Error | Issuer wins vs global | 95% interval for difference |
| --- | ---: | ---: | ---: |
| Global | 0.472 | | |
| First available | 0.108 | 21 | −0.514 to −0.238 |
| Immediately preceding available | 0.095 | 22 | −0.516 to −0.255 |
| Median of first one to three | 0.077 | 23 | −0.536 to −0.274 |
| Median of all earlier | 0.073 | 23 | −0.541 to −0.279 |

Across all 349 targets, first-three calibration with area fallback for the remaining 53 achieved 0.145 versus 0.453 globally, winning on 22 of 24 issuers. The paired interval was −0.438 to −0.191. A cross-issuer test alone cannot claim this gain.

- Excluding every earlier page with the same normalized title still gave 0.112 versus 0.500 on 283 supported targets.
- Holding out the entire book and taking the median across other same-issuer, same-adviser book medians gave 0.107 versus 0.541 on 291 targets across 11 issuers. Other books may contain later drafts of the same page. Keep this separate from prospective testing.
- With raw OCR heights, first-three calibration still improved 0.707 to 0.334. A separate attempt to scale all words containing lowercase descenders by 0.8 gave 0.438 to 0.136 on its own measurement scale. The adjusted rule won on only 18 issuers. We dropped this correction. These variants redefine the measurement and cannot establish true point-size accuracy.

## Reproduction

Prepare the local cache using the house transfer study. Run from the project root with NumPy and Pillow. Each run writes local predictions to the same ignored house-transfer/typebench.json file. The last run preserves the primary measurement. Pillow reported a large image warning on the local archive. Keep its image size safeguards enabled.

```sh
python -m pytest -q scripts/typebench_test.py
python -m scripts.typebench --raw
python -m scripts.typebench --caps
python -m scripts.typebench
```

## Applying a local PowerPoint sample

Use `firm-memory landscape examples/landscape.csv --title-size-from /private/sample.pptx --title 'Operating comparison' --out calibrated.pptx` with a trusted reference. The flag is independent of `--style-from`, which supplies color. The size reader considers the first three visible slides with regular title placeholders in presentation order and skips centered cover headings. A single explicit sample works. With multiple samples, at least two must agree within one point. Text runs need an explicit uniform size within each heading. The median scales by the square root of the new-to-old area ratio, rounded to half points. The CLI rejects sizes below 17 points or titles that would require shrinking to fit.

The empirical study measures visible ink. This implementation transfers native point size, a separate engineering approximation. Fonts, weight, auto-fit, line spacing and inherited styles can change visible geometry. In a convenience check of 89 local research PowerPoints only five provided readable sizes under this strict rule. The files include related reconstructions and offer little evidence about typical firm templates. Test an approved sample before adoption.

The Personalis SEC packet, image 21, supplied the comparison. Its source is an image. We used the prior editable reconstruction as the local size sample. At 24 points the replay matched the earlier 920-pixel raster byte for byte. We inspected a deliberate 22-point variant and then reinstated the bank's heading wording at 24 points. The reference remains a narrower page with a different typeface, color and scope. Independent table and logo checks passed on the final output. All samples remain under the ignored corpus.
