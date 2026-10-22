# Step 3: Benchmark pack

## Why
Step 2 showed the gap. A Sonnet slide got the numbers right, but a judge rated it 83% likely AI-made; the banker's slide got 4%. The pack is a written house standard, learned across banks from filed board books. It goes into the model's context and should close that gap. Step 3 is done when the benchmark shows that slides made with the pack beat slides made without it on held-out deals.

## Goals
- `firm-memory pack build --name NAME [--model opus]` writes `corpus/packs/NAME.md` (the pack) and `NAME.json` (provenance: training accessions, banks counted, model, date, stats).
- The pack is a plain Markdown style guide, usable as a Claude Skill or as ChatGPT/Copilot instructions without change. It has these sections:
  - storyline (section order of a board book);
  - slide titles;
  - layout and density;
  - one recipe per common analysis (football field, trading comps, precedent transactions, DCF, premia paid, situation overview, process timeline);
  - numbers and units;
  - footnotes and sources;
  - colour roles;
  - what to avoid.
  Each rule cites its evidence, e.g. "41 of 52 football fields, 5 banks".
- Benchmark comparison: the same tasks run with `--pack` and without it, judged by a model other than the generator, reported side by side by `firm-memory report`.

## Non-goals
- Firm-specific packs (step 4 onwards).
- Edit grades, version history and comments (they come with firm documents, not public filings).
- Tuning the pack's prompt until it is perfect. The repo ships a basic default prompt (ADR 0006); the tuned prompt and the curated pack stay private.

## Anti-goals
- **Naming or cloning a bank** (ADR 0004). The pack never contains a bank's name, logo description or signature colour. Its conventions must hold across at least 2 banks to become a rule. A check removes any line that names a bank and fails the build if one remains after a retry.
- **Leakage.** A deal used as a benchmark task is never used to learn the pack. Exclusion is by company (CIK), because an amended filing repeats the same deck.
- Committing the pack. It lives in `corpus/packs/` (ignored).

## Approaches
- **Chosen: statistics first, then one model pass.**
  - Deterministic counts over the step 1 slide JSON give the evidence: slide types, title style, footnote rate, chart types per slide type, words per slide, and banks per convention.
  - One strong model pass turns the counts, a capped sample of analytical slides' text and layout notes, and about 12 slide images from different banks into the written pack.
  - This is cheap, auditable (every rule has a count behind it), and runs on the subscription.
- Rules only from counts, no model: auditable, but it cannot describe visual conventions or write recipes.
- Fine-tuning: ruled out by ADR 0003.

## Design
- `pack.py`:
  - `train_slides(root, exclude_ciks) -> list[(slide_json_path, manifest_row)]` covers every read slide whose filing CIK is not excluded. The excluded CIKs come by default from the tasks in `bench/tasks/`.
  - `stats(slides) -> dict` gives, per slide type: count; banks; share with an action title; share with footnotes; chart-type counts; median words. Overall: the slide-type mix and the typical storyline order (the median position of each type within its exhibit).
  - `sample(slides, per_type=6, images=12, seed=0)` picks, per type, slides from as many different banks as possible. Images are copied as `s01.jpg`… into a temp dir, with no file names that reveal the source.
  - `PACK_PROMPT` is the basic default: write the style guide with these sections, cite counts, keep only conventions seen at 2+ banks, never name a bank or describe a logo, and describe colour by role (primary dark, accent, greys), not by brand.
  - `scrub(text, banks) -> (clean, removed_lines)` drops lines that name a bank. The bank list comes from the slide JSON `bank` field plus a built-in list of major advisers.
  - `build_pack(root, name, model="opus", ask=None)` runs stats, sample, ask (Read tool on the image dir), extract and scrub, then writes the `.md` and `.json` atomically.
- CLI: `pack build --name N [--model M] [--root]`.
- Evaluation: run `bench run --model sonnet` and `bench run --model sonnet --pack corpus/packs/N.md` on the same tasks, both judged with `--judge opus`, then compare with `report`.
- Tests:
  - stats on hand-made slide JSON;
  - CIK exclusion;
  - sample picks across banks and hides file names;
  - scrub removes bank lines, case-insensitive and on word boundaries;
  - build writes both files and never writes when a bank name survives scrubbing.

## Left to the builder
Exact stats fields beyond those named, the sampling algorithm, prompt wording, the built-in bank list.
