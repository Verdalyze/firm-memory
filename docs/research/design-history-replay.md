# Can a design memory follow a publication as it changes?

Exploratory replay, 22 December 2026. The most useful distinction here is between recognizing a supplied exhibit and advising on a blank slide. A recognizer can use the actual page. An agent drafting a new page needs a task description and admissible earlier evidence. Giving the recognizer the target page and reporting its accuracy as a generation result would leak the answer.

## Inputs and method

We revisited [the adviser series](adviser-template-history.md) and the [five Morgan Stanley fixed income presentations](design-editions.md). Public layout observations only. All originals were available. The 45 pages in 20 issues belong to four recurring series at three publishers. They support 36 later-page comparisons. Six recurring roles in each of four later Morgan Stanley books account for 24 of those comparisons. There are only four yearly transitions there. The three other series each have a single role. All 36 queries returned a prior in each primary arm. No slides generated or blind ratings collected.

Choose only strictly earlier issues from the same series. Within each candidate pool, select the observed page with highest sum of pairwise Jaccard overlap of text cells. Break ties toward the latest issue and then role name. Cross two filters, matching the reviewed page role and keeping just the last eligible edition. Deduplicate exact source digest and role pairs. The sampled books have one page per role. Issue numbers are sorted within each publication and cannot order observations across firms. Dates refer to editions, with no claim about internal adoption dates.

Text cells cover horizontal span extents at the vertical midpoint in the 15–90% height band. The grid normalizes each axis independently. This ignores chart shapes and can hide a canvas change. The body proxy is the most character-weighted font and half-point size in this band. A prominent annotation may dominate it. Heading match requires font tag, size to a tenth of a point and RGB. No exact matching claim for tracking, appearance or font availability.

## Morgan Stanley results

At 24 × 24, on the same 24 queries, the four methods gave the following results.

| Retrieval pool | Heading | Body proxy | Mean text-cell overlap |
|---|---:|---:|---:|
| All eligible history | 24 | 13 | .304 |
| Latest issue | 24 | 7 | .305 |
| Same role across history | 24 | 24 | .711 |
| Same role in latest issue | 24 | 24 | .735 |

Role and recency together added .023 overlap beyond their separate effects using rounded means. Same-role latest versus pooled history also improved overlap at 12 cells (.888 with role versus .622 pooled) and 48 (.627 versus .180). These resolutions reuse the same pages. The supplied role is manually verified, so the role hit rate after filtering is true by construction.

**Competing explanation**. On these intact books, just taking the same page index in the last issue also scores .735. Rotate the six earlier pages by one place and it drops to .213, with zero correct roles. Role labels still recover .735 if they travel with the page. Remove the matching role from the preceding edition and the role lookup abstains in 24 cases. Positional retrieval returns 20 wrong pages and abstains four times. This stress test restricts memory to one edition. In a full archive an explicitly dated older match might remain useful.

On ingestion, matching the supplied grid to the nearest previous one identified 23 of 24 roles even after rotation. With the role removed it chose a wrong page every time. An exploratory 0.50 similarity floor retained 20 correct, missed four and rejected all 24 absent cases at 24 cells. At 12 cells the same floor accepted 21 wrong matches when the right role was absent. At 48 it retained only 18 correct cases. Do not ship a universal similarity threshold.

## Revisiting the date rule

On six cybersecurity transitions, latest heading matched 4 times versus 2 for pooled history. The misses were the first sampled change to Segoe UI and the first change in weight. The previous edition cannot predict an unobserved redesign. On the five chemicals transitions both methods match 4 headings. Recent body type matches 2 versus 3 for history at 24 cells. The single transportation pair matches both.

For the five cybersecurity targets with two available predecessors the latest heading wins 4 to 2 against a two-edition lag. Exact origins win only 1 to 2. Two issues move the reported text box by 4.4 points. This can reflect font encoding. In chemicals the corresponding four comparisons give 4 to 3 for headings and 2 to 2 for origins. Do not promote a change in a PDF box to a permanent margin rule on this evidence.

The [heading probe](type-evidence.md) agreed on face and nominal size within 0.1 point after restoring page units for all 45 observations. Both native methods use PyMuPDF. They share potential errors. The separate raster location agreed on 40. Four earlier cybersecurity issues and the earlier portrait chemicals issue triggered review. Dropping all conflicting documents would disproportionately erase older templates.

## What an agent receives

The research helper `brief(events, "cyber", "cyber", 5)` returns a dated example pair, page numbers, file hashes, font, RGB, canvas, origin, body proxy, detector status and the changed fields. In this case Q1 2025 changes Segoe UI Light to Semibold at the same 20 points, color and origin. The Q4 2024 predecessor retains a review flag. No source text is needed for this comparison. An unknown role returns no example. The helper accepts an already scoped public set. It provides no tenant authorization or production endpoint.

For a unified memory, keep one history with distinct views for measured sources, manually reviewed examples and approved house decisions. Make view membership reversible. Keep the example and its predecessor available when a rule changes. Resolve permissions before retrieval. Restrict general rules to approved, time-bounded contexts. A public precedent cannot vote on a client's behalf. A revised slide cannot cast an extra independent vote. The [synthetic replay](memory-replay-audit.md) tests that last failure. For charts retain relationships and recheck local alignment as in the [Utz transfer](mark-transfer.md). Do not reuse absolute pixel boxes blindly.

## Replay and evidence

Run from the checkout. The 15 linked PDFs in adviser-template-history.md are numbered from zero in link order in corpus/research/design-history. The five local fixed income PDFs are type-26/ms22.pdf through ms26.pdf under corpus/research. The script stores observations and a sample agent brief in the ignored design-history directory. Use macOS for the optional sips ink check.

```sh
PYTHONPATH=src:. uv run --offline --no-project --with 'pymupdf>=1.25,<1.27' python -m scripts.design_history --check-ink
PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/test_design_history.py tests/test_type_evidence.py tests/test_mark_geometry.py
```

Research search on 22 December 2026 used “LongMemEval time aware indexing knowledge updates” and “LoCoMo long term memory temporal reasoning”. The first search response parser failed. We opened primary records directly. [LongMemEval](https://arxiv.org/abs/2410.10813) motivates separate update, temporal and abstention checks. [LoCoMo](https://aclanthology.org/2024.acl-long.747/) concerns extended conversations. Neither supplies a validated slide metric. Excluded conversational scores from design comparisons. All methods and thresholds here are exploratory. The first grid sweep preceded the reorder, missing-role, lag, heading and threshold checks. These are adaptive follow-ups.
