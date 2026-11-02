# EDGAR Harvester and Slide Reader Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A CLI that downloads 2025–26 SEC board-book slides with provenance, then turns each slide image into structured JSON using headless Claude Haiku.

**Architecture:** Three small modules:
- `edgar.py`: pure parsers.
- `harvest.py`: network and disk; the fetch function is injected so tests can fake it.
- `reader.py`: calls `claude -p`; the runner is injected so tests can fake it.

A thin `cli.py` wires them together. All data lands in `corpus/edgar/`, which git ignores.

**Tech Stack:** Python ≥3.12, uv, standard library only (`urllib`, `concurrent.futures`, `json`, `re`, `subprocess`), pytest for development.

**Spec:** `docs/superpowers/specs/2026-12-19-edgar-harvester-design.md`

## Global Constraints

- No runtime dependencies beyond the standard library.
- HTTP limited to 8 requests per second. User-Agent defaults to `firm-memory-research admin@example.com`, can be overridden with `SEC_USER_AGENT`, and never carries a personal contact.
- Reader command: `claude -p <prompt> --model haiku --allowedTools Read --output-format json`, run with the slide's folder as the working directory.
- Nothing under `corpus/` is committed.
- Both commands are idempotent and accept `--deals N`. N counts filings that have at least one (c) exhibit, newest first.

## Review Focus

- **Exhibit with no `<img>` (fairness-opinion letter):** recorded in the manifest with `images: []`. `read` skips it.
- **Model wraps its JSON in ```json fences or adds prose:** the parser extracts the first `{...}` object. Anything still invalid is retried once, then written to `failures.jsonl`.
- **Interrupted run:** a re-run skips images already on disk, exhibits already in the manifest, and slides whose `.json` exists.
- **Image `src` given as an absolute `/Archives/...` path, or in upper case:** resolved against the filing folder or sec.gov.
- **Amended filing (13E3/A) re-filing the same decks:** kept as its own accession, with `form` recorded. Deduplication is left to step 3.

---

### Task 1: EDGAR parsers

**Files:**
- Create: `pyproject.toml`, `src/firm_memory/__init__.py`, `src/firm_memory/edgar.py`
- Create: `tests/fixtures/form.idx` (header plus 3 rows: one `SC 13E3`, one `SC 13E3/A`, one `10-K`), `tests/fixtures/filing-index.htm` (the real index for accession 0001104659-25-005457, trimmed), `tests/fixtures/exhibit.htm` (the real `tm251763d2_ex99-c2.htm`, trimmed to 3 images)
- Test: `tests/test_edgar.py`

**Interfaces:**
- Produces:
  - `Filing(form: str, company: str, cik: str, date: str, accession: str)` (a frozen dataclass)
  - `parse_form_idx(text: str) -> list[Filing]`: only `SC 13E3` and `SC 13E3/A`
  - `filing_base_url(f: Filing) -> str`: `https://www.sec.gov/Archives/edgar/data/{cik}/{accession without dashes}`
  - `parse_filing_index(html: str) -> list[tuple[str, str]]`: returns (filename, type) for rows whose type matches `(c)` or `99.C`, case-insensitive
  - `parse_exhibit_images(html: str) -> list[str]`: `src` values ending in .jpg/.jpeg/.png/.gif, in document order

- [ ] **Step 1: Write failing tests**

```python
def test_form_idx_keeps_only_13e3():
    fs = parse_form_idx(read("form.idx"))
    assert [f.form for f in fs] == ["SC 13E3", "SC 13E3/A"]
    assert fs[0].cik == "1606745" and fs[0].accession == "0001104659-25-005457"

def test_base_url():
    assert filing_base_url(Filing("SC 13E3","X","1606745","2025-01-23","0001104659-25-005457")) == \
        "https://www.sec.gov/Archives/edgar/data/1606745/000110465925005457"

def test_filing_index_finds_c_exhibits():
    ex = parse_filing_index(read("filing-index.htm"))
    assert ("tm251763d2_ex99-c2.htm", "EX-99.(C)(2)") in ex
    assert all("(C)" in t.upper() or "99.C" in t.upper() for _, t in ex)

def test_exhibit_images_in_order():
    assert parse_exhibit_images(read("exhibit.htm")) == [
        "tm251763d2_ex99-c2img001.jpg", "tm251763d2_ex99-c2img002.jpg", "tm251763d2_ex99-c2img003.jpg"]

def test_exhibit_without_images():
    assert parse_exhibit_images("<html><p>Fairness opinion letter</p></html>") == []
```

