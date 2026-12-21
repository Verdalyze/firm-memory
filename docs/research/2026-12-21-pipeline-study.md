# Forian pipeline coverage

This open-reference redesign uses the December 18, 2025 [Houlihan Lokey preliminary book](https://www.sec.gov/Archives/edgar/data/1829280/000114036126018703/ny20069883x4_exc2.htm) for Forian, printed and image page 9. The generator had all 48 images and their local OCR, in filing order. Images 16 and 15 appear out of numeric order. The packet follows the filing. The standard text parser failed on this image-only exhibit. The cover and page 9 are dated differently. The pipeline snapshot is December 10.

The automated read omitted the decimal in the target and dropped the committed count. The original image, the two target components and the count total resolve both issues. The weighted 2026 rows add to $4.9m and the displayed total is $5.0m. Independent rounding to tenths could explain this difference. We retain the reported total and disclose the discrepancy.

The original funnel gives most visual weight to the $44.7m of unweighted contract value across all periods. Our question concerns only 2026. The redesign places weighted revenue, the gap, the target and gross revenue on one scale. $5.0m divided by $8.5m yields 59% coverage. Meeting the target from existing opportunities requires $8.5m divided by $12.7m, or 67% of gross revenue against a current implied 39%. These ratios use revenue, independent of deal count. This test assumes no timing changes or new pipeline. Verbal commitments are possible at the last stage.

The first layout obscured which contract column was weighted. The revised version groups and labels both sets separately, restores approximate target shares and spells out the revenue denominator. It keeps the reference heading and shortens stage descriptions. The slide uses editable shapes and manual text in PowerPoint. The bars have no workbook links. We checked the LibreOffice rendering beside the original. Numeric token review found no omissions. Added values are the gap, coverage and conversion ratios, displayed row sum and rounding difference. Mutations simulating the missing decimal, a changed total and a dropped count failed reconciliation. This is a case study without a preference score.

For local reproduction, use scripts/atlas_ocr.swift in accurate mode on all source images to create ocr.jsonl in corpus/research/studio/pipeline. Inspect and transcribe page 9 into reviewed.txt with four heading lines, four stage rows, the total and the original note and target paragraphs. The last five fields on each stage and total row are weighted and gross contract amounts, count, weighted and gross annual revenue. Keep currency symbols and use a tilde for approximate values. Save process_pipeline.packet() as packet.json in that same directory. Run scripts/process_pipeline.py with python-pptx, export Coverage.pptx as Coverage.pdf via LibreOffice and run scripts/process_pipeline_review.py with ReportLab, pypdf and pypdfium2. Keep evidence and outputs local.

## Reuse the structure with an existing spreadsheet

The installed `pipeline` command creates a single editable PowerPoint directly from reviewed stage data. It works offline with the Python standard library. Use a new destination each time.

```sh
uv run firm-memory pipeline examples/pipeline.csv --out pipeline.pptx \
  --title 'New business pipeline' --period 2026E --units 'USD millions' \
  --target 7.5 --source 'Illustrative sales ledger as of 30 June'
uv run firm-memory check-visuals pipeline.pptx --slide 1 --require funnel_steps=4
```

Use three to six unique stage names, in process order. Each opportunity belongs to exactly one stage. Exclude bookings from the open pipeline. Supply the remaining target for the stated period. Use amounts in the same unit, plain decimals up to three places, and UTF-8 comma-delimited data. Contract columns cover the full contract. Revenue columns cover the stated period. Weighted values cannot exceed gross. Add an optional final Total row when the original displays independently rounded amounts. Counts must agree exactly. Other differences must fit a half-unit allowance per printed value and are disclosed on the slide. The program cannot recover underlying probabilities or check for duplicate deals in an aggregate export.

The main scale compares weighted revenue, remaining gap and gross revenue with a target marker. The funnel follows stage order even if amounts rise at a later stage. The annual revenue pairs use a common scale. Regenerate the slide when data changes. These are native shapes without a linked workbook. Use a generic or approved title, source and optional note because command arguments can remain in shell history.

The Forian replay reproduced the reported 59% coverage, 67% required conversion and 39% implied conversion. The first draft attached the rounding warning to the wrong metric. The corrected output names weighted revenue. Regression cases include surplus, exactly on target, insufficient gross pipeline and inconsistent counts. This workflow has been exercised on one real pipeline and synthetic cases. It still needs a second independent transaction before adopting it as a general benchmark.

### How much must the early pipeline deliver?

Add `--full-from Proposal` to the example command to assume that Proposal and Final terms convert in full. The slide shows how much earlier stages must supply, their required share of gross revenue and their weighted baseline. Use a stage name from the CSV after the first row. The calculation uses stage revenue rows, independent of any aggregate rounding difference. This scenario holds opportunities and timing fixed. It is a condition for reaching the target under the stated assumptions, not a forecast.

In the Forian replay, `--full-from Proposed` leaves $3.6 million of the $8.5 million target to come from Active and Qualify. That is 46% of $7.8 million of gross revenue, twice the $1.8 million weighted amount. This differs from the $3.5 million gap to the reported weighted total. Those measures answer different questions.
