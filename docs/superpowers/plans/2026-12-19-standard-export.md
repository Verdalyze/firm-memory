# House Standard, Anonymiser and Export Implementation Plan

**Goal:** turn the private ingest store into an anonymised, admin-approved house standard exported as a Claude skill and plain instructions.
**Spec (binding):** `docs/superpowers/specs/2026-12-19-standard-export-design.md`; ADR 0001; glossary terms House standard, Rule, Exemplar, Export, Export approval.
**Tech:** Python ≥3.12 stdlib only, pytest, uv.

## Global Constraints
- `dependencies = []` stays empty. No personal contact anywhere.
- `anonymise.py`, `standard.py`, `export.py` import no socket/urllib/http/subprocess/requests; the only model access is an injected `ask` callable (default `firm_memory.llm.ask`, imported lazily in the CLI only).
- No original client span is ever written to any file under drafts/, exports/ or logs: redaction records hold kind + placeholder (+ salted sha256 for uncertain spans) only.
- Commits end with a blank line then `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Run `uv run pytest -q`.

## Store inputs (from step 4, `~/.firm-memory/<firm>/`)
- `edits.jsonl`: graded edits: `matter, deliverable, from_version, to_version, slide, from_slide, kind, before, after, author, date, pattern, factors{who,survived,explained,recurrence,recency}, grade` (before/after hold CLIENT TEXT).
- `comments.jsonl`: `matter, deliverable, version, slide, author, initials, date, text` (CLIENT TEXT).
- `deliverables.jsonl`: `matter, deliverable, version, final, slides, props{creator,last_modified_by,modified,revision}`.

## Shared shapes
- **Span** (anonymise output): `{"kind": "client"|"person"|"email"|"url"|"phone"|"money"|"percent"|"multiple"|"number"|"date"|"uncertain", "placeholder": str, "hash": str|None}` (hash only for uncertain: sha256(salt + original.lower()) hex[:16]).
- **Rule**: `{"pattern": str, "edits": int, "deliverables": int, "matters": int, "comments": int, "mean_grade": float, "sum_grade": float, "text": str}`.
- **Exemplar**: `{"pattern": str, "before": str, "after": str}` (already anonymised).

### Task 1: anonymiser
**Files:** create `src/firm_memory/anonymise.py`, `tests/test_anonymise.py`.
**Produces:** `FINANCE_WORDS: frozenset[str]`; `anonymise(text: str, names: list[str], people: list[str], allow: set[str] = frozenset(), salt: str = "") -> tuple[str, list[Span]]` (order and placeholders exactly as the spec's Anonymiser section); `leak_check(text: str, names: list[str], people: list[str], uncertain_hashes: set[str], salt: str) -> list[str]` returning the KINDS found (never the matched text): a listed name, a person, or any capitalised token whose salted hash is in uncertain_hashes; `load_salt(store: Path) -> str` creating `store/.salt` (32 random hex chars, `secrets`) on first use.
**Tests:** `test_client_names_variants` ("Acme Corp", "ACME corp.", "Acme-Corp" → `[CLIENT]`), `test_people_replaced`, `test_figures_keep_shape` ("$25.00"→"$[X.XX]", "58.7%"→"[X.X]%", "9.5x"→"[X.X]x", "2,566"→"[X,XXX]", "FY2025"/"2025" year kept), `test_email_url_phone_date`, `test_uncertain_capitalised_redacted_unless_allowed_or_finance` ("Project Titan" → `[NAME?]`, "EBITDA", "Board", sentence-initial "Revenue" kept; "Titan" kept when in allow), `test_spans_never_hold_original` (json.dumps(spans) contains no original), `test_leak_check_reports_kinds_only`.
**Commit:** `feat: local anonymiser`.

### Task 2: rules and exemplars
**Files:** create `src/firm_memory/standard.py`, `tests/test_standard.py`.
**Consumes:** store rows above; an injected `anon: Callable[[str], str]` (do NOT import anonymise.py) and `ask: Callable[[str], str] | None`.
**Produces:**
- `TEMPLATES: dict[str, str]` pattern → sentence with `{edits}`, `{deliverables}`, `{matters}` fields for every pattern grade.py can emit (read `src/firm_memory/grade.py` for the vocabulary; chart patterns "chart: X → Y" map via a generic "chart: " template).
- `rules_from(edits: list[dict], comments: list[dict], min_deliverables: int = 2) -> list[Rule]`: group by pattern; deliverables/matters count distinct (matter, deliverable)/matter; comments = comments on (matter, deliverable, slide=edit.from_slide); ranked by sum_grade desc; text from TEMPLATES.
- `exemplars_for(rules, edits, anon, per_rule: int = 2) -> list[Exemplar]`: for kinds title/text only, highest-grade edits per top rule (first 10 rules), before/after passed through `anon`; skip if anon output is identical for before and after.
- `render_standard(firm: str, rules, exemplars, model_text: str | None) -> str`: Markdown: title "House standard", a provenance line (counts only), "## Rules" (model_text if given else numbered template rules with support), "## Exemplars" (before → after pairs).
- `model_prompt(rules, exemplars, anon_comments: list[str]) -> str`: asks for the rules as instructions to a slide author, ranked, each citing support counts; must state the input is anonymised and placeholders must stay as they are.
**Tests:** `test_rules_grouped_ranked_and_min_deliverables`, `test_comment_counted_on_from_slide`, `test_template_covers_every_pattern` (build one edit per pattern via grade.pattern on hand-made edits of every kind), `test_exemplars_use_anon` (anon=lambda s: "ANON" → every exemplar text "ANON"... then skipped as identical; use anon=str.upper to check pass-through), `test_render_standard_sections`.
**Commit:** `feat: rules and exemplars from graded edits`.

### Task 3: drafts, review page, approval, export formats
**Files:** create `src/firm_memory/export.py`, `tests/test_export.py`.
**Consumes:** nothing from Tasks 1–2 (leak check injected as `leak: Callable[[str], list[str]]`).
**Produces:**
- `write_draft(store: Path, files: dict[str, str], meta: dict) -> tuple[str, str]` → (draft_id, hash): draft_id = UTC timestamp `YYYYMMDDHHMMSS` (+ `-2`… on collision); writes files + `draft.json` (meta + id + hash); hash = sha256 over sorted (name, bytes) of `files` only.
- `draft_hash(draft_dir: Path) -> str` recomputes over every file except draft.json and review.html.
- `last_export(store) -> Path | None`.
- `review_html(draft_dir: Path, previous: Path | None) -> str`: self-contained HTML (inline CSS, no scripts, no external assets), html-escaped content: draft id + hash in large monospace, every rule and exemplar (standard.md rendered as escaped preformatted text is fine), the uncertain list (placeholder + count, never originals), a unified diff (difflib) of standard.md vs previous export, and the exact approve command line.
- `approve(store: Path, draft_id: str, hash: str, by: str, leak: Callable[[str], list[str]], firm: str) -> Path`: ValueError if draft missing, hash mismatch ("draft changed since review"), or leak(standard.md) non-empty ("leak check failed: <kinds>"); else copies draft to `exports/<n>/` (n = 1 + count), writes `SKILL.md` = `skill_md(firm, text)` and `instructions.md` = `instructions_md(text)`, appends to `exports.jsonl` `{n, draft_id, hash, by, at (UTC ISO), rules, exemplars}` (rules/exemplars from draft.json meta).
- `skill_md(firm: str, standard: str) -> str`: frontmatter `name: <slug>-house-standard`, `description: <one line on when to use: drafting or reviewing <firm> client deliverables>`, then the standard.
- `instructions_md(standard: str, cap: int = 8000) -> str`: keeps the text up to the cap, cutting at the last complete line of a numbered rule or paragraph; drops exemplars first when over the cap.
- `listing(store) -> list[str]`: one line per draft and export.
**Tests:** `test_draft_hash_stable_and_changes_on_edit`, `test_approve_refuses_changed_draft`, `test_approve_refuses_leak`, `test_approve_writes_export_formats_and_log`, `test_review_html_escaped_no_scripts` (a "<script>" in standard.md appears escaped; no "<script" tag in output), `test_instructions_cap`.
**Commit:** `feat: draft review, approval and export`.

### Task 4: CLI, integration, docs
**Files:** modify `src/firm_memory/cli.py`, `README.md` (Step 5 section, 8–12 lines), `docs/DESIGN.md` (anonymiser line: stdlib anonymiser now, Presidio/local model optional later); create `tests/test_standard_flow.py`.
**Produces:** `standard draft|approve|list` subcommands per spec. `draft`: load store rows, people = all creators/last_modified_by/comment authors, names from `--names` file, allow from `--allow` file, salt via load_salt; `anon = lambda s: anonymise(s, names, people, allow, salt)[0]`; rules → exemplars → (model: prompt with anonymised comments → `ask` → anonymise reply → leak_check must be empty else ValueError) → render_standard → anonymise whole standard once more, collecting spans; write redactions.jsonl / uncertain.jsonl / exemplars.jsonl / standard.md via write_draft; write review.html; print path + hash. `--model none` skips the model; default `sonnet` if `shutil.which("claude")` else none. `approve` wires leak_check with the draft's uncertain hashes.
**Tests:** end-to-end with a store built by `ingest` over tests/pptxfix decks in two matters with client name "Acme" in text and a commenter "Jane Roe": draft with `--model none` → no "Acme"/"Jane Roe" anywhere under drafts/ (walk all files) → approve with the printed hash → exports/1/SKILL.md exists, exports.jsonl has 1 row; approve with a wrong hash fails; model path with a fake `ask` that echoes "Acme" → draft refuses (leak).
**Commit:** `feat: standard draft, approve and list commands`.

## Parallelism
Wave 1: Tasks 1, 2, 3 in parallel (disjoint files, injected callables). Wave 2: Task 4.