- [ ] **Step 2:** Run `uv run pytest tests/test_edgar.py -v`. Expected: FAIL (import error).
- [ ] **Step 3:** Implement `edgar.py` with `re`. In `form.idx`, columns are fixed-width after the dashed header line. Split on 2+ spaces and take the last field (`edgar/data/{cik}/{accession}.txt`) for cik and accession.
- [ ] **Step 4:** Run `uv run pytest -v`. Expected: 5 passed.
- [ ] **Step 5:** Commit `feat: EDGAR index and exhibit parsers`.

### Task 2: Harvester

**Files:**
- Create: `src/firm_memory/harvest.py`
- Test: `tests/test_harvest.py`

**Interfaces:**
- Consumes: Task 1.
- Produces:
  - `RateLimitedFetcher(user_agent: str, per_second: float = 8)`, callable as `fetch(url) -> bytes`
  - `resolve(base_url: str, src: str) -> str`
  - `harvest(years: list[int], deals: int | None, root: Path, fetch: Callable[[str], bytes]) -> int`: returns the number of exhibits newly downloaded

Layout per exhibit:
- `root/edgar/<accession>/<exhibit stem>/exhibit.htm` plus images under their original filenames.
- One manifest line in `root/edgar/manifest.jsonl`: `{accession, form, company, cik, date, exhibit, type, url, images, source: "official", downloaded_at}`.

Filings are processed newest `date` first. `deals` stops after N filings that have at least one (c) exhibit.

- [ ] **Step 1: Write failing tests** (a fake `fetch` serves the fixtures from a dict keyed by URL and records the calls)

```python
def test_harvest_writes_files_and_manifest(tmp_path): # 1 year, 4 quarters, only QTR1 has rows
    n = harvest([2025], None, tmp_path, fake)
    m = [json.loads(l) for l in (tmp_path/"edgar/manifest.jsonl").read_text().splitlines()]
    assert n == len(m) and m[0]["source"] == "official" and m[0]["images"]
    assert (tmp_path/"edgar/0001104659-25-005457/tm251763d2_ex99-c2/tm251763d2_ex99-c2img001.jpg").exists()

def test_harvest_is_idempotent(tmp_path):
    harvest([2025], None, tmp_path, fake); calls_before = len(fake.calls)
    assert harvest([2025], None, tmp_path, fake) == 0
    assert not any(u.endswith(".jpg") for u in fake.calls[calls_before:])

def test_deals_limit(tmp_path):
    harvest([2025], 1, tmp_path, fake)
    assert len({json.loads(l)["accession"] for l in (tmp_path/"edgar/manifest.jsonl").open()}) == 1

def test_resolve_absolute_and_relative():
    b = "https://www.sec.gov/Archives/edgar/data/1/2"
    assert resolve(b, "a.jpg") == b + "/a.jpg"
    assert resolve(b, "/Archives/x.jpg") == "https://www.sec.gov/Archives/x.jpg"

def test_default_user_agent_is_generic(monkeypatch):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    assert default_user_agent() == "firm-memory-research admin@example.com"
```

A missing quarter index (HTTP 404, e.g. a future quarter) is skipped, not raised. Add `test_missing_quarter_is_skipped`.

- [ ] **Step 2:** Run the tests. Expected: FAIL.
- [ ] **Step 3:** Implement. `fetch` raises `urllib.error.HTTPError` on 404; `harvest` catches 404 for quarter indexes only. Write images before the manifest line, so an interrupted exhibit is re-done on the next run.
- [ ] **Step 4:** Run `uv run pytest -v`. Expected: all pass.
- [ ] **Step 5:** Commit `feat: EDGAR harvester with provenance manifest`.

