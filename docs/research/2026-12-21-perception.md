# Detecting local slide defects under JPEG noise

## Protocol set before scoring

Use the 35 set R filed pages for calibration and keep all 30 set A pages from eight other deals for a single evaluation. Normalize to 960 px width and nearest 16 px height. At each JPEG quality (75, 90 and 97), compare an unmodified re-encoding with three identically encoded defects. Fix one deterministic body location per page near the median horizontal-plus-vertical contrast among nonblank interior 64 × 16 patches. Shift this patch by one pixel horizontally, overlay its darker content three pixels lower, or shift only the central 16 × 16 region one pixel vertically. Use neighboring pixels at boundaries. These are synthetic local raster defects. Test equal-sized images of the same content only.

Compare page-average absolute luminance error, pixelmatch at thresholds 0.1 and 0.2, mean and worst 8 × 8 block structural dissimilarity, and maximum local 16 × 16 RMS luminance error. Also count changed pixels in the worst 16 × 16 pixelmatch 0.2 tile. Calibrate each cutoff to the maximum R control score. Predict a defect strictly above that threshold. Ensemble by majority of three local detectors. Use no defect examples to choose cutoffs. Report both overall sensitivity and false alarms on A, by defect and by compression level, equal-weighting deals. Check detection and localization of the strongest RMS tile separately. Compare the default zero-tolerance pixelmatch rule as a reference.

## Methods and implementation references

Network access stalled. I inspected the installed open-source packages offline. The links identify upstream code.

- [pixelmatch 7.2.0](https://github.com/mapbox/pixelmatch/tree/v7.2.0) supplied both actual pixel comparisons, using its default antialias filtering and a transparent difference mask for tile counts. [Its implementation](https://github.com/mapbox/pixelmatch/blob/v7.2.0/index.js) applies a perceptual color difference threshold before counting changed pixels.
- [Playwright screenshot comparison](https://github.com/microsoft/playwright/blob/main/packages/utils/comparators.ts) inspired the separate pixel threshold and total mismatch budget. The local 1.62.1 bundle uses 0.2 and zero allowed mismatches by default in the comparator. Here we applied those settings with standalone pixelmatch, without running Playwright.
- The [Playwright image statistics implementation](https://github.com/microsoft/playwright/blob/main/packages/utils/image_tools/stats.ts) supplied the structural similarity formula. Our simplified block version uses grayscale, nonoverlapping uniform tiles, population moments, 8-bit range and constants 2.55² and 7.65². It does not implement the entire Playwright SSIM/CIE94 comparison pipeline.

## Results on withheld deals

**Use the highest local RMS error to direct a reviewer to the affected region.** At 960 px wide, the maximum control error from calibration was 10.1913 luminance levels. The strongest 16 × 16 tile intersected the manipulated patch in all 238 detections. Intersection is a coarse localization check. It does not establish that the correct object was identified.

The 780 comparisons comprise 420 calibration and 360 held-out comparisons. Each page contributes three JPEG controls and nine attempted defects. No accession or identical file hash crossed splits. Percentages average within deal first, so they differ from raw counts.

| Method | Attempted defects detected | JPEG controls flagged |
|---|---:|---:|
| Page mean absolute error | 0% | 0% |
| Page pixelmatch ratio, 0.1 | 0% | 0% |
| Page pixelmatch ratio, 0.2 | 0% | 0% |
| Page mean structural loss | 0% | 0% |
| Worst tile pixelmatch count, 0.2 | 60.7% | 0% |
| Worst tile structural loss | 78.6% | 0% |
| Worst tile RMS | 86.6% | 0% |
| Majority of three tile methods | 78.6% | 0% |
| Any pixelmatch mismatch, 0.2 | 88.9% | 16.0% |

The local RMS rule flagged 238/270 attempts and 0/90 controls. Any pixelmatch mismatch flagged 244/270 and 14/90. The maximum-control threshold for global scores is conservative. The results do not rule out other cutoffs or direct comparisons with lossless output.

| Local RMS | JPEG 75 | JPEG 90 | JPEG 97 | Combined |
|---|---:|---:|---:|---:|
| All attempts | 87.3% | 86.3% | 86.3% | 86.6% |
| Horizontal shift | 87.1% | 84.0% | 84.0% | 85.0% |
| Dark overlay | 100% | 100% | 100% | 100% |
| Small vertical shift | 74.8% | 74.8% | 74.8% | 74.8% |

**Post hoc check.** A small crop can be blank or a horizontal rule can move along itself. For 24 attempts no pixel changed by more than 15 luminance levels before compression. Requiring at least one such pixel leaves 246 cases. Local RMS flagged 238 of them (97.2% equal-deal sensitivity). This is an observability check, not a human visibility threshold. The preregistered denominator remains 270.

## Limits and use

The eight held-out deals produced 66.7–100% sensitivity per deal. Multiple compression levels share the same underlying patch. Zero observed control failures cannot guarantee a zero future rate. Compression is the only permitted nuisance here. The benchmark does not cover font rasterization, exports across platforms, color-only drift, valid text replacement, or actual PowerPoint clipping. It also cannot judge whether a reference layout is attractive. Use before and after renders of identical content, or isolate fixed regions before measuring. Test cross-renderer controls before making this a release gate.

Run `~/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python scripts/research_perception.py` from the repository root. Dependencies were NumPy 2.3.5, Pillow 13.0.0 and Node with pixelmatch 7.2.0. Set `SLIDE_NODE_ROOT` to a different directory containing `bin/node` and `node_modules/pixelmatch` if needed. Local JSON results under `corpus/research/perception/` include coordinates, thresholds, raw scores and flags. Test images stay in memory.
