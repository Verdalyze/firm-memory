# AUTO-bench: baseline for autonomous deck generation (arm 0)

Protocol: [AUTO-bench](protocols/AUTO-bench.md) (registered before data; Amendment 1 added after the first run).
Split: [AUTO-bench-split.json](protocols/AUTO-bench-split.json). Outputs (renders, plans, scores, sheets):
`<workspace>/firm-memory-auto/bench/best/`. Reference:
`<workspace>/firm-memory-auto/reference.json`. No model calls ($0).

## What it is
- **Input:** source frames only (wave 3 K contents) in 6 content groups. Each group is drawn in 4 bundled house
  profiles (calibrated) at 2 sizes, which gives 24 dev decks and 24 held-out decks.
- **Output:** one page per frame, with no exemplar page and the fictional firm "Kestrel Lane Advisory".
- **Measures:** variety, appropriateness against a bank-practice table built from the EDGAR corpus (fit half), pixel
  space, type and compactness, against real-page references from the check half.

## Validity bars
| Bar | Result |
|---|---|
| V1: 0 invented numbers | **Holds after Amendment 1.** The first scoring flagged 25 tokens, and all were football-field axis ticks. |
| V2: deterministic | **Holds.** Re-scoring gives a byte-identical score file. |
| V3: practice table per shape | Reported below. Bridge (8 fit pages) and range (16) are weak. |
| V4: golden and full suite | **Holds:** 1392 passed, 8 skipped. |
| V5: renders looked at | 5 held-out decks (sheets in `bench/best/sheets/`). Notes below. |

## Real-bank reference (EDGAR corpus, filings split by hash)
- **Pages:** 1164 fit, 509 check (furniture left out).
- **Practice table, modal form per shape:** table for peer, time series, composition and other; football field for
  range; bridge for bridge; text for text and single KPI.
- **Held-out quality on check pages:**
  - modal agreement 0.517;
  - mean P(form | shape) 0.353;
  - modal agreement by shape: text 0.87, single KPI 0.69, range 0.58, time series 0.51, other 0.51, peer 0.44.
- **Check-page form mix:**
  - table 233, mixed 91, chart 91, text 56, football field 24, bridge 14;
  - graph share 0.43.
- **Numbers per page:** p25 37, median 73, p75 123.
- **Space (240 check pages):**
  - fill median 0.82 (p25 0.66);
  - cover median 0.57;
  - largest band median 0.040 (p75 0.084);
  - mid gaps median 0 (p75 1).

## Baseline (config "best" = wave 5 AG best)
| Measure | Dev (24 decks) | Held-out (24 decks) | Real (check) |
|---|---|---|---|
| Frames / pages drawn | 224 / 202 | 216 / 176 | |
| Fallback pages (frame as written) | 81 | 61 | |
| Missing pages (nothing draws) | 22 | 40 | |
| Pages per frame (deck mean) | 0.904 | 0.815 | |
| Distinct forms per deck (mean; median) | 2.63; 3 | 2.33; 2.5 | |
| Distinct kinds per deck (mean) | 4.17 | 3.38 | |
| Form entropy, bits (deck mean) | 1.03 | 0.95 | |
| Longest run of one form (deck mean) | 4.0 | 3.63 | |
| Decks with longest run ≥ 4 | 13/24 | 10/24 | |
| Graph share of pages (deck mean) | 0.357 | 0.431 | 0.43 |
| Graph pages (pooled) | 66 (21 football field) | 86 (56 football field) | |
| Graph-eligible pages drawn as a graph | 0.42 | 0.652 (0.63 without bumble) | |
| Form mix | table 136, mixed 38, FF 21, chart 6, bridge 1 | table 90, FF 56, mixed 30 | see above |
| Practice share, mean P(form\|shape) (deck mean) | 0.442 | 0.470 | 0.353 |
| Modal agreement (deck mean) | 0.686 | 0.674 | 0.517 |
| Fill (median) | 0.722 | 0.752 | 0.82 |
| Cover (median) | 0.562 | 0.508 | 0.57 |
| Largest band (median; p90) | 0.031; 0.249 | 0.031; 0.129 | 0.040; – |
| Pages with band > 0.15 | 31 (all fallback) | 15 (all fallback) | |
| Pages with a mid gap (≥5% of height) | 32 | 37 | about a quarter or more (p75 = 1) |
| Collision pages / overflow pages | 0 / 7 | 14 / 0 | |
| Type sizes per page (median) | 6 | 7 | |
| Smallest type drawn (pt) | 4.55 | 5.5 | |
| Share of pages ≥ 95% of house type | 0.653 | 0.636 | |
| Numbers per page (p25 / median / p75) | 78 / 110 / 144 | 84 / 97 / 116 | 37 / 73 / 123 |
| Invented numbers | 0 | 0 | |

