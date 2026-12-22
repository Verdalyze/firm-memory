# Project Kestrel design study

Exploratory open-reference revision, December 22, 2026. Kestrel remains a fictional acquisition. The original had no target deck. The revision deliberately used public pages as design examples. The model is common to both builds. The layouts, commentary and degree of detail changed together. No causal attribution or blind preference test follows from this comparison.

## Evidence

[Project Bruce](https://www.sec.gov/Archives/edgar/data/1846510/000114036125035726/ny20055352x2_ex16-cii.htm), filing 0001140361-25-035726, images 1, 2, 6, 7, 9 and 14 inform the cover, offer, forecast, approvals, valuation intervals and sensitivity matrix. Project Cherry Tree filing 0001104659-26-120740 exhibit tm2628180d1_ex99-cvii images 17 and 7 inform the DCF and calendar. The [photograph by Chris Hunter](https://unsplash.com/photos/p4rXu0MnPT4) replaces the bank's artwork. The fictional wordmark avoids attributing this transaction to a real adviser.

| Diagnostic | Original | Revision |
|---|---:|---:|
| Median top of title ink, px at width 1200 | 71 | 117 |
| Median dark title band height, px | 28 | 24 |
| Pairs of 19 body pages repeating exhibit geometry at 80% intersection over union | 13 | 2 |
| Same measure at 70% / 90% | 23 / 6 | 3 / 1 |
| Pages with native tables | 18 | 17 |
| Native charts | 11 | 13 |

The nine sampled Bruce pages have median top 116 and dark band height 24. The longest dark band in a fixed window approximates text position, and short titles can give a narrower band. Exhibit geometry ignores annotations and shapes such as the valuation intervals. The comparison book pairs by page number. The original p16 equity bridge now sits on p15. Page 16 uses editable shapes aligned to the returns table. It does not automatically rescale on a PowerPoint cell edit.

Review caught a ring offset, a doughnut legend export problem, missing tax detail in the DCF and excessive space in the calendar. The final version marks the proposed meetings as hypothetical. Inspected LibreOffice PDF exports, including both comparisons. Desktop PowerPoint behavior remains unverified.

## Reproduction

In a private build directory under corpus/research/kestrel-v2, copy scripts/kestrel*.mjs, link the runtime node_modules and save the credited Unsplash photo as facade.jpg. Use the installed presentation skill and its runtime variables SKILL_DIR, RUNTIME_NODE_MODULES and RUNTIME_PYTHON. With a fresh sibling final directory, run FINAL=Kestrel-Board node kestrel_studio.mjs. The original uses kestrel.mjs with the same model and export modules. Set FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf for the local headless soffice PDF conversion. Run python -m scripts.kestrel_compare from the checkout with Pillow, pypdf, ReportLab and Poppler available. Compare PPTX paths with python -m scripts.kestrel_design_audit. The outputs are local and ignored.
