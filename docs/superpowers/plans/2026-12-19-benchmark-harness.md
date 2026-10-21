# Benchmark Harness Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Measure AI board-book slides against the slides bankers filed: proxy facts in, one slide out, four separate scores, plus a local human judging page.

**Architecture:** New modules in `src/firm_memory/`, one per stage (proxy → task → generate → judge → report, plus page), all talking through JSON files under `corpus/bench/`. Every model call goes through one locked-down headless-Claude helper and is injected as a callable, so unit tests never call `claude`, Chrome or the network.

**Tech Stack:** Python ≥3.12, standard library only at runtime, pytest, uv. Headless `claude -p` on the user's subscription. Chrome headless and macOS `sips` for rendering.

**Spec:** `docs/superpowers/specs/2026-12-19-benchmark-harness-design.md`

## Global Constraints

- `dependencies = []` stays empty. Standard library only.
- No personal contact anywhere. SEC requests use `harvest.default_user_agent()` and `harvest.RateLimitedFetcher`.
- Every `claude` call uses the same lockdown as step 1: `--tools Read --allowedTools Read --strict-mcp-config --setting-sources "" --output-format json`.
- The generating model never sees the answer slide, its title or its text.
- Nothing under `corpus/` is committed. Prompts in the repo are basic defaults.
- Writes of results use `harvest.atomic_write`; append-only logs (`*.jsonl`) are appended under a lock.
- Run tests with `uv run pytest -q`.

## Data shapes (shared by all tasks)

All paths are relative to `root` (default `corpus`).

- **Task** `bench/tasks/<id>.json`, where `id = f"{accession}-{image_stem}"`:
  `{"id", "accession", "company", "bank": str|None, "slide": "edgar/<acc>/<exhibit>/<img>.jpg", "slide_type", "audience": "board", "facts": str, "facts_source": url, "start", "end", "rubric": [str], "approved": bool}`
- **Run** `bench/runs/<run>/run.json`: `{"run", "model", "pack": str|None, "date", "tasks": [ids]}`, with `<task>.html`, `<task>.png` and `<task>.jpg` (final candidate image) beside it. `run` = `f"{model}-{pack or 'nopack'}-{YYYYmmddHHMMSS}"`.
- **Judgement line** `bench/runs/<run>/judgements.jsonl`:
  `{"run", "task", "kind": "pair"|"ai"|"content"|"flaws", "judge", "order": "CR"|"RC"|None, "subject": "candidate"|"real"|None, "result": {...}}`
  - pair: `{"verdict": "better"|"same"|"worse"}`, already mapped to mean *candidate vs real* whatever the order shown;
  - ai: `{"p_ai": float 0..1, "tells": [str]}`;
  - content: `{"met": [bool, ...]}`, same length as the rubric;
  - flaws: `{"flaws": [{"category": str, "note": str}]}`.
  - Key for resuming = `(task, kind, order, subject)`.
- **Human line** `bench/human.jsonl`: `{"rater", "run", "task", "kind": "pair"|"ai", "order"|"subject", "result", "at"}`, with the same result shapes.

## Review Focus

1. Leakage: the generation prompt must contain no text from the answer slide's JSON other than `slide_type`.
2. The section cutter must take the body occurrence of a heading, not the table-of-contents hit.
3. Model replies with prose or code fences around the JSON or HTML must still parse; malformed replies must raise `ValueError` and not crash a batch.
4. Re-running `bench judge` must not duplicate lines or re-pay for done work.
5. The judging page must bind to 127.0.0.1 only and serve only images of known items (no path traversal).

---

### Task 1: Shared headless-Claude helper

**Files:**
- Create: `src/firm_memory/llm.py`
- Modify: `src/firm_memory/reader.py` (`claude_runner` uses it)
- Test: `tests/test_llm.py`

**Interfaces:**
- Produces: `ask(prompt: str, cwd: Path, model: str, timeout: int = 300) -> str` (the `result` text), `lockdown_cmd(prompt: str, model: str) -> list[str]`, `extract_json(text: str) -> dict` (first `{` to last `}`, `ValueError` if absent or invalid), `extract_html(text: str) -> str` (from the first `<!DOCTYPE` or `<html` to the last `</html>`, case-insensitive, code fences ignored; `ValueError` if absent).

