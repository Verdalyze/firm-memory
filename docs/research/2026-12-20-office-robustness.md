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
