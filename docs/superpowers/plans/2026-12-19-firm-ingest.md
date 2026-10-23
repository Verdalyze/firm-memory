# Firm Ingestion Implementation Plan

**Goal:** turn a local folder of a firm's .pptx deliverables into graded edits and review comments, locally, with no network.
**Spec (binding):** `docs/superpowers/specs/2026-12-19-firm-ingest-design.md`. Glossary: `GLOSSARY.md` (Deliverable, Version, Edit, Review comment, Matter, Edit grade).
**Tech:** Python ≥3.12, standard library only (`zipfile`, `xml.etree.ElementTree`, `difflib`), pytest, uv.

## Global Constraints
- `dependencies = []` stays empty. No personal contact anywhere.
- Modules `office.py`, `versions.py`, `grade.py`, `ingest.py` must not import `socket`, `urllib`, `http`, `subprocess`, `requests`, or `firm_memory.llm` / `harvest` (except `harvest.atomic_write`, which only writes files).
- Tests never use real firm files; fixtures are built in code by `tests/pptxfix.py`.
- Run tests with `uv run pytest -q`. Commits end with a blank line then `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Data shapes (shared)
- **Slide** (from `read_pptx`): `{"index": int (1-based), "title": str, "runs": [{"text", "size": float|None (pt), "bold": bool|None, "color": str|None (hex RRGGBB or scheme name), "font": str|None}], "shapes": [{"kind": "text"|"table"|"chart"|"picture"|"group"|"other", "name": str, "id": str (cNvPr id), "x": int, "y": int, "w": int, "h": int}] (EMU), "tables": [[[cell text]]], "charts": [chart type str e.g. "barChart"], "notes": str, "text": str (all text joined with newlines)}`
- **Comment**: `{"slide": int, "author": str, "initials": str|None, "date": str|None (ISO), "text": str}`
- **Version** (`read_pptx` return): `{"path": str, "props": {"creator", "last_modified_by", "modified" (ISO str|None), "revision": int|None}, "slides": [Slide], "comments": [Comment]}`
- **Edit**: `{"matter", "deliverable", "from_version": path, "to_version": path, "slide": int (index in newer version, or older if removed), "kind": "slide_added"|"slide_removed"|"slide_moved"|"title"|"text"|"font"|"color"|"shape"|"table"|"chart", "from_slide": int|None (index in older version; None for added slides), "before": str|None, "after": str|None, "author": str, "date": str|None}`
- **Graded edit**: Edit + `{"pattern": str, "factors": {"who","survived","explained","recurrence","recency"}, "grade": float}`

### Task 1: pptx reader + fixture builder
**Files:** create `src/firm_memory/office.py`, `tests/pptxfix.py`, `tests/test_office.py`.
**Produces:** `read_pptx(path) -> Version` (shape above). Title = text of the placeholder with type title/ctrTitle, else ''. Slide order from `ppt/presentation.xml` sldIdLst + rels. Sizes: `sz` attr /100. Colour: `a:srgbClr/@val` or `a:schemeClr/@val`. Charts: follow the graphicFrame's chart rel to `ppt/charts/chartN.xml`, take the first child tag name of `c:plotArea` that ends in "Chart". Notes from the notesSlide rel. Comments: legacy (`p:cmLst/p:cm` with authorId → `ppt/commentAuthors.xml`, slide from the slide rel of type comments) and modern (`p188:cmLst` in `ppt/comments/modernComment_*.xml`, authors in `ppt/authors.xml`; slide via the slide's rel). Core props from `docProps/core.xml`. A corrupt or non-pptx file raises `ValueError`.
`tests/pptxfix.py`: `make_pptx(path, slides: list[dict], props: dict | None = None, comments: list[dict] | None = None, modern_comments: bool = False) -> Path` where each slide dict is `{"title": str, "body": [str or {"text","size","bold","color"}], "table": [[str]] | None, "chart": "barChart" | None, "notes": str | None, "shapes": [{"name","x","y","w","h"}] | None}`. It writes a minimal valid package (content types, rels, presentation, slide layouts/master minimal, slides, optional charts/notes/comments, core props) that `read_pptx` can read.
**Tests:** `test_reads_titles_runs_and_order`, `test_reads_table_chart_notes`, `test_reads_legacy_and_modern_comments`, `test_reads_core_props`, `test_corrupt_file_raises`.
**Commit:** `feat: native PowerPoint reader`.

### Task 2: versions and edits
**Files:** create `src/firm_memory/versions.py`, `tests/test_versions.py`.
**Consumes:** Version/Slide shapes (build dicts by hand in tests; do not import office.py).
**Produces:**
- `deliverable_key(filename: str) -> str` normalises: lower-case, drop extension, strip version markers (`v\d+`, `_v\d+`, `final`, `draft`, `rev\s?\d*`, `(\d+)`, ` - copy`, dates like 2026-12-01 / 20261201 / 12.01.26, trailing initials of 2–3 letters after `_` or `-`), collapse separators.
- `version_order(versions: list[Version]) -> list[Version]`: by explicit number marker if all have one, else "final" last, else `props.modified`, else file mtime fallback is NOT used (deterministic: then path name).
- `align(old: list[Slide], new: list[Slide]) -> list[tuple[int|None, int|None]]`: pairs of indexes; title similarity (difflib ratio ≥0.8) first, then text similarity ≥0.6, then same position; unmatched → (i, None) removed / (None, j) added.
- `diff_versions(old: Version, new: Version, matter: str, deliverable: str) -> list[Edit]`: per the kinds in the shape; `slide_moved` when the aligned index order changes; text edits compare normalised body text (title excluded); font/color edits compare run attributes of runs whose text matches; shape edits when a same-name shape moves/resizes > 1% of slide size (12192000 x 6858000 EMU default).
- `edits_for(matter: str, versions: list[Version]) -> list[Edit]` groups by `deliverable_key`, orders, diffs consecutive pairs.
**Tests:** `test_deliverable_key_variants` (e.g. "Project Oak v3 - Copy.pptx", "project_oak_FINAL_JD.pptx", "Project Oak 2026-12-01 draft.pptx" → same key), `test_version_order_markers_then_modified`, `test_align_title_then_text_then_position`, `test_diff_kinds` (one fixture pair produces title, text, font, color, shape, table, chart, added, removed edits), `test_edits_for_groups_by_deliverable`.
**Commit:** `feat: version grouping and edit extraction`.

### Task 3: patterns and grades
**Files:** create `src/firm_memory/grade.py`, `tests/test_grade.py`.
**Consumes:** Edit, Comment, Version shapes (hand-built dicts).
**Produces:**
- `ROLE_WEIGHTS = {"partner": 1.0, "md": 0.9, "director": 0.8, "vp": 0.7, "associate": 0.5, "analyst": 0.4}`, unknown 0.5.
- `pattern(edit: Edit) -> str`: client-text-free; e.g. title topic→sentence (after has ≥6 words and a verb-like token or ends with a period; before is ≤5 words), "title: shortened"/"lengthened", "text: cut >20%", "text: expanded >20%", "text: numbers reformatted" (same digits, different formatting), "text: reworded", "font: size down"/"up", "font: bold on/off", "color: changed", "shape: moved"/"resized", "table: rows added"/"removed"/"cells edited", "chart: X → Y" (chart type names are not client text), "slide: added"/"removed"/"moved".
- `grade_edits(edits, versions_by_path: dict[str, Version], finals: dict[str, Version] (deliverable → final version), roles: dict[str, str], now: date) -> list[GradedEdit]` computing the five factors exactly as the spec defines; survived: for text/title edits `after` (normalised) appears in the final's text of any slide; for structural edits (slide_removed) the removed title is absent from the final; otherwise 1.0 if the edited slide still exists in the final. explained: a comment on the older version's slide (same index) or any comment by the edit's author on that deliverable within 14 days before the edit. recurrence counts distinct deliverables with the same pattern.
**Tests:** `test_pattern_examples` (incl. no client text leaks: pattern of an edit whose before/after contain "Acme" never contains "Acme"), `test_single_occurrence_low_but_nonzero`, `test_grade_factors` (one hand-computed case), `test_role_weights_and_unknown`, `test_recency_half_life`.
**Commit:** `feat: edit patterns and grades`.

### Task 4: ingest pipeline, store, CLI, safety
**Files:** create `src/firm_memory/ingest.py`, `tests/test_ingest.py`; modify `src/firm_memory/cli.py`, `tests/test_cli.py` or add to test_ingest, `README.md` (short "Step 4: learn from your firm's decks (local only)" section).
**Consumes:** `office.read_pptx`, `versions.edits_for`, `grade.grade_edits`.
**Produces:** `ingest(folder: Path, firm: str, store: Path | None = None, roles: dict | None = None, now: date | None = None) -> dict` (summary): walks `**/*.pptx` (skips `~$` lock files, logs unreadable files to `errors.jsonl` with path + error type only), matter = first-level subfolder name or folder name; writes `deliverables.jsonl`, `edits.jsonl`, `comments.jsonl` (each comment with matter/deliverable/version), `summary.json` (`{"firm", "files", "deliverables", "versions", "edits", "comments", "top_patterns": [[pattern, count, mean_grade]]}`) atomically into `store or ~/.firm-memory/<firm>`; refuses a store path inside the repo (any parent containing `pyproject.toml` with name firm-memory) → ValueError. CLI `ingest FOLDER --firm N [--roles F] [--store D]` prints counts and top 15 patterns (no client text).
**Tests:** `test_ingest_end_to_end` (tmp folder with two matters, three versions of one deck with a comment, unrelated deck; asserts counts, a graded edit, comment captured, summary has no slide text), `test_store_refuses_repo_path`, `test_no_network_or_subprocess` (inspect source of the four modules for forbidden imports; and run ingest with `socket.socket` monkeypatched to raise), `test_cli_ingest`.
**Commit:** `feat: local firm ingestion`.

## Parallelism
Wave 1 in parallel: Tasks 1, 2, 3 (disjoint files; shapes above). Wave 2: Task 4.
