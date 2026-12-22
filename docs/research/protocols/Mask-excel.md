# Excel masking and style retention

Exploratory, local only. There were no standalone workbooks in the local corpus and no PowerPoint files in the EDGAR archive to check for embedded workbooks. This exercise uses the repository demo model from each of three synthetic matters, two versions apiece. All three follow the same template. The result does not establish accuracy on real client files. No workbook left the machine, no model ran and no production default changed.

Run `.venv/bin/python -m scripts.mask_excel_study` and see `corpus/research/masking/excel/study.json`. Repeat checks with `.venv/bin/python -m pytest -q tests/test_mask_excel_study.py tests/test_word_excel.py` (14 passed).

## Which formatting survives?

Each version has three multiples. Reviewers add a literal x suffix to a one-decimal format. The production reader and differ preserve the exact transition once per workbook pair, yielding three edits. The current standard retains one generic rule about changing formats and zero text exemplars. This loses the requested suffix even before any text masking. The Excel reader captures number formats but has no analogous representation of fonts, colors or row spacing.

| Diagnostic | Cells in the correct class out of 18 |
| --- | ---: |
| Local exact lookup of known formats | 18 |
| Text masking followed by the same raw-code lookup | 0 |
| Text masking followed by a lookup with masked keys | 18 |

The zero reflects a vocabulary mismatch. Masking preserves the distinction between the two codes here. The adapted dictionary must reject collisions and remains untested on more complicated formats. Neither masking comparison is an existing workbook-sanitization feature. Production derives rules locally and masks selected text and comments later.

## Which strings survive?

A separate in-memory parser probe marks one demo sheet very hidden, marks a row and column hidden, and adds a formula cache, a defined name, a custom format literal and a threaded comment. These are synthetic part-level tests, including an isolated hidden sheet, outside Excel's UI. The nine markers comprise the sheet, row, column, cached string, formula-only uppercase spelling, format literal, defined name and two comment tokens.

* Seven markers reach the local reader. The formula-only spelling and defined name stay out. Hidden status does not prevent extraction.
* Applying the text masker to sheet text, format strings and comments keeps six lowercase markers. This deliberately overbroad input tests a proposed shortcut.
* In a local simulation of the optional comment prompt using the production anonymiser, prompt builder and leak check, one unlisted lowercase comment token survives with zero flags. The listed company disappears. Neither raw cells nor raw number formats are included in that prompt. The default local path never sends it.
* A count-only projection over an exact dictionary retains zero of nine strings. Unrecognized formats collapse to an other bucket. This does not protect against inference from counts, nor does it establish that hidden rows belong in the profile.

For a design-only workflow, test a local vocabulary of approved format transitions on held-out workbooks. Exclude comments and literals from any transmitted profile, preserve visibility metadata to filter hidden content before counting, and measure format coverage separately from privacy. A count alone cannot express the direction of a reviewer edit.

The optional comment simulation above preserves the pre-6b5e7b6 baseline. The revised CLI sends only known categories and counts. The spreadsheet study uses the old prompt builder directly for comparison. See the sibling Word and PowerPoint reports for intercepted CLI tests.
