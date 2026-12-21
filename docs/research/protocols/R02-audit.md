# R02 independent audit

Read-only follow-up to the [plan](R02.md) and [results](R02-results.md). I inspected the implementation, frozen packet, OCR rows and decisions and reviewed selected filing images. These diagnostics were chosen after scoring. No inputs, classifications or decision rules changed.

## Validity

I found no material scoring deviation. Reapplying the eligibility and salted ordering to the packet gave 1,870 eligible images and the same 176 targets. Every selected path had one nonempty OCR read. All 2,512 pooled image hashes were distinct. The 1,408 recorded decisions reproduced the published arm counts. The two thresholded rankings had no wrong present links, so the code’s target-level check for newly wrong links is unambiguous here. In another study it would miss a change from one wrong destination to another.

The input builder skips groups below four eligible images, although the protocol requires eight. This did not affect the included 22 groups. Reusing it as written on a new archive could produce groups of four through seven and fail the scoring assertions.

## Why a similar page can be dangerous

I inspected [ReNew selected company analysis, printed pages 28 and 29](https://www.sec.gov/Archives/edgar/data/1848763/000119312526398027/d136127dex99c3.htm). Removing India (29) made North America (28) the winning link. The region and CY2026E multiple changed from 13–15× to 10–12×. The low implied equity value per share changed from $13.65 to $6.70. The $6.77 low on the next row group is CY2027E. Word-pair overlap was 0.789, numeric overlap 0.444 and the mean 0.617. The next candidate scored 0.512. The lead cleared the 0.10 gate despite the changed economics.

For each of the 46 absent-original errors under combined thresholding, I converted both images to grayscale with Pillow, resized each to 512 by 384 and averaged absolute differences in 8-bit intensity using floating-point subtraction. Thirteen pairs differed by less than two levels. None matched exactly after resizing. The India pair differed by only 0.47. A small changed area can carry the decision. Image similarity alone would be a poor reason to merge records or forgive a wrong citation. Conversely, a change confined to a footer can preserve the economic analysis. Track provenance and economic equivalence separately.

## Selection risk

Six CIKs had one complete book each. False suggestions under combined thresholding occurred on 2 of 48 missing-page trials there and 44 of 128 among the remaining 16 CIKs. The corresponding numeric-only counts were 1 and 41. This is descriptive. Candidate pool size, repeated templates and book count vary together. Same-CIK risk includes both within-book and sibling-book confusion. Selection by text-layer richness excludes weak or missing transcriptions and sparse visuals. Equal issuer weighting also differs from weighting by real customer queries.

A fresh study should stratify by eligible book count and separately test mismatched region, forecast date and financial scenario. Retain near copies as negatives for exact citations. Require independent checks of the qualifiers before treating similar pages as economically interchangeable.