- [ ] **Step 1: Write failing tests:** `test_lockdown_cmd_has_flags` (contains every lockdown flag from Global Constraints, and `--model` followed by the model), `test_extract_json_ignores_prose`, `test_extract_json_raises`, `test_extract_html_strips_fences`, `test_extract_html_raises`.
- [ ] **Step 2: Run** `uv run pytest tests/test_llm.py -q`. Expected: FAIL (module missing).
- [ ] **Step 3: Implement** `llm.py`. Move the lockdown and stdout parsing out of `reader.claude_runner`, which becomes `ask(PROMPT.format(name=image.name), image.parent, "haiku", 180)`. `reader.parse_slide_json` calls `extract_json`, then validates.
- [ ] **Step 4: Run** `uv run pytest -q`. Expected: all pass, including the existing reader lockdown test.
- [ ] **Step 5: Commit** `refactor: shared locked-down Claude helper`.

### Task 2: Proxy facts document

**Files:**
- Create: `src/firm_memory/proxy.py`, `tests/test_proxy.py`, `tests/fixtures/submissions.json` (trimmed from `/private/tmp/claude-501/s/368221672206/scratchpad/proxy-recon/sub0001638833.json`: keep `cik`, `name` and `filings.recent` arrays `form`, `filingDate`, `accessionNumber`, `primaryDocument`, cut to about 15 entries that include the PREM14A and PRER14A of 2026-12, the SC 13E3 of 2026-12, and older forms), `tests/fixtures/proxy_toc.htm` (a hand-written ~40-line HTML file with a table of contents listing "Opinion of Centerview Partners LLC ... 52", then a body section of that heading with a "Summary of Centerview Financial Analysis" paragraph and numbers, then "Opinion of Leerink Partners LLC").
- Modify: none.

**Interfaces:**
- Consumes: `harvest.atomic_write`, `harvest.RateLimitedFetcher` (as a `fetch(url) -> bytes` callable).
- Produces:
  - `PROXY_FORMS = ("DEFM14A", "DEFM14C", "PRER14A", "PRER14C", "PREM14A", "PREM14C")`
  - `pick_proxy(submissions: dict, after: str) -> tuple[str, str] | None` → `(accession, primaryDocument)` of the newest filing with a form in `PROXY_FORMS` and `filingDate >= after`, with DEF forms preferred over PRER over PREM on the same newest date.
  - `html_to_text(html: str) -> str`: drops script and style, turns `</p> </div> </tr> <br>` into newlines, `</td>` into a tab, unescapes entities, maps `\xa0` and zero-width spaces to a space or nothing, collapses runs of blank lines.
  - `cut_section(text: str, start: str, end: str) -> str`: for each occurrence of `start`, the span up to the next occurrence of `end` after it; returns the longest. `ValueError` if `start` or a following `end` is not found.
  - `fetch_proxy(root: Path, deals: int | None, fetch) -> int`: for the newest `deals` accessions in `edgar/manifest.jsonl`, take `cik` and `date`, get `https://data.sec.gov/submissions/CIK{cik:0>10}.json`, pick the proxy, fetch `https://www.sec.gov/Archives/edgar/data/{cik}/{acc_nodash}/{doc}`, and write `edgar/<accession>/proxy.txt` plus `proxy.json` (`{"url", "form", "accession"}`). If `pick_proxy` returns None, fall back to the largest exhibit in the same accession whose type matches `\(a\)\((1|2)\)` (use `edgar.parse_filing_index` on the filing index; take the biggest by fetched size). Skips accessions that already have `proxy.txt`. Returns the count written.
