# Check a deck after export

Both `firm-memory deck` routes automatically write `preflight.json` in the new output folder after writing the final PDF. The native route checks the source PowerPoint as well. The report has SHA-256 digests of the delivered bytes. Any edit or new conversion requires a new check. Timing in `timing.json` covers generation and export.

Run the same checks on a finished file from any authoring tool. Use local files from a trusted source. Install Poppler for the PDF checks. The command reads PDF text and draws low-resolution pages locally. It reads Office archives statically. It sends no data to a model, makes no network request, opens no external links and runs no formulas.

```sh
firm-memory preflight review.pdf --pptx review.pptx --pages 20 --font 'Helvetica Neue'
firm-memory preflight review.pdf --strict > review-check.json
```

`--pages` counts visible pages. Repeat `--font` for each required family. The standalone command prints JSON on standard output, including when a check fails. The Python API is `firm_memory.preflight.preflight(pdf, pptx=None, *, pages=None, fonts=())`. The deck builder returns the report path under `preflight` and its outcome under `status`.

| Outcome | How to handle it |
|---|---|
| `failed` | Inspect the affected file and page, correct the issue and export again. Both commands exit with status 1. The deck files remain available for diagnosis. |
| `review` | Resolve the named uncertainties. Examples include a manual data label, an inconclusive font match or a raster slide. Standalone `--strict` returns 1 on these items too. |
| `clear` | No issues surfaced in the named checks. The analyst still owns accuracy, rights and release. |

## Reading the report

The report uses counts, issue codes and positions. Store it with the private files. No source passages, workbook cells, paths, font names or external tool diagnostics are copied into it. Indexes into the explicit `--font` list start at zero. Pages, charts, series and points start at one. PDF checks and slide text comparisons use PDF page order. An issue containing a `chart` key uses the original PowerPoint slide number, which can differ if slides are hidden. Chart numbers count visible instances across the presentation.

- `page_count`, `slide_count`, `blank_page`, `text_overflow` and `text_overlap` flag export problems. An invisible text layer can coexist with a blank page. A dense cluster of conflicting labels is an error. Isolated overlaps and possible overprinting merit review. Rasterization is a uniform-pixel screen at 256 pixels on the long edge. Full-page photos, concealed words on an otherwise visible page, off-screen objects and axis labels rendered as paths can evade these checks.
- `partial_text_overlap` asks for a visual check when adjacent word boxes share at least 40% of their smaller width and 50% of their smaller height. Stronger overlaps on the same page take precedence. Only pairs at 65% height or more can form an error cluster. Superscripts, concealed layers and watermarks can all trigger alerts. `text_controls` records forbidden control bytes in extracted text. The check substitutes spaces in memory and continues on the rest of the document.
- `missing_font` means a required document-wide family was absent. `substituted_font` flags an inferred family absent from the PDF. It can be an intentional substitute. Inference covers explicit Latin runs in visible shapes and tables. Theme fonts, boldness, local substitutions and glyph shaping need visual review.
- `text_difference` counts expected word and numeric tokens missing from a page after normalization. A sign, unit, period or a duplicated value can matter. Extraction may split tracked words or merge fragments. Matching token counts cannot rule out a swapped label or prove that a number belongs to a given period. Text in master pages, charts and notes is outside this comparison. A raster-only PDF from the HTML route raises `no_native_text`.
- For a PowerPoint run of 4–48 uppercase Latin letters with explicit spacing of at least one point, a PDF may report the word as separate characters. Accept an entire run only in the original order, on one baseline with matching height and every gap within 0.25 pt of the declared spacing. The letters count once. Other split text still needs review.
- `charts` is the number of visible chart instances found. `checked` counts instances whose supported series fields could be compared to their embedded workbook, including cases with mismatches. Check the issues on every chart. A category, series, value, X, Y or linked label mismatch is an error. Formula cells, external sources, unsupported ranges, custom text, uncommon chart structures and mixed charts require review. Shapes, free-standing annotations and rendered chart pixels are not validated against the workbook.
- `implicit_label_defaults` marks chart series with point overrides and incomplete series settings for value, category and series name. In LibreOffice this can print labels across every point even when plot defaults are off. Set all three switches on the series according to the intended design. Reopen the file in the target application. This review item does not change how many chart sources were checked.
- `nonfinite_chart_point` blocks export approval when a native chart contains a literal or cached number such as NaN or infinity. A reader can display it as zero even without a workbook. The issue locates the first affected point per numeric series field when the index is readable. If the source is genuinely blank, leave the cell empty, omit its cached point without renumbering later observations and request gaps in the chart. Confirm the output visually. Intentional sparse ranges still require review.
- `scatter_series_lengths` flags mixed-length scatter series when the first series is shorter than another or blank handling is omitted or forces zeros. Compare the printed points and line endpoints with the source. This risk can exist with intact workbooks and caches. Keep missing observations empty. Never pad observations with invented values.
- `chart_label_difference` counts missing tokens in explicit rich-text chart data labels after accounting for native slide text. It uses PDF page order. Hyphenation, symbol substitution or a hidden annotation can also trigger it. The same tokens elsewhere on the page can hide a missing label. Automatic point values, other chart text, placement and the shape of a line require their own checks. See the [export experiment](research/scatter-export.md).
- A missing tool, exceeded geometry budget or unreadable field leaves an explicit review item. `changed_input` indicates that the bytes differed at the end of the check. Keep the original pair until any mismatch is resolved.

Preflight cannot judge the investment thesis, verify the source of a number, tell whether a visual answers a decision, or certify confidentiality. Compare against the actual source and inspect the rendered exhibits at reading size. For a benchmark also use the [reference book workflow](reference-book.md).
