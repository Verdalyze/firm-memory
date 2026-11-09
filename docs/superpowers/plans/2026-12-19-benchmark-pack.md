# Benchmark Pack Implementation Plan

**Goal:** `firm-memory pack build` learns a cross-bank house standard (Markdown) from read board-book slides, excluding benchmark deals.
**Spec:** `docs/superpowers/specs/2026-12-19-benchmark-pack-design.md` (binding).
**Tech:** Python ≥3.12, standard library only, pytest, uv; model calls only through `llm.ask` (locked down; this one keeps the Read tool for images).

## Global Constraints
- `dependencies = []` stays empty. No personal contact anywhere.
- Writes via `harvest.atomic_write`. Nothing under `corpus/` committed.
- No bank name may appear in a written pack.
- Tests never call claude or the network.

## Data the module reads
- `corpus/edgar/manifest.jsonl` rows: `{accession, form, company, cik, date, exhibit, type, url, images, ...}`; slide JSON at `edgar/<accession>/<exhibit stem>/<image stem>.json` with keys `title, title_is_action_title, slide_type, chart_types, text, layout, footnotes, bank`; the image beside it (`.jpg`/`.png`/`.gif`).
- Task files `bench/tasks/*.json` have `accession`; map accession → cik via the manifest.

### Task 1: pack module, CLI, tests
**Files:** create `src/firm_memory/pack.py`, `tests/test_pack.py`; modify `src/firm_memory/cli.py` (+ `tests/test_cli.py`), `README.md` (short "Step 3: build the benchmark pack" section).
**Interfaces (produce):**
- `BANKS: tuple[str, ...]` built-in adviser names (Goldman Sachs, Morgan Stanley, J.P. Morgan/JPMorgan, Centerview, Moelis, Lazard, Evercore, PJT, Perella Weinberg, Rothschild, Citi/Citigroup, Bank of America/BofA, Barclays, UBS, Jefferies, Guggenheim, Houlihan Lokey, Qatalyst, Allen & Company, RBC, Wells Fargo, Deutsche Bank, Credit Suisse, Leerink, CIBC, Raymond James, Piper Sandler, William Blair, Truist, Lincoln, Duff & Phelps/Kroll, BMO, TD Cowen, Stifel, KBW, Nomura, Mizuho, HSBC, Natixis, BNP Paribas, Santander).
- `excluded_ciks(root) -> set[str]`: CIKs of every task's accession.
- `train_slides(root, exclude: set[str]) -> list[tuple[Path, dict]]`: (slide json path, manifest row) for read slides whose row cik not in `exclude`.
- `stats(slides) -> dict`: `{"slides": n, "banks": sorted list, "by_type": {type: {"count", "banks", "action_title_share", "footnote_share", "chart_types": {name: count}, "median_words"}}, "storyline": [types ordered by median relative position within their exhibit, types with count >= 3]}`. Normalise slide_type to lower-case stripped.
- `sample(slides, per_type: int = 6, images: int = 12, seed: int = 0) -> tuple[list[dict], list[Path]]`: text samples (title, slide_type, layout, text truncated to 1200 chars) for the 12 most common non-boilerplate types (exclude cover, disclaimer, section divider, agenda), round-robin across banks; and up to `images` image paths for analytical types, one bank at a time round-robin.
- `PACK_PROMPT`: basic default asking for the spec's section list, rules with evidence counts from the stats, only conventions seen at 2+ banks, never a bank name / logo / brand colour, colours by role, images in the cwd named s01.jpg… to look at. Reply: the Markdown pack only.
- `scrub(text: str, banks: list[str]) -> tuple[str, list[str]]`: drop every line containing any bank name (case-insensitive, word-boundary; also bare "Goldman", "Morgan Stanley", "JPM"); return (clean text, removed lines).
- `build_pack(root, name, model="opus", ask=None) -> Path`: stats → sample → copy images to a temp dir as s01.jpg… → `ask(prompt, cwd=tmp)` (default `llm.ask(prompt, cwd, model)`) → strip code fences → scrub with `BANKS` + banks seen in stats → raise `ValueError` if the result has under 40 lines; write `packs/NAME.md` and `packs/NAME.json` (`{name, model, date, train_accessions, excluded_ciks, banks_count, removed_lines, stats}`) atomically; return the md path.
- CLI: `pack build --name N [--model opus] [--root corpus]` prints the path, line count and number of scrubbed lines.

**Tests (write first, watch fail):** `test_stats_counts`, `test_excluded_ciks_from_tasks` (and train_slides drops that cik including an amended filing with the same cik), `test_sample_round_robin_banks`, `test_scrub_word_boundary` ("Citizens" stays, "Citi" goes; "goldman" lowercase goes), `test_build_pack_writes_and_scrubs` (fake ask returns 45 lines incl. one naming "Morgan Stanley" → line gone, json removed_lines has it, image dir contained only sNN.jpg), `test_build_pack_rejects_short`, `test_cli_pack_build`.
**Commit:** `feat: benchmark pack builder`.