- [ ] **Step 1: Write failing tests:** `test_pick_proxy_newest_on_or_after` (returns the PRER14A from the fixture), `test_pick_proxy_none_when_only_older`, `test_html_to_text_rows_and_entities`, `test_cut_section_skips_toc` (result contains the analysis numbers and not "52"), `test_cut_section_missing_raises`, `test_fetch_proxy_writes_and_skips` (fake fetch with a dict of URL → bytes; a second call writes 0).
- [ ] **Step 2: Run** `uv run pytest tests/test_proxy.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement** `proxy.py`.
- [ ] **Step 4: Run** `uv run pytest -q`. Expected: all pass.
- [ ] **Step 5: Commit** `feat: fetch proxy facts documents`.

### Task 3: Tasks and rubrics

**Files:**
- Create: `src/firm_memory/tasks.py`, `tests/test_tasks.py`

**Interfaces:**
- Consumes: `proxy.cut_section`, `llm.ask`, `llm.extract_json`, `harvest.atomic_write`.
- Produces:
  - `RUBRIC_PROMPT`: a basic default asking for `{"rubric": [10 to 15 short, self-contained yes/no criteria]}`. It reads the real slide image file and is given the facts. Criteria cover numbers tying to the facts, methods and ranges, sources or footnotes, and the logic of the takeaway.
  - `new_task(root: Path, slide: Path, start: str, end: str, run=None) -> dict`: `slide` is the path of a slide `.json` from step 1. Reads the slide JSON and the manifest row for its accession, `edgar/<acc>/proxy.txt` and `proxy.json`. Cuts facts, drafts the rubric with `run(prompt, cwd=slide.parent)` (default: `llm.ask` with model `sonnet`), and writes the task with `approved: False`. Returns it. Raises `ValueError` if the rubric has fewer than 10 or more than 15 items.
  - `approve(root: Path, task_id: str) -> None` sets `approved: True`.
  - `load_tasks(root: Path) -> list[dict]` sorted by id.
- [ ] **Step 1: Write failing tests** (build a tmp corpus with one manifest row, one slide JSON, `proxy.txt` and `proxy.json`): `test_new_task_writes_unapproved`, `test_new_task_rejects_short_rubric`, `test_approve_sets_flag`, `test_task_has_no_answer_text` (the task's `facts` is the proxy span; the slide title appears only in `rubric` if the model wrote it, never in `facts`, `slide_type` copied).
- [ ] **Step 2: Run** `uv run pytest tests/test_tasks.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement** `tasks.py`.
- [ ] **Step 4: Run** `uv run pytest -q`. Expected: all pass.
- [ ] **Step 5: Commit** `feat: benchmark tasks with draft rubrics`.

### Task 4: Generate and render

**Files:**
- Create: `src/firm_memory/generate.py`, `tests/test_generate.py`

**Interfaces:**
- Consumes: `tasks.load_tasks`, `llm.ask`, `llm.extract_html`, `harvest.atomic_write`.
- Produces:
  - `TEMPLATE`: a short neutral banker style description (white page, dark navy, one accent colour, a source footnote line, page number, "Confidential" footer, no logo, 16:9 at 1600×900).
  - `build_prompt(task: dict, pack: str | None) -> str`. Uses only `company`, `audience`, `slide_type`, `facts`, `TEMPLATE` and the pack text. It asks for one self-contained HTML file with inline CSS and no external assets.
  - `render(html_path: Path, png_path: Path) -> None`: Chrome headless `--screenshot=<png> --window-size=1600,900 --hide-scrollbars file://...`. The Chrome path is `CHROME` env, else `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`.
  - `match_real(png: Path, real: Path, out_jpg: Path) -> None`: read the real slide size with `sips -g pixelWidth -g pixelHeight`, then `sips -z H W -s format jpeg -s formatOptions 80 png --out out_jpg`.
  - `run_bench(root: Path, model: str, pack: Path | None, limit: int | None = None, workers: int = 3, gen=None, render_fn=render, match_fn=match_real) -> str`: creates the run folder and `run.json`, generates each task (`gen(prompt, cwd=run_dir)`, default `llm.ask` with `model`), writes the HTML, renders, matches, and returns the run name. A task that fails is logged to `failures.jsonl` in the run and skipped.
