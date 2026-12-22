# What survives masking in PowerPoint?

Exploratory local comparison, 22 December 2026. The twelve one-page files are editable reconstructions of public deals. The bank originals are filing images. These are twelve examples of our own authoring techniques, with shared code and no independent sample of firm templates.

Run `PYTHONPATH=src python -m scripts.mask_slide_style` with lxml, LibreOffice and Poppler. The fixed case list is in the script. Output is in `corpus/research/masking/slide-style.json`. Keep the original reference unmodified. Render a fresh copy and a variant with the same LibreOffice installation and profile. The variant applies the existing text anonymiser independently to each slide text node. It is an experimental intervention. It leaves metadata, notes, images, embedded workbooks and chart parts untouched, and can miss names split across runs. Never distribute that variant as a sanitized file.

| Case | Complete text runs, direct only | Including paragraph defaults | Nonblank runs | PDF lines, original to masked |
|---|---:|---:|---:|---:|
| Oak | 0 | 53 | 53 | 53 to 53 |
| Contribution | 0 | 46 | 46 | 117 to 118 |
| Synergies | 0 | 30 | 30 | 34 to 35 |
| History | 58 | 61 | 63 | 139 to 130 |
| Plan | 70 | 73 | 75 | 109 to 110 |
| Guess | 0 | 0 | 7 | 16 to 16 |
| Bowhead | 4 | 4 | 16 | 33 to 33 |
| Process | 2 | 2 | 19 | 72 to 68 |
| IHS | 14 | 14 | 14 | 126 to 127 |
| Select Medical | 0 | 73 | 73 | 73 to 73 |
| Golden | 0 | 0 | 4 | 109 to 109 |
| Surgery | 27 | 27 | 49 | 80 to 82 |

Completeness requires a typeface, size, bold state and color, including theme references. Removing paragraph defaults in a third copy simulates the previous reader. Coverage rises from 175 to 383 of 449 nonblank text-shape runs. Golden has most content in table cells, outside this run measurement. No master or theme resolution was tested.

Masking changed 762 of 882 nonempty slide text nodes. All twelve paired profiles matched on ordered text-run style fields, 821 shape types and bounding boxes, chart types and table dimensions. This checks the metadata reader. Seven pairs changed their Poppler line counts. Text grouping can change in Poppler itself, so this is a warning about visual comparisons, not a count of overflow errors. Measure typography locally on intact originals. Avoid learning line breaks from placeholder renders.

See [PowerPoint privacy](Mask-pptx-boundary.md), [Word](Mask-word.md) and [Excel](Mask-excel.md) for separate synthetic controls. Passing these checks does not certify production privacy or validate matching client taste on unseen material.
