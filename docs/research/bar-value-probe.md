# Which multiple belongs to each bar?

Exploratory open-reference study, 22 December 2026. **Keep the source image, panel, category and series with each value.** All 12 printed multiples on the [Evercore CoolCo reference, image 29](https://www.sec.gov/Archives/edgar/data/1944057/000114036125040576/ny20057455x1_exc8.htm) were readable from pixels. A geometry check passed an earlier version of the entire upper panel despite four changed values.

## What was missing from the draft

Image 29 is printed page 22. The [export audit](export-check.md) repaired an unrelated table collision. The archived Wave L EV-COMPS real.jpg is byte-identical to this reference. Comparing its spec.json with the original, four multiples retained their company and period, both estimates for Capital and Flex. All four CoolCo EV multiples and the entire Price / NAV panel were absent in those roles. The draft's 7.5x was an applied range endpoint. Counting that token as a match for CoolCo consensus would hide a missing comparison.

| Group from left | TEV / EBITDA 2025E | TEV / EBITDA 2026E | Price / NAV, for reference only |
|---|---:|---:|---:|
| CoolCo management, unaffected | 7.8x | 9.0x | 0.51x, charter free broker NAV, unaffected |
| CoolCo consensus, unaffected | 7.5x | 8.2x | 0.60x, consensus, unaffected |
| Capital Clean Energy Carriers | 10.5x | 9.2x | 0.91x |
| Flex LNG | 10.7x | 10.3x | 1.04x |

The first lower bar has its own broker basis. The upper management case represents company and special committee cases through 2026. The source specifies FactSet as of 26 September 2025 and excludes Dynagas for lack of research coverage. Image 28 profiles four companies including Dynagas, with a different company order. Image 30 charts NTM multiples over time. Its labels cannot fill in missing forward years. Both neighboring originals returned zero candidate bars.

## Read the labels and test transfer

Find dense blue connected components, separating dark and light shades and removing thin lines. Sort by common baseline then horizontal position. Each rectangle supplies the center and top for a local Tesseract crop enlarged sixfold. No numeric label comes from a transcript, reference key or bar height. I read the logos, cases, period keys, units and notes visually. The program associates a printed multiple with a bar rectangle. It cannot identify the company by itself.

| Original image | Exact first crop | After fallback | Adjacent swaps flagged |
|---|---:|---:|---:|
| CoolCo exhibit 8, image 29 | 11/12 | 12/12 | 10/10 |
| [Utz, Citi image 18](https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxxv.htm) | 11/16 | 16/16 | 7/13 |
| [CoolCo exhibit 4, image 32](https://www.sec.gov/Archives/edgar/data/1944057/000114036125040576/ny20057455x1_exc4.htm) | 11/12 | 12/12 | 10/10 |
| [CoolCo exhibit 2, image 9](https://www.sec.gov/Archives/edgar/data/1944057/000114036125040576/ny20057455x1_exc2.htm) | 8/9 | 9/9 | 7/7 |

All six images processed twice with identical output. Exact includes decimal places and the x. Both columns use the final width cap. Initially the cap at 16% of image width missed all three wider NAV bars in exhibit 2, leaving five correct first reads from six detections. Raising it to 20% found all nine. The earlier books are related controls. Citi is one other issuer, also used during tuning. Narrow multicolor bars in an inspected Accelerant example fall outside this detector's width and color assumptions. No independent accuracy claim.

The CoolCo 8.2x label floats above the first window. Citi's benchmark rules and superscripts interfere with several reads, including a lost decimal in 9.6x. After testing hand-positioned windows for diagnosis, the scored crops all came from detected rectangles. Color removal and hard thresholding damaged visible digits. Narrower crops clipped longer NAV values. The retained fallback searches up to 4.2% of image width above the bar, takes the longest run of text-like rows and tries with and without padding. It accepts a single distinct decimal multiple across those attempts and the original read with trailing periods removed. Conflicts remain unresolved. A well-formed wrong first read bypasses this fallback.

## What the checks miss

Within each row estimate pixels per unit by the median height-to-value ratio. Flag any residual over four pixels. All eight original rows passed. Swap each adjacent distinct pair of extracted labels in turn, keeping the bars unchanged. Six small Citi swaps escaped. The test assumes comparable heights from a common zero and cannot verify the legend, title, footnotes or denominator.

The earlier preliminary exhibit 4 looks almost identical. Replacing the current upper labels with that entire earlier row passed. Replacing the entire NAV row triggered a warning. Replacing one changed value at a time flagged zero of four upper substitutions and two of four lower substitutions. Require an exact exhibit and image match before using this as a transcription aid. A shifted business definition can leave identical geometry.

## Replay

Run `uv run --offline --no-project --with pillow,numpy,scipy python scripts/bar_value_probe.py` from the checkout with the public local EDGAR archive and English Tesseract. Tested with Python 3.13.14, Pillow 13.0.0, NumPy 2.5.5, SciPy 1.18.1 and Tesseract 5.5.2. The script pins the ordered originals, prints each rectangle and both reads, and checks the ordered result against a digest from a separate visual transcription. No external model, fresh slide generation, preference vote or renderer change.

Method search on 22 December 2026 used “bar chart image data extraction bar labels OCR matching geometry ReVision ChartOCR bar chart connected component”. Selected [ReVision, UIST 2011, pp. 5–6](https://vis.stanford.edu/files/2011-ReVision-UIST.pdf#page=5) for rectangular components, fill and baseline grouping. This trial uses direct label OCR and reserves heights for checking. Learned chart reconstruction and axis-based estimation were outside scope.
