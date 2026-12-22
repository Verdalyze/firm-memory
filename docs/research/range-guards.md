# What if the interval is really a line or several broker estimates?

Exploratory public study, 22 December 2026. Reused the [Priority and Utz mappings](prism-marks.md) and added the [J.P. Morgan IHS Towers analysis](https://www.sec.gov/Archives/edgar/data/1876183/000110465926063825/tm2611054d2_ex99-c3.htm), image 5, printed page 4. The three complete packets and images are local. I inspected IHS first and recorded the vertical intervals and the broker points separately. Transposing the raster gives three bars and one natural negative. Orientation, row centers and bounds are supplied. This measures endpoint extraction on a known grid. No autonomous layout recognition, numerical price inference, new deck or blind score.

## What went wrong

The previous rule uses a saturation centerline if every other track has a saturation candidate, otherwise gray-inclusive projection. Turning just one Priority interval gray defeated that shortcut on all ten centered queries at both resolutions. On IHS it read the stack of broker point estimates as a fourth range. Sampling halfway between rows to find recurring guides also failed. All Utz midpoint scans fell on horizontal dividers and flagged the entire panel. This veto removed all fourteen good bars at both scales. In Priority the thin marker support was insufficient to veto the two false ranges on the empty thumbnail.

## Follow-up comparisons

Switch to a local saturation candidate with gray projection as fallback. Rejecting candidates with under 70% foreground across the whole strip corrected the centered Priority false hits but lost ten real bars after a six-pixel upward shift at full size. Ignoring guide masks wider than a quarter of a panel recovered Utz without fixing that shift. The last attempt asks for at least 85% foreground in any contiguous 60% of the strip, plus a minimum length of 12 original pixels. Foreground means mean RGB below 220. This adaptation followed inspection of the failures. No tuning on an independent sample.

| Centered case | Prior intact | Prior erased false hits | Final intact | Final erased false hits | Final single grayscale hits |
|---|---:|---:|---:|---:|---:|
| Priority, 10 ranges | 10 / 10 | 0 / 2 | 10 / 10 | 0 / 0 | 10 / 9 |
| Utz, 14 ranges | 14 / 14 | 0 / 0 | 14 / 14 | 0 / 0 | 14 / 14 |
| IHS, 3 ranges | 2 / 3 | 2 / 2 | 2 / 3 | 0 / 0 | 3 / 2 |

Each pair reports full and half size on the same source. Success requires both edges within three original pixels. Erasure turns keyed pixels including two extra pixels on either side white, possibly removing portions of crossing lines. Single grayscale replaces the query interval with its RGB mean and leaves the neighbors unchanged. The natural IHS broker negative was misread by the prior rule at both centered scales and rejected by the final rule at both. The final rule still hallucinates a range on those points at half size after a six-pixel positive shift. The full-size trading multiples start was four pixels early. The Priority thumbnail keeps all ten original bars at both offsets but single grayscale drops to five after a six-pixel negative shift. The width floor also rejects genuine short ranges. Keep this diagnostic experimental and preserve a distinct point-estimate class.

## Reproduction

Run twice from the repository root. The two final runs matched. The output lists intact hits, false detections with every range erased, single grayscale hits, and broker false detections. Each route has a two-digit suffix. First digit 0 is no filter, 1 recurring guide veto, 2 whole-strip support, 3 whole-strip support with sparse guide veto, 4 contiguous support. Second digit 1 applies the length floor. Compare neighbors-00 and local-41 for the table.

```sh
uv run --offline --no-project --with pillow python -m scripts.range_guards
PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/test_range_guards.py
```
