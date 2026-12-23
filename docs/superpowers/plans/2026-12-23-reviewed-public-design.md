# Reviewed public design evidence implementation plan

**Goal.** Let an analyst build a dated public design library from inspected pages and know exactly what older evidence was hidden. Preserve the existing build for historical comparisons.

**Architecture.** Filter the existing public source set before aggregation. A local JSONL review records the document date from the original and binds each decision to an image and its reading. The command never learns from saved summaries in this mode. Inputs stay local. The temporal experiment runs as a separate research script.

**Environment.** Python 3.12+, standard library, pytest. Follow [the reference workflow](../../reference-book.md), [the adviser list](../../research/reference-firms.md) and [the prior ranking study](../../research/library-vintage.md). Use the Superpowers executing-plans workflow. Preserve the normal bank and benchmark exclusions.

## Review focus

- A recent filing may contain an old book. Check both dates and reject reversed chronology.
- A new reading may have reused an old image. Check both hashes.
- An amendment may repeat an approved page. Count its image once across the entire pool.
- Ineligible pages can change thresholds, recipes or statistics. Filter before aggregation and refuse undated packs.
- A missing review, conflicting dates, bad identifiers or future dates must never fill a short list.

## 1. Selection and integrity

- [x] Add failing tests in `tests/test_reviewed_library.py` using the existing synthetic corpus. Give images distinct bytes. Exercise swapped dates, duplicate approvals, edited files, blocked joint advisers, missing approvals and exact duplicate images. Run `.venv/bin/python -m pytest -q tests/test_reviewed_library.py`.
- [x] Add `review_candidates(root)` and a reviewed filter in `src/firm_memory/library.py`. Identify inputs by accession, exhibit and image, resolve only from the existing eligible records and check approved SHA-256 digests. Use the inclusive document window and require the filing to be available by the cutoff. Preserve known series boundaries.
- [x] Recheck the tests, run `tests/test_library.py` and `tests/test_pack.py`. Commit the selection with its tests.

Verified the first step after the expected missing-function failure and an excluded-image regression. The three test files passed 47 cases.

## 2. Command and replay

- [x] Add CLI tests for generating a pending review, refusal to overwrite and a strict build without a pack. Test malformed dates and incomplete options.
- [x] Add `library review` and `library build --reviews FILE --since YYYY-MM-DD [--as-of YYYY-MM-DD]` in `src/firm_memory/cli.py`. Document the local workflow. Use a separate output for every comparison.
- [x] Inspect the original public covers and interior pages, compare the retained examples against an older window and explain every drop. Run the full suite, obtain independent review and record limitations in the research queue. Commit the CLI and the separate results.

The command tests began with a missing subcommand. Independent review reproduced a duplicate joint filing, an overwrite risk and a permissive date parser. Six further failing tests covered these cases. The corrected checklist yielded 678 unique filing pages and zero entries while pending. The focused gate suite passed 58 cases. The full run passed 1,472 with eight skips and one expected failure. The merged extractor and library check passed 105 tests. See the [coverage record](../../research/reviewed-coverage.md).
