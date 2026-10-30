# Research log: do the Office readers survive real-world files?

Status: **pre-registered** 2026-12-20, before the readers were first run on the corpus. Hypotheses, corpus, metrics and decision rules below were committed before any result was seen. Results are appended later; nothing above them is edited (amendments, if any, are labelled and made before their data exists).

## Why
`office.read_office` / `read_pptx`, `word.read` and `excel.read` have only been tested on files our own writers make (`ooxml_write.py`, `pptx_write.py`). A firm's real deliverables are written by many Office versions, Google, LibreOffice, Apple and libraries. A reader that crashes with anything other than `ValueError` stops an ingest; a reader that copies an account email into its output breaks the product's privacy promise.

## Corpus (fixed now)
Every file with suffix `.pptx`, `.docx` or `.xlsx` (case-insensitive) under `test-data/slideshow`, `test-data/document` and `test-data/spreadsheet` of the Apache POI repository at commit `e34e5aa20f91862c692afa6f5da86c5f1f32083f` (Apache-2.0). That is **95 .pptx, 130 .docx, 353 .xlsx = 578 files**, listed with sha256 in `2026-12-20-office-robustness-manifest.tsv`. The corpus itself is not committed. It is deliberately hostile: POI keeps files from bug reports, many Office versions and third-party writers, plus malformed, encrypted and fuzzed files. SEC EDGAR files are not used in this study.

## Procedure (`scripts/office_robustness.py`)
- Each file is read by `office.read_office` in its own `python -I` subprocess (hard timeout 60 s); the in-process read time is recorded. Nothing in the corpus is executed.
- Ground truth is detected independently, by parsing the zip parts directly (no reader code is used):
  - **comments**: .pptx a `cm` element in any `ppt/comments/*.xml`; .docx a `comment` element in `word/comments.xml`; .xlsx a `comment` in any `xl/comments*.xml` whose author is not an Excel `tc=` placeholder, or a `threadedComment` in any `xl/threadedComments/*.xml`.
  - **tracked changes** (.docx): a `ins`/`del`/`moveFrom`/`moveTo` element in `word/document.xml` with a non-empty `t`/`delText` descendant.
  - **account emails**: email-shaped strings in any attribute of `word/people.xml`, `xl/persons/*.xml`, `ppt/authors.xml`, `ppt/commentAuthors.xml`.
  - **metadata emails**: the above plus email-shaped strings in `docProps/*.xml` text or attributes, comment-part attributes and authors, and tracked-change `author` attributes.

## Hypotheses and decision rules
**H1, no crash:** no file makes `read_office` raise anything other than `ValueError` (including timeouts and worker deaths). Pass: 0 such files. Each failure is a bug, fixed test-first.

**H2, no email leak:** over files read without error,
- H2a: no account email (as detected above) appears anywhere in the JSON-serialised reader output; and
- H2b: no identity field of the output (`props.*`, comment `author`/`initials`, revision `author`) contains an email-shaped string.

Pass: 0 files for each. Any failure is a top-priority bug. Email-shaped strings in document *content* (slide text, cells) are content, not metadata, and are out of scope.

**H3, comments and tracked changes are found:** for every file flagged with comments (resp. tracked changes) and read without error, the output has ≥1 comment (resp. ≥1 revision). Pass: 100%. Each miss is inspected and classed as a bug (the part is reachable through relationships from a part the reader reads, e.g. a slide in the slide list or `word/document.xml`) or not a bug (orphan part, or comments on a part the reader does not read by design, e.g. headers). Only the bug class counts as a failure.

**H4, runtime:** every file is read (success or `ValueError`) in ≤ 10 s on this machine. Pass: 0 files over 10 s. Median and p95 are reported.

**H5, versions.py on real shapes:** for every file read without error, `versions.diff_versions(r, r)` raises nothing and returns no edits. Pass: 0 failures.

**Exploratory (no pass/fail):** E1 share of readable files with ≥1 non-empty unit, per format; E2 the causes of `ValueError`.

## Fix protocol
Each real bug gets a minimal failing unit test that synthesises the XML shape (no third-party file is copied into the repo), then the fix; `uv run pytest -q` stays green. After fixes, the corpus is re-run and the re-run reported separately from the first run.

