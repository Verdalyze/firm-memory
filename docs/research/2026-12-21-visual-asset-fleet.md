# A fleet page exposed a sign error after rendering

The [Evercore CoolCo exhibit](https://www.sec.gov/Archives/edgar/data/1944057/000114036125040576/ny20057455x1_exc9.htm), image 4 and printed page 3, combines physical capacity, contracted revenue, financing and peer returns. This is a local reference study. The opinions are the adviser's on the date of the exhibit.

The packet covers all ten pages. The SEC HTML transcription omits almost every metric on the target page and corrupts wording in the conclusion. We preserved both the raw packet and the prior page readings, then inspected the source image for the correct wording and figures. The extraction script needs that local archive. It makes no model calls.

## What survived

- Thirteen individually movable pictures represent two vessel classes. Each uses the original hull icon, with a class and position description. Equipment characteristics can overlap and must never be summed into a third count.
- The original contract icons and issuer mark are separate pictures. The native slide keeps the heading, section order, returns comparison, source date and conclusion. The adviser mark and confidentiality label were omitted. The footer explicitly attributes the historical view. Shadows and gradient rules are simplified.
- The native clustered column chart uses an embedded spreadsheet. The legend and fleet images are independent shapes. Update them manually when changing series or fleet counts.

## A failure that the workbook audit missed

The first Excel cell and chart XML both held a negative value. LibreOffice 26.8.1.1 displayed a positive percentage and drew the column **above** zero. Switching between a parenthetical percentage, plain percentage and General format did not fix it. Neither did exposing the value axis. A separate negative input reproduced the failure. Adding an explicit false setting for `invert_if_negative` on each series restored the downward bar and the parenthetical loss in the exported PDF. This is an observed workaround for this file and renderer.

The second pass also corrected the narrative line break and provided more clearance inside the bottom callout. The verifier checks all eight spreadsheet values, category labels, printed percentages, horizontal label positions and signed rectangle heights. It infers one common axis and scale, with 0.1 point tolerance. It also checks the text of the heading, operating facts and source line, and picture counts by vessel class. Geometry thresholds are specific to this exhibit. Other renderers require their own export check.

## Reproduction

Use the local public archive, Python with python-pptx, Pillow, openpyxl, pdfplumber, pypdf and ReportLab, plus LibreOffice. Keep generated images, source readings, outputs and diagnostic variants outside version control.

```sh
d=corpus/research/studio/asset-study
mkdir -p "$d"
python scripts/reference_book.py corpus/edgar/0001140361-25-040576/ny20057455x1_exc9/exhibit.htm 4 > "$d/packet.json"
python -m scripts.visual_asset_fleet
soffice -env:UserInstallation=file:///tmp/assetfleet-$$ --headless --convert-to pdf --outdir "$d" "$d/Fleet.pptx"
python -m scripts.visual_asset_verify
python -m pytest -q scripts/visual_asset_fleet_test.py
```

The second pass through the [companion charter schedule](https://www.sec.gov/Archives/edgar/data/1944057/000114036125040576/ny20057455x1_exc3.htm) revealed that the headline duration equals the option-inclusive term in that schedule. We added a dated clarification directly below the original label distinguishing firm duration from extensions. The original slide did not make this distinction. Reproduction now also needs the local companion schedule and its archived reading.