### Task 3: Slide reader

**Files:**
- Create: `src/firm_memory/reader.py`
- Test: `tests/test_reader.py`

**Interfaces:**
- Consumes: the manifest from Task 2.
- Produces:
  - `FIELDS = {"title": str, "title_is_action_title": bool, "slide_type": str, "chart_types": list, "text": str, "layout": str, "footnotes": bool, "bank": (str, type(None))}`
  - `parse_slide_json(text: str) -> dict`: takes the first `{...}` in the text and validates `FIELDS`; raises `ValueError` if anything is missing or of the wrong type
  - `claude_runner(image: Path) -> str`: runs the command from Global Constraints and returns `result` from its JSON output
  - `read_slides(root: Path, deals: int | None, workers: int = 4, run: Callable[[Path], str] = claude_runner) -> tuple[int, int]`: returns (ok, failed). It writes `imgNNN.json` next to each image, retries once, and appends failures to `root/edgar/failures.jsonl`.

The prompt asks for exactly the `FIELDS` keys. It defines an action title as "a full sentence stating the takeaway", and sets `bank` to the adviser named on the slide, or null.

- [ ] **Step 1: Write failing tests**

```python
GOOD = '{"title":"Agenda","title_is_action_title":false,"slide_type":"agenda","chart_types":[],"text":"x","layout":"y","footnotes":false,"bank":"Citi"}'

def test_parse_plain_and_fenced():
    assert parse_slide_json(GOOD)["bank"] == "Citi"
    assert parse_slide_json("Here you go:\n```json\n" + GOOD + "\n```")["title"] == "Agenda"

def test_parse_rejects_missing_field():
    with pytest.raises(ValueError): parse_slide_json('{"title":"x"}')

def test_read_writes_json_and_skips_done(tmp_path):  # manifest with 2 images, fake run returns GOOD
    assert read_slides(tmp_path, None, run=fake_good) == (2, 0)
    assert read_slides(tmp_path, None, run=fake_good) == (0, 0)

def test_read_retries_once_then_logs_failure(tmp_path):  # run returns "garbage" every time
    assert read_slides(tmp_path, None, run=fake_bad) == (0, 2)
    assert fake_bad.count == 4 and (tmp_path/"edgar/failures.jsonl").exists()

def test_read_skips_exhibits_without_images(tmp_path):  # manifest line with images: []
    assert read_slides(tmp_path, None, run=fake_good) == (0, 0)
```

- [ ] **Step 2:** Run the tests. Expected: FAIL.
- [ ] **Step 3:** Implement with `ThreadPoolExecutor(workers)` and `subprocess.run(..., cwd=image.parent, timeout=180)`.
- [ ] **Step 4:** Run `uv run pytest -v`. Expected: all pass.
- [ ] **Step 5:** Commit `feat: slide reader via headless Claude Haiku`.

### Task 4: CLI and live sample

**Files:**
- Create: `src/firm_memory/cli.py`, with `[project.scripts] firm-memory = "firm_memory.cli:main"` added in `pyproject.toml`
- Modify: `README.md` (a "Step 1: build the public corpus" usage section)

**Interfaces:**
- Consumes: `harvest`, `RateLimitedFetcher`, `default_user_agent`, `read_slides`.
- Produces:
  - `firm-memory harvest [--years 2025 2026] [--deals N] [--root corpus]`
  - `firm-memory read [--deals N] [--workers 4] [--root corpus]`

- [ ] **Step 1:** Implement `main(argv=None)` with `argparse` subcommands, printing the counts.
- [ ] **Step 2:** Run `uv run firm-memory harvest --deals 5`. Expected: about 5 accession folders with JPGs, and a manifest with `source: official`.
- [ ] **Step 3:** Run `uv run firm-memory read --deals 1`. Expected: every slide of 1 deal has a `.json`. Spot-check 3 JSON files against their JPGs by eye.
- [ ] **Step 4:** Run `git status`. Expected: nothing under `corpus/` is listed.
- [ ] **Step 5:** Commit `feat: firm-memory CLI` and push.
