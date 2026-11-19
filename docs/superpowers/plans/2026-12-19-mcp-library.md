# MCP Server and Visual Library Implementation Plan

**Goal:** serve the latest approved house standard and a public visual library to AI tools over stdio MCP.
**Spec (binding):** `docs/superpowers/specs/2026-12-19-mcp-library-design.md`; ADR 0001.
**Tech:** Python ≥3.12 stdlib only, pytest, uv.

## Global Constraints
- `dependencies = []` stays empty. No socket/http server. No personal contact.
- Commits end with a blank line then `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. `uv run pytest -q`.

## Shared shapes
- **Library file**: JSON `{"built": ISO date, "pack": pack file name, "entries": [Entry]}`; **Entry** as in the spec.
- **Export dir**: `store/exports/<n>/` with `standard.md`, `exemplars.jsonl` (rows `{pattern, before, after}`), `SKILL.md`, `instructions.md`; `store/exports.jsonl` rows `{n, draft_id, hash, by, at, rules, exemplars}`. Rules section of standard.md: from the line `## Rules` to the next `## ` heading; a rule is a numbered line (`^\d+\.`) with its continuation lines.

### Task 1: MCP server core
**Files:** create `src/firm_memory/mcp.py`, `tests/test_mcp.py`.
**Produces:** `Server(name: str, version: str, tools: list[Tool])` with `handle(msg: dict) -> dict | None` (None for notifications) and `run(stdin, stdout)`; `Tool = {"name", "description", "inputSchema" (JSON schema), "fn": Callable[[dict], str]}`. tools/call returns `{"content": [{"type": "text", "text": fn(args)}], "isError": false}`; an exception in fn → `isError: true` with the message, not a JSON-RPC error; unknown tool → isError true. Malformed JSON line → JSON-RPC -32700 response with id null. `initialize` → `{"protocolVersion", "capabilities": {"tools": {}}, "serverInfo": {"name", "version"}}`.
**Tests:** `test_initialize_and_list`, `test_call_ok_and_error`, `test_notification_no_reply`, `test_unknown_method`, `test_run_loop_over_streams` (io.StringIO lines in → JSON lines out), `test_parse_error`.
**Commit:** `feat: stdlib MCP server core`.

### Task 2: visual library builder
**Files:** create `src/firm_memory/library.py`, `tests/test_library.py`.
**Consumes:** `pack.excluded_ciks`, `pack.train_slides`, `pack._banks`/`_split_banks`, `pack.scrub`, `pack.BANKS` (read pack.py).
**Produces:** `build_library(root: Path, pack_md: Path | None, out: Path) -> dict` per spec; `recipe_for(pack_text: str, name: str) -> str | None` (match `### <num> <heading>` case-insensitively where the heading contains the slide-type name or vice versa; return the section until the next `###`/`##`); `slug(name) -> str`.
**Tests:** `test_entries_threshold_and_fields` (fake corpus in tmp: manifest.jsonl + slide JSONs + tasks dir, like tests/test_pack.py builds — read it), `test_test_deals_excluded`, `test_bank_names_scrubbed_from_layouts`, `test_recipe_matched`.
**Commit:** `feat: visual library from public board books`.

### Task 3: serve wiring, CLI, docs
**Files:** create `src/firm_memory/serve.py`, `tests/test_serve.py`; modify `cli.py` (`serve`, `library build`), `README.md` (Step 6 section with a Claude Code `claude mcp add firm-memory -- uv --directory <repo> run firm-memory serve --firm N` line and a Claude Desktop JSON snippet).
**Consumes:** Task 1 `Server`, Task 2 library file shape, export dir shape.
**Produces:** `tools_for(store: Path, library: Path | None) -> list[Tool]` implementing the five spec tools over the LATEST export only (re-read on each call so a new approval is picked up without restart).
**Tests:** `test_no_export_message`, `test_serves_latest_export_only` (two exports + a draft containing "SECRET"; no tool output contains "SECRET"; house_standard returns export 2), `test_rules_query`, `test_exemplars_filter`, `test_visual_types_and_entry`, `test_cli_serve_stdio` (subprocess not allowed? → call cli main with patched sys.stdin/stdout StringIO).
**Commit:** `feat: serve the approved standard over MCP`.

## Parallelism
Wave 1: Tasks 1 and 2. Wave 2: Task 3.
