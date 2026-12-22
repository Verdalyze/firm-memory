# When a complete SEC packet has only the heading

Exploratory audit, 22 December 2026. A filing can have the expected number of text layers and an intact hash for each image while a chart, table or timeline has no usable numbers in the text. This is a planning risk before the typography or composition stage.

## Discovery and warning

The [export study](export-check.md) found a table collision on Evercore's CoolCo comparison. The [original](https://www.sec.gov/Archives/edgar/data/1944057/000114036125040576/ny20057455x1_exc8.htm) has two charts with 12 labeled multiples on image 29, printed page 22. The SEC text contains only the 40-character continuation heading. The companion proxy extract includes four peer EBITDA multiples. The same 7.8x appearing elsewhere in a different transaction is not a match. A title, year or multiple alone does not establish identity.

For each mapped image compare the number of distinct digit strings in the original text and local OCR. Render grayscale at 1440 pixels high, run Tesseract PSM 11 and keep words at confidence 65 or higher. Remove thousands separators inside numbers. If OCR recognizes at least eight different numbers and the archive contains fewer than half as many, request image review. Below eight, abstain. This heuristic ignores differences in labels, signs, precision, repetitions and dates. Equal counts do not certify coverage.

The complete 37-image book produced 14 alerts (5, 14, 17, 18 and 26–35), 14 pages above the OCR floor without an alert and nine below it. Inspected the book as a contact sheet and image 29 at original size. The 14 OCR numbers on image 29 included dates and other digits. They were not 14 usable multiples. Keep the filing's original text untouched and verify the chart itself. The alert never inserts an inferred value.

On the [earlier 229-image sample](body-scale-probe.md), 45 images lacked a usable full-book packet. Of 66 readable financial pages two triggered. Of 118 readable context pages six triggered and 28 fell below the OCR floor. The two studies overlap. Selected development examples, with no estimates of population sensitivity. An initial expression split thousands into separate values and flagged one extra page. Counting comma-separated thousands as one is the reported method. The first exploratory filename glob also hit a sibling exhibit. The fixed run selects by full directory.

## Local use

With Pillow and Tesseract installed, make the [reference packet](../reference-book.md) and run python scripts/reference_density.py IMAGE_FOLDER PACKET.json. The target hashes are checked first. The command returns page identifiers and counts only. For the archived replay run python scripts/reference_density_probe.py from the root. The replay uses cached public page OCR. No new external data transmission, no private files, and no change to frozen packets.