- [ ] **Step 1: Write failing tests:** `test_prompt_has_no_answer_text` (the slide title and text from a sample slide JSON are absent; facts and `slide_type` present), `test_prompt_includes_pack`, `test_run_bench_writes_run_json_and_outputs` (fake gen returns HTML wrapped in prose; fake render and match write bytes), `test_run_bench_logs_failure` (gen returns no HTML → failures.jsonl has 1 line and other tasks still done).
- [ ] **Step 2: Run** `uv run pytest tests/test_generate.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement** `generate.py`.
- [ ] **Step 4: Run** `uv run pytest -q`. Expected: all pass.
- [ ] **Step 5: Commit** `feat: generate and render candidate slides`.

### Task 5: Model judge

**Files:**
- Create: `src/firm_memory/judge.py`, `tests/test_judge.py`

**Interfaces:**
- Consumes: `tasks.load_tasks`, `llm.ask`, `llm.extract_json`; run folder layout.
- Produces:
  - Prompts `PAIR_PROMPT`, `AI_PROMPT`, `CONTENT_PROMPT`, `FLAW_PROMPT`. All say to ignore logos, branding and image quality. PAIR shows files `A.jpg` and `B.jpg` and answers `{"verdict": "A"|"same"|"B"}`. AI answers `{"p_ai", "tells"}`, using a checklist built from Wikipedia "Signs of AI writing" text tells plus visual tells marked as hypotheses. CONTENT gets the numbered rubric and answers `{"met": [...]}`. FLAW gets `FLAW_CATEGORIES` (start with SlideAudit's confirmed names: Cluttered Layout, Excessive Text Density, Misaligned Elements, Inconsistent or Distracting Text Styling, Insufficient Contrast, Illegible Typeface Usage, Lack of Visual Hierarchy, Occluded Content, Inappropriate Font Sizing, Inconsistent Visual Style, Content Overflow/Cut-off, each with a one-line description) and answers `{"flaws": [...]}`.
  - `map_pair(verdict: str, order: str) -> str`: with order `"CR"` (A = candidate), A → better, B → worse; with `"RC"` it is reversed; `"same"` → same.
  - `jobs(task: dict, run_dir: Path) -> list[dict]`: pair × 2 orders, ai × 2 subjects, content (only if `approved`), flaws × 2 subjects. Each job holds its key fields and prompt.
  - `judge_run(root: Path, run: str, judge: str = "sonnet", workers: int = 3, ask=None) -> int`: skips keys already in `judgements.jsonl`. For each job it copies the needed images into a temp dir as `A.jpg`/`B.jpg` or `S.jpg` (never the real file names), asks, parses, validates (the content `met` length equals the rubric length), and appends the line under a lock. It returns the number of new lines; failures go to `judge_failures.jsonl`.
- [ ] **Step 1: Write failing tests:** `test_map_pair_both_orders`, `test_jobs_skip_content_when_unapproved`, `test_judge_run_resumes` (fake ask; a second call returns 0 and the line count is unchanged), `test_judge_run_hides_filenames` (fake ask records the prompts and the temp dir listing; only `A.jpg`, `B.jpg` or `S.jpg` are present), `test_content_length_mismatch_is_failure`.
- [ ] **Step 2: Run** `uv run pytest tests/test_judge.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement** `judge.py`.
- [ ] **Step 4: Run** `uv run pytest -q`. Expected: all pass.
- [ ] **Step 5: Commit** `feat: model judge for four separate scores`.

### Task 6: Report

**Files:**
- Create: `src/firm_memory/report.py`, `tests/test_report.py`

**Interfaces:**
- Consumes: judgement and human line shapes, `run.json`.
- Produces:
  - `pair_outcome(lines: list[dict]) -> str`: for one task, takes both orders; agree → that verdict; disagree or missing one → `"same"`.
  - `bootstrap_ci(values: list[float], n: int = 2000, seed: int = 0) -> tuple[float, float]`: 95% percentile interval of the mean, resampling tasks with `random.Random(seed)`; `(nan, nan)` if empty.
  - `summarise(root: Path) -> list[dict]`: one row per `(model, pack)`, pooled across runs with:
    - `tasks`, `wins`, `ties`, `losses`, `win_rate` (wins/tasks), `win_or_tie`;
    - `p_ai_candidate`, `p_ai_real`;
    - `content` (mean share met, approved tasks only), `pending_rubric`;
    - `flaws_candidate`, `flaws_real` (mean count);
    - a CI for each mean;
    - `self_preference` (True if any judge equals the model).
  - `agreement(root: Path) -> dict`: pair verdicts coded better=1, same=0.5, worse=0. Judge vs each human = mean of `1 - |a - b|` over shared (run, task). Human vs human over shared items. Each comes with the item count.
  - `format_table(rows: list[dict]) -> str`: plain text.