Per-deck rows, form sequences and page measures are in `bench/best/score-all.json`.

## Registered predictions (reported, not bars)
- **P1: wrong.** Graph share ≤ 0.35 and eligible-as-graph ≤ 0.40 were predicted. Held-out graph share is 0.43 (deck mean) and 0.49 pooled, but 56 of the 86 graph pages are football fields. Outside bumble, 0.63 of graph-eligible frames were drawn as a graph. Most of those are football fields (in surgery and mix-1) and columns+table "mixed" pages. No held-out page is a pure chart, and none is a text page.
- **P2: just missed.** 61/216 = 28% of held-out frames took the fallback, against the predicted ≥30%. Another 40 frames drew nothing at all, so 47% of held-out frames have no generated page.
- **P3: half held.** The median of distinct forms per deck is 2.5, which meets ≤ 3. But only 10 of 24 decks have a run of ≥ 4, so "more than half" did not hold.
- **P4: wrong in direction.** Our pages carry more numbers than real ones: a held-out median of 97 against 73 on real pages. That is consistent with the owner's "dense, not sparse" preference. Real-page counts come from model transcriptions and may be low.
- **P5: wrong.** Only 15 of 176 held-out pages (8.5%) have a band > 0.15. Every page with a band that large is a fallback page: generated pages have none, on dev or held-out.

## What the baseline says (for the arms that follow)
1. **Coverage is the first problem, not variety.** 101 of 216 held-out frames have no generated page.
   - **Goldman Sachs letter (1056×816):** the profile cannot set many subtitles on one line. `measure` fails with
     "text does not fit 9.28in x 0.35in". On that profile, bumble draws 0 of 10 pages, mix-1 1 of 8 and soho-b 1 of 10.
   - A subtitle that wraps or shrinks would recover most of these. That is a cheap first fix for a later arm, tuned
     on dev.
2. **Alternation is narrow.** Held-out decks use about 2–3 forms out of table, football field and mixed. No held-out page is a pure chart, text, bridge or cards-only page. Real check pages show 18% charts and 11% text. The longest-run measure is held down mostly because frames differ, not because the chooser alternates.
3. **Modal agreement rewards tables.** We score above real pages on it (0.67 against 0.52) because the table is the modal form for most shapes. An arm that alternates more will lose modal agreement even when it is right. Use practice share and the form mix against the real mix, not modal agreement, as the appropriateness target.
4. **Space:**
   - Generated pages have no large empty band.
   - Mid-page gaps remain (37 held-out pages), and fill is below real pages (0.75 against 0.82).
   - Stretched sparse tables (e.g. a 2-row peer table balanced over the page) measure low fill, which matches the eye.
5. **Type:**
   - 6–7 sizes per page, and about 36% of pages below 95% of house type.
   - Smallest type 4.55 pt on dev.
   - This is where the owner's "fewer type sizes" hint applies.
6. **The bumble group is ten drafts of one football field.**
   - It is legitimate as content (range shape, where the football field is the modal form).
   - Variety measures on it are capped by the content. Report held-out with and without it.

## V5: renders I looked at (held-out)
- **surgery@morgan-stanley@1600:** two football fields, then a precedents table and DCF pages.
  - Pages are full; the measures agree.
  - The DCF pages vary panel arrangement (cards, column chart + table, labelled grids), but `form` calls most of
    them "table". The finer `kind` captures the difference.
- **bumble@citi@1056:**
  - The football fields alternate with ranges-table pages (table + reference-price cards + implied metrics).
  - Pages are dense with no empty band; the measures agree.
- **mix-1@jp-morgan@1600:** EV-COMPS (fill 0.33) and EV-PREC-v1 (0.59) are stretched sparse tables that look half
  empty. The measures catch them.
- **mix-1@goldman-sachs@1056:** one page out of 8. The right half of its lower table is empty. Cover (0.51) catches
  this; fill (0.82) does not.
- **Disagreement with the eye:**
  - Fill counts a row as inked if any pixel is, so one wide table row hides an empty right half. Read fill together
    with cover.
  - Light grey hairlines are not ink, so a stretched table measures emptier than it looks. Here the eye agrees
    with the measure.

## How to run
```
cd <repo or worktree>
env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
  uv run python scripts/auto_bench.py reference                     # once (~2 min)
env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
  uv run python scripts/auto_bench.py run --config NAME --split heldout \
  --generator MODULE:FUNC --chooser MODULE:FUNC                    # default config "best" = this baseline
env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/auto_bench.py score --config NAME --split all
```
Note: `run --split all` writes `score-all.json`; dev and held-out are pooled separately inside it.
