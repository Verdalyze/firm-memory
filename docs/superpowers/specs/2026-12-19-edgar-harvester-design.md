# Step 1: EDGAR harvester and slide reader

## Why
The benchmark pack and the public benchmark both need real, recent banker board books. SEC EDGAR is the one clean bulk source: about 25 deals a year, filed as one JPG per slide (see ADR 0004).

## Goals
- `harvest`: find every 2025–26 Schedule 13E-3 filing with board-book exhibits (EX-99.(C)), and download each exhibit and its slide images. Record provenance for each one: company, CIK, accession number, filing date, exhibit type, URL, `source: official`, download time.
- `read`: turn each slide image into structured JSON:
  - title, and whether it is an action title
  - slide type and chart types
  - full text, a layout description, footnotes
  - the adviser bank, if visible
- Both commands are idempotent: re-running skips work already done. Both can be limited (`--deals N`) so a sample comes first.

## Non-goals
- Learning rules from slides. That is step 3.
- Reducto, and any parser other than the one below.
- Any other source than EDGAR.

## Anti-goals
- Slide images or extracted text committed to git. `corpus/` stays ignored, because the decks are the banks' copyright.
- Exceeding the SEC's fair-access rules.

## Approaches
- **Chosen: headless Claude Code (`claude -p --model haiku`) reading each image.** It runs on the user's existing subscription, so no API key is needed. One pass extracts the fields that steps 2–3 need. Tested: about 8 seconds and about $0.01 of usage per slide.
- Reducto API: more precise text and coordinates, but it needs a paid key and returns no slide semantics. It can be added later if layout precision turns out to matter.
- Local OCR (Docling or Tesseract): free, but weak on charts and on what a slide means.

## Design
- Python package `firm_memory`, managed with uv, CLI `firm-memory harvest|read`. Standard library HTTP; no new dependency for scraping.
- EDGAR path: quarterly `full-index/{year}/QTR{n}/form.idx` → `SC 13E3` and `SC 13E3/A` rows → filing `-index.htm` → exhibit rows whose type matches `(c)` → exhibit HTML → `<img src>` JPGs.
- HTTP requests are limited to 8 per second, under the SEC's limit of 10. The User-Agent defaults to a generic project identity (`firm-memory-research admin@example.com`), which can be overridden with `SEC_USER_AGENT`. No personal contact is ever hardcoded.
- Layout: `corpus/edgar/manifest.jsonl` (one line per exhibit) and `corpus/edgar/<accession>/<exhibit>/{exhibit.htm, imgNNN.jpg, imgNNN.json}`.
- Exhibits with no images (fairness-opinion letters) are recorded in the manifest and skipped by `read`.
- `read` runs 4 slides in parallel. Output that is not valid JSON, or is missing a field, is retried once and then logged as failed.
- Tests: parsing `form.idx`, filing-index and exhibit HTML (small saved fixtures), and validating the reader's output against the schema. Network calls and `claude` calls are not exercised in unit tests.

## Left to the builder
Exact module split, retry and backoff details, CLI flag names beyond `--deals` and `--years`.
