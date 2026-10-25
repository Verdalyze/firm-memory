# Microsoft Graph Connector Implementation Plan

**Goal:** mirror a SharePoint folder of .pptx deliverables, every version, into the local store so step 4 ingestion runs unchanged.
**Spec (binding):** `docs/superpowers/specs/2026-12-19-graph-connector-design.md`; ADR 0001.
**Tech:** Python ≥3.12 stdlib only (urllib.request, json, time), pytest, uv.

## Global Constraints
- `dependencies = []`. No token/secret written anywhere. Only the allowlisted hosts. No personal contact.
- Tests never touch the network: they inject a fake opener.
- Commits end with a blank line then `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. `uv run pytest -q`.

## Shared interface
- **Opener**: callable `opener(request: urllib.request.Request, timeout: float) -> response` where response has `.status` (int), `.headers` (mapping, `.get`), `.read() -> bytes`, `.geturl() -> str`, and is a context manager. HTTP errors are raised as `urllib.error.HTTPError` (with `.code`, `.headers`).
- **Graph** methods: `get_json(url: str) -> dict`, `paged(url: str) -> Iterator[dict]` (yields items of `value`, following `@odata.nextLink`), `download(url: str, dest: Path) -> int` (bytes; atomic write). Relative urls ("/sites/...") are prefixed with `https://graph.microsoft.com/v1.0`.

### Task 1: graph client and device login
**Files:** create `src/firm_memory/graph.py`, `tests/test_graph.py`.
**Produces:** `GRAPH = "https://graph.microsoft.com/v1.0"`, `ALLOWED_HOSTS`, `check_url(url: str, download: bool = False)` (ValueError if not allowed; download=True also allows hosts ending in `.sharepoint.com`), `Graph` as above (Authorization: Bearer header only to graph.microsoft.com — never sent to sharepoint.com redirect hosts; handle redirects manually or by checking `geturl()` after urllib follows them: ruling — build the opener so redirects are NOT followed automatically, then re-check and re-request without the Authorization header for sharepoint hosts), `device_login(tenant, client_id, scopes, opener=None, out=sys.stderr, sleep=time.sleep) -> str` (POST `https://login.microsoftonline.com/{tenant}/oauth2/v2.0/devicecode`, print `message` to `out`, poll `/token` with grant_type `urn:ietf:params:oauth:grant-type:device_code` honouring interval/`authorization_pending`/`slow_down`/`expired_token`/`access_denied`).
**Tests:** `test_check_url_allowlist`, `test_paged_follows_next_link`, `test_retry_after_429_then_ok` (fake sleep records waits; cap 60s; max 5 tries), `test_download_redirect_drops_auth_header`, `test_device_login_polls_until_token`, `test_device_login_denied_raises`, `test_token_never_printed` (out stream does not contain the token).
**Commit:** `feat: read-only Microsoft Graph client`.

### Task 2: SharePoint version mirror + ingest author override
**Files:** create `src/firm_memory/sync.py`, `tests/test_sync.py`; modify `src/firm_memory/ingest.py`, `tests/test_ingest.py`.
**Consumes:** a Graph-like object (tests use a fake class with get_json/paged/download over an in-memory tree; do not import graph.py's network code).
**Produces:** `safe_part(name: str) -> str` (strip path separators, `..`, control chars; keep letters/digits/space/-_.(); empty → "_"); `sync(graph, site: str, folder: str, store: Path) -> dict` per spec (`{"matters", "files", "versions", "downloaded", "skipped"}`); manifest at `store/graph/manifest.jsonl`. `ingest(...)`: if `<folder>/manifest.jsonl` exists, override `props.last_modified_by` and `props.modified` from rows matched by the file's path relative to folder.
**Tests:** `test_sync_mirrors_versions_oldest_first`, `test_sync_incremental_skips_known_versions`, `test_matters_from_first_level_folders`, `test_safe_part_blocks_traversal`, `test_ingest_uses_manifest_authors`.
**Commit:** `feat: mirror SharePoint versions for ingestion`.

### Task 3: CLI and docs
**Files:** modify `src/firm_memory/cli.py` (`graph sync`), `README.md` (Step 7 section: app registration steps, permissions, command; 10–16 lines), create `tests/test_graph_cli.py`.
**Produces:** `graph sync` per spec wiring device_login → Graph → sync → optional ingest; prints counts only.
**Tests:** CLI run with monkeypatched `graph.device_login` and a fake Graph factory; asserts counts printed, no file names/people in stdout, `--ingest` produces store/edits.jsonl.
**Commit:** `feat: graph sync command`.

## Parallelism
Wave 1: Tasks 1 and 2. Wave 2: Task 3.
