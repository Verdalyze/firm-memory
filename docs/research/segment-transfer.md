# Segment mix and contribution to growth

Exploratory open-reference study, 22 December 2026. The [January Barclays book](https://www.sec.gov/Archives/edgar/data/1653558/000121390026114469/ea030984401ex99-c2.htm) was available throughout. The local 33-page packet preserves text and images. Printed pages 20 and 21 correspond to images 26 and 27. The related February book repeats the schedule and contributes no independent observation.

## Reading the two pages together

The first output page follows printed page 21. Smaller rings leave room for aligned mix, margin and growth figures below each period. All three use the same segment order. Blank rates stay blank. The pro forma column remains separate. The heading follows the source. The adviser mark is omitted on this independent adaptation. The [independent audit](segment-audit.md) documents three conflicting shares, which are flagged on the page.

The second output page uses printed page 20 to explain why a growing earnings segment matters. Treasury adds $106m out of $144m in segment EBITDA growth between 2023A and 2027E. Higher corporate costs absorb $46m and a $1m rounding residual brings reported growth to $99m. The bridge uses editable shapes. The $217m contribution divided by $366m explains the 59% label. Using the $267m net amount instead would understate Treasury by about $59m. The six period schedule shows how each subtotal ties to the reported figure. These are management forecasts as presented in January.

## Export experiment

Changing the hole from 52% to 72% produced byte-identical first-page PNGs on the first LibreOffice export despite different native chart XML. A PDF-only staging file adds a background-colored circle at the measured plot center. Native PowerPoint files retain their editable charts without the compensation. A direct LibreOffice export of those files may reproduce the original problem. PowerPoint desktop rendering is unverified.

In the corrected PDFs, the wider hole reduced colored area by 35.4% across 18 rings. Measured at three pixels per PDF point, each 104-unit square centered on a ring counted pixels with blue above 100 and RGB spread above 60. The individual reductions ranged from 35.3% to 35.6%. This measures ink in one layout, with no preference ratings.

Both PDF exports matched all 136 matrix numbers at their intended locations within four layout units on each axis. The check compared PDF words with the generation inputs, including 18 totals, 54 shares, 36 margins and 28 growth figures. No word-box intersections above five square points appeared on either page. The independent workbook audit covers mix and totals. Growth and margin transcriptions still require independent review. Workbook edits do not automatically update the separate text labels or the bridge.

## Local replay

Use the existing packet and local public images for the audit. Write to a fresh folder. Repeat at 52 for the control. The optional overlay is calibrated for the local Impress version and should be remeasured if the renderer changes.

```sh
export PYTHONPATH=src:.
out=$(mktemp -d)
mkdir "$out/stage"
uv run --no-project --with python-pptx --with openpyxl python -m scripts.segment_transfer "$out/Priority.pptx" 72
.venv/bin/python scripts/segment_audit.py "$out/Priority.pptx"
uv run --no-project --with python-pptx --with openpyxl python -m scripts.segment_transfer "$out/stage/Priority.pptx" 72 --impress
soffice -env:UserInstallation=file://"$out/profile" --headless --convert-to pdf --outdir "$out" "$out/stage/Priority.pptx"
```

The layout lookup exposes only general guidance through R15. No deal figures, images or client information enter its response. This study used manual source readings. It supplies no blind generation score.
