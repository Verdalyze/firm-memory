# Layout and judge audit, 21 December 2026

Registered before computing the following measures. The owner and developer saw examples of overlap and repeated dark bands on the first GPT batch. Treat that batch as discovery. The replication uses existing archived HTML, without new model calls. Several earlier color studies used the same archive, so this is a retrospective test.

Data: the first GPT set R HTML run and the two complete v3b runs per set from C2 and R1-C2 (suffixes 011552, 020614, 041114, 050511). Exclude interrupted runs, copies and perturbations. Report each separately. The archive has 130 renders of 65 tasks across 20 deals, not 130 independent tasks. Do not pool models or score the redesigned demonstration as a blind candidate.

- H26. At least 10% of generated slides have a layout warning in each archive run. At original viewport, flag a nonblank text line extending more than 2 CSS pixels beyond the page or two different text nodes whose line rectangles overlap by at least 4 px on both axes and 25% of the smaller rectangle. Exclude SVG text from this detector because transformed text bounds are unreliable. This is a screening test. Inspect flagged and unflagged examples before interpreting. Report cropping and intersections separately.
- H27. Generated slides repeat dark header bands more often than filed slides. On the paired JPEGs, a band is at least three consecutive rows in the top 40% of a 200 × 150 normalized image where at least 70% of pixels have grayscale below 125. Prediction is a difference of at least 20 percentage points, with the lower 95% deal bootstrap bound above zero in both archive sets. Average repeats per task then tasks per deal, equal deal weights, 5,000 draws, seed 0. This measures a visual convention, not authorship. Both pack and prompt may induce it.
- H28. GPT first-pass flaw judgments flag fewer than 80% of H26 warnings as occlusion or overflow. Report the full cross-tabulation, no sensitivity claim without human labels. Also report same-task pair decisions that disagree when order reverses. As the second pass completes compare repeat judgments on identical images. Keep these diagnostics separate from H25's route comparison.

Next controlled test: vary only the header treatment on the same HTML, holding chart geometry, text, color elsewhere and typography fixed. Use blinded human preference with left/right order randomized by deal. Compare to a distinct intervention adding source-backed analytic context. A repeated motif alone cannot explain whether users prefer the alternatives.

## H29, repair selection before measuring any repairs

The first GPT screen raised 17 warnings in 35 pages. Some archive pages have no measurable HTML text outside SVG. Exclude these from H26 and H29 and report coverage. Compare three compact layouts (tighter vertical table padding, tighter note spacing, both) against the unchanged original. Test on every measurable page. Select an alternative only when it eliminates a warning, retains measured text, and creates no new conflict. Compare single techniques and selecting the least invasive passing variant. Secondary exploratory endpoint only. This is a layout feasibility test, not evidence of pixel fidelity or human preference. Content inside SVG and non-text boundaries still require review.

## Results

Run scripts/layout_audit.py with Pillow and Chrome. Measurements are local in corpus/bench/layout-audit.json. None of the 165 HTML inputs used script tags.

| Run | Measured / total | Intersections | Crop | Generated vs filed bands |
| --- | ---: | ---: | ---: | ---: |
| GPT R | 35/35 | 17 | 1 | 34 vs 3 |
| C2 first | 21/30 | 0 | 0 | 22 vs 6 |
| C2 second | 19/30 | 1 | 0 | 22 vs 6 |
| R first | 24/35 | 1 | 0 | 31 vs 3 |
| R second | 22/35 | 0 | 0 | 27 vs 3 |

The crop also had intersections. H26 failed in every archive run. The 44 unmeasured pages prevent an estimate for all archived pages. A thumbnail check of the first four flagged GPT footers showed text printed over other text or a dark heading in each. The first unflagged GPT footer was clear. The archive's R warning was visible in the footer. The other archive warning involved a marker higher on the page and needs review. No estimate of detector accuracy follows from these checks.

H27 held in both archive sets. Equal-deal excess in percentage points was 53.6 [27.1, 79.2] for C2 (8 deals), 75.0 [62.5, 86.1] for R (12), and 88.9 [75.0, 100] for GPT R (12). Repeated dark bands are a measurable departure from the input documents. The same R references recur across studies.

H28 failed. Of 35 GPT pages, both methods flagged 17, only the judge flagged 3, only geometry flagged 0 and neither flagged 15. Pair verdicts differed on reversal in 4/35. The first pass is complete. Repeat stability remains open.

H29 cleared 13 of 17 GPT warnings with padding alone, 3 with notes alone and 13 with both. The union also cleared 13. After inspecting the four remaining cases, all had fixed cell heights. Exploratory modes 4 and 5 removed fixed cell heights alone (1/17) or with padding reduction (17/17). The combined variant also cleared one of the two archive warnings. Keep the original when clear. Test progressively tighter spacing only on conflicts. The check preserves character counts and at least the original line count. It cannot certify visual spacing, chart labels or background contrast. These were sandboxed layout trials. The benchmark candidates remain untouched.
