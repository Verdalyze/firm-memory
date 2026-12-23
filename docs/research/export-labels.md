# When one point label prints hundreds

23 December 2026. Exploratory diagnostic and transfer checks. Tested locally with LibreOffice and Poppler 26.11.0. No change to the scoring of historical runs.

## Check the saved file as well as the source

On an independently authored battery acquisition example, a chart with a single override per series printed unwanted labels across the plot. A failing and corrected export isolate four series on two pages. The plot explicitly suppressed automatic display in both versions. The failing series left display unspecified. Setting only `showVal` to false still produced too many words. Setting `showVal`, `showCatName` and `showSerName` to false on the series restored all six reference rasters.

A reverse experiment on the corrected file removed the series switches. Counts are words in the exported page, including the surrounding text. The unchanged combination chart is a negative control.

| Page and plot | Corrected | Removed | Value switch alone | Three switches |
|---|---:|---:|---:|---:|
| 3 combination control | 144 | 144 | 144 | 144 |
| 4 line | 290 | 601 | 346 | 290 |
| 7 columns | 154 | 238 | 176 | 154 |
| 8 line | 196 | 3,106 | 360 | 196 |
| 10 scatter | 184 | 976 | 415 | 184 |
| 11 combination | 226 | 316 | 243 | 226 |

The new [preflight check](../preflight.md) asks for review on missing switches, keeps intentional automatic settings and counts comparable sources separately. The failing file now identifies the four affected series and the two severe PDF pages. The corrected delivery has neither issue. Custom text, two mixed charts and five literal scatter series names still require review. This test covered one authoring family and one renderer. Recheck in PowerPoint and on a second, independently authored file before assuming application parity.

## Box contact and visible ink

One subsequent pair of curve names intersected well below the existing height threshold. A visual review now triggers when the shared width covers 40% of the smaller word and height reaches 50% of the shorter word. Keep the 65% height requirement and the previous cluster rule for errors. In the older render the additional check identified just the affected page. It cleared after moving the labels. The report suppresses duplicate partial warnings on pages with a stronger alert.

- In 31 digest-matched issuer books from the [bank](protocols/V06-banks.csv) and [industrial](protocols/V06-industrial.csv) panels there were 1,182 pages and 1,167 with usable geometry. The other 15 remain unverified. Related quarters repeat templates. The new threshold expanded alerts from 28 to 36. None of the eight incremental pages showed definite ink collision. Seven looked clean and one had closely spaced numbers with a visible gap.
- In 20 synthetic charts an image-only model reviewer marked 10 positives, seven clean and three unclear before seeing the key. The original boxes detected 3/10 and flagged 0/7 clean. The new review threshold detected 8/10 and flagged 4/7 clean plus one unclear. Narrow intersections and touching endpoints still escaped. Intended and visible labels disagreed in two cases.
- Eight further fixtures included three sets of identical word coordinates. One visibly collided, another had an invisible layer and the last had a white knockout. A geometry-only rule cannot tell them apart.
- A large diagonal watermark in one real book produced 39 severe page alerts. Removing all diagonal text also suppresses substantive headings. Even a low-opacity filter downgraded four genuine faint headings in a separate challenge. Keep the evidence visible to the reviewer and do not give watermarks a general exemption.
- Two additional public books contained XML-forbidden control characters in the Poppler word stream. A counted, in-memory replacement now recovers all 26 and 10 pages for inspection and retains a review flag. Complete geometry and text availability are separate questions.

These deliberately difficult images and original reference books cannot estimate the precision of an analyst's production queue. The next target is blind review of incremental alerts on a separate native export family. Keep the source and rendered tests independent.

## Replay

Run `python -m pytest -q tests/test_render_check.py tests/test_preflight.py tests/test_chart_integrity.py`. On retained files run `firm-memory preflight export.pdf --pptx source.pptx` against each pair. Replay with the original viewer and private fonts. Local investigation receipts, SHA-256 prefixes in order of their use, are `f36e240dcd14` for the eight label exports, `7586ee8a474e` for the issuer ledger, `16b9d9f2bb6e` for the synthetic challenge, `477e82615c60` for the watermark probe and `67ba461a950d` for the independent before/after run.