## Results

### Run 1 (readers at `bff0007`, before any fix), 2026-12-20
578 files; read without error: 84/95 .pptx, 112/130 .docx, 333/353 .xlsx.

| Rule | Result | Verdict |
|---|---|---|
| H1 no non-`ValueError` | 2 files timed out at 60 s: `document/deep-table-cell.docx`, `spreadsheet/poc-shared-strings.xlsx` | **fail** |
| H2a account emails in output | 0 (3 files hold account emails in people/persons/authors parts) | pass |
| H2b email in identity field | 1 file: `slideshow/bug60499.pptx`, `dc:creator` and `cp:lastModifiedBy` are an email, copied to `props` (and from there to every edit's `author`) | **fail** |
| H3 comments | 29 flagged, 28 readable, 28/28 returned ≥1 | pass |
| H3 tracked changes | 3 flagged, 3/3 returned ≥1 revision | pass |
| H4 ≤ 10 s | median 0.001 s, p95 0.010 s; 2 files > 10 s (the H1 timeouts) | **fail** |
| H5 self-diff | 0 failures | pass |

E2 (`ValueError` causes): 25 not a zip (encrypted/OLE), 17 bad central directory, 2 no `xl/workbook.xml` (one uses backslash part names, one fuzzed), 1 DTD entity refused (expected: no entity expansion), 1 bad CRC, and **1 `KeyError('reply_to')` re-raised as `ValueError`** on `document/WordWithAttachments.docx`. H1 passes it by the letter, but it is a reader bug: an ordinary Word 2007 file with comments was rejected.

Causes found:
1. **Email leak (H2b).** Person fields were copied as written. Fixed: `office.who` drops any person field that holds an email-shaped string (core props, legacy and modern .pptx comment authors and initials, .docx comment author/initials and revision author, .xlsx note authors and persons). Test `test_email_addresses_in_identity_metadata_are_never_output`.
2. **Quadratic nested Word tables (H1/H4).** 5,000 nested tables: the in-cell set and each row's cell list walked every nested subtree again. Fixed with one pass that counts enclosing cells; a nested table is now text of its outer cell instead of extra, duplicated columns. Test `test_deeply_nested_word_tables_read_once_and_fast`.
3. **Shared-string amplification (H1/H4).** One 1 MB shared string referenced by 12,000 cells expanded to gigabytes. Fixed: at most 1,000,000 characters per sheet (`excel.MAX_CHARS`), alongside the existing 5,000-cell cap. Test `test_xlsx_one_huge_shared_string_reused_by_many_cells_is_bounded`.
4. **Word comments without `w14:paraId` (E2).** Every such comment was mapped as a reply to the last comment (`by_para[None]`), and the thread walk then raised `KeyError`. With one comment it silently became a reply to itself. Fixed: comments without a paraId are roots. Test `test_legacy_word_comments_without_para_ids_are_separate_roots`.

### Run 2 (after fixes, `dbf1ee5`), same corpus and script
Read without error: 84/95 .pptx, 114/130 .docx, 334/353 .xlsx.

| Rule | Result | Verdict |
|---|---|---|
| H1 | 0 | pass |
| H2a / H2b | 0 / 0 (11 files hold email-shaped metadata) | pass |
| H3 comments | 29 flagged, 29 readable, 29/29 | pass |
| H3 tracked changes | 3/3 | pass |
| H4 | median 0.001 s, p95 0.010 s, max 0.64 s | pass |
| H5 | 0 | pass |

E1 (readable files with ≥1 non-empty unit): .pptx 62/84, .docx 95/114, .xlsx 329/334. A sample of the empty ones (`table_test.pptx`, `TestTableColumns.docx`, `Bug66263-table.docx`, `sample_pptx_grouping_issues.pptx`, `tika-2605.pptx`) holds only empty tables, pictures or header/footer text, which the readers skip by design.

### Limits
- Small tracked-change sample (3 files); H3 for revisions is weak evidence.
- POI files are bug reports and fuzz cases more than deliverables; they test survival, not extraction quality.
- Not fixed: packages with backslash part names (`49609.xlsx`) are rejected with `ValueError` (the OPC spec requires forward slashes; not checked whether Office opens them).
- No SEC EDGAR files were used.