- [ ] **Step 1: Write failing tests:** `test_pair_outcome_disagree_is_tie`, `test_bootstrap_ci_brackets_mean`, `test_summarise_counts_and_pending` (synthetic run with 3 tasks, one unapproved), `test_self_preference_flag`, `test_agreement_codes`.
- [ ] **Step 2: Run** `uv run pytest tests/test_report.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement** `report.py`.
- [ ] **Step 4: Run** `uv run pytest -q`. Expected: all pass.
- [ ] **Step 5: Commit** `feat: benchmark report with separate scores and agreement`.

### Task 7: Human judging page

**Files:**
- Create: `src/firm_memory/page.py`, `tests/test_page.py`

**Interfaces:**
- Consumes: run folder layout, task files, the human line shape.
- Produces:
  - `items(root: Path, run: str, seed: int) -> list[dict]`: one pair item per task with a random order (`"CR"` or `"RC"` from `random.Random(seed)`), and one ai item per task per subject, shuffled. Each item has an opaque `id` (index) and server-side paths.
  - `make_server(root: Path, run: str, port: int = 8765, seed: int | None = None) -> ThreadingHTTPServer` bound to `127.0.0.1`. Routes:
    - `GET /`: one inline HTML page (no external assets) that asks for a rater name, then shows items one by one. A pair shows A and B side by side with better/same/worse for A vs B. An ai item shows one image, a 0–100 slider and a tells text box.
    - `GET /items`: JSON list of `{id, kind}` only.
    - `GET /img/<id>/<A|B|S>`: image bytes for a known id; anything else gives 404.
    - `POST /answer`: `{rater, id, answer}`. The server maps a pair answer to candidate-vs-real with `judge.map_pair`, then appends a human line.
- [ ] **Step 1: Write failing tests** (start the server on port 0 in a thread, use `urllib`): `test_binds_localhost`, `test_items_hide_paths` (no `.jpg` and no task id in `/items`), `test_img_unknown_404` (including `/img/../../etc/passwd`), `test_answer_maps_and_appends`.
- [ ] **Step 2: Run** `uv run pytest tests/test_page.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement** `page.py`.
- [ ] **Step 4: Run** `uv run pytest -q`. Expected: all pass.
- [ ] **Step 5: Commit** `feat: local human judging page`.

### Task 8: CLI and docs

**Files:**
- Modify: `src/firm_memory/cli.py`, `README.md`, `tests/test_cli.py` (create if absent)

**Interfaces:**
- Consumes: everything above.
- Produces these subcommands:
  - `proxy --deals N --root`
  - `task new --slide P --start S --end E --root`
  - `task approve ID --root`
  - `bench run --model M [--pack F] [--limit N] --root`
  - `bench judge RUN [--judge M] --root`
  - `report --root`
  - `judge [--run RUN] [--port 8765] --root`, where the default run is the newest.
- [ ] **Step 1: Write failing test** `test_cli_parses_all_subcommands`: monkeypatch each stage function and assert it is called with the parsed values.
- [ ] **Step 2: Run** `uv run pytest tests/test_cli.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement** the wiring. Add to README a "Step 2: run the benchmark" section with the commands in order. Keep it short and say tasks and judgements stay in `corpus/`.
- [ ] **Step 4: Run** `uv run pytest -q`. Expected: all pass.
- [ ] **Step 5: Commit** `feat: benchmark CLI and usage docs`.

## Parallelism

Wave 1: Task 1. Wave 2, in parallel: Tasks 2, 4, 5, 6 (each consumes only Task 1 and the data shapes above; Task 4 tests build task dicts by hand). Wave 3, in parallel: Task 3 (needs `proxy.cut_section`) and Task 7 (imports `judge.map_pair`). Wave 4: Task 8.
