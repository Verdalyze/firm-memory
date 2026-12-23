# AUTO-bench: a registered benchmark for autonomous deck generation (arm 0)

Registered 23 December 2026, before any benchmark generation, render or reference measurement. One plumbing smoke
test was run first: one frame (SOHO1.1, Morgan Stanley profile, 16:9) generated and rendered to a scratch folder, to
check that the code runs. It produced no benchmark number.
- Code under test: `scripts/auto_bench.py` and `tests/test_auto_bench.py`, in the commit that adds this file.
- Split: `docs/research/protocols/AUTO-bench-split.json` (frozen in the same commit).
- Outputs (renders, plans, scores, reference): `<workspace>/firm-memory-auto/bench/` (outside the repo).
- No model calls. Every render uses `FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf`.

## The task the benchmark poses

The owner's target: a completely autonomous system using Firm Memory, not based on a past slide, that uses different
visuals, alternates between visual types, and manages space and compactness very well.

- **Input:** only source content frames (the slide specs behind wave 3 K's 478 frames, from `wave3_k.contents()`),
  grouped into decks of 8–15 frames per deal or filing, and a Firm Memory house profile (a bundled house style,
  calibrated as in wave 5 AG). No exemplar page, no real page of the target, no nearest-page grid.
- **Output:** one rendered page per frame, in deck order, as native .pptx and PNG, with the fictional firm
  "Kestrel Lane Advisory". No bank name or logo is drawn.
- **A config** is a page generator plus a deck chooser (see "How to call it"). A frame for which the generator
  returns nothing gets the **fallback**: the frame as written, drawn in the house profile. A frame whose fallback also
  fails to draw is a **missing page**.

## Decks and split (frozen)

- 55 contents in 6 content groups (the 478 frames are these 55 contents in 10 house/size frames). Groups follow the
  filing:
  - **dev:** `soho-a` (8), `soho-b` (10), `mix-2` (10);
  - **held-out:** `surgery` (9), `bumble` (10), `mix-1` (8).
- No filing appears on both sides. The swarm C drafts (v1, v2, s2…) and wave 2 G pages of one filing stay together.
- Two groups are not one deal: `mix-1` has 2 filings, `mix-2` has 4. The corpus has too few pages per filing for them;
  they are labelled as multi-filing books.
- Each group is drawn in 4 house profiles (Morgan Stanley, Goldman Sachs, Citi, JP Morgan bundled styles) at 2 sizes
  (letter 1056×816, 16:9 1600×900): **24 dev decks and 24 held-out decks**, 440 page-frames.
- The default (unstyled) house and the wave 2 G per-page auto profiles are left out: neither is one house for a deck.
- Page order inside a deck is the order in the split file (overview, valuation summary, peers, precedents, DCF where
  the group has them).
- **Use:** later arms tune on dev only. Their registered comparisons are on held-out.

## Measures

### Per page
- `form`: `deck.form_of` (football_field, bridge, mixed, chart, table, text), the classes wave 4 R coded on 12 real
  books.
- `kind`: the finer visual kind: "football field", or the sorted set of panel kinds (table, text, cards, columns,
  line, ring, timeline, bridge).
- `graph`: a football field, or any columns, line, ring, timeline or bridge panel. Cards are not graphs.
- `eligible`: the source frame admits a graph: it is one, or one of `compose.redrawn(slide, wide=True)` is one.
- `shape` (data shape): `data_shape(title, text)`.
  - First, a title keyword class, in this order: bridge, range (valuation summary), peer comparison, time series,
    composition.
  - Otherwise by counts: at most 3 numbers is text; at most 8 is single KPI; 4 or more distinct periods is time
    series; otherwise other.
  - The same rule runs on real pages (annotated title and text) and on our frames (title and every string in the
    spec).
- **Space (pixels, the same code on our PNGs and on real JPGs, read at 400 px wide).** The content band is 15%–90% of
  the page height. Ink is `min(rgb) < 215` or chroma `> 60` (fidelity's rule).
  - `fill`: share of content-band rows with ink.
  - `cover`: share of a 32×24 grid over the band with ink.
  - `band`: the tallest inkless run of rows in the band (lead, interior or tail), as a share of page height.
  - `mid_gaps`: interior inkless runs of at least 5% of page height.
- **Fit:**
  - `collisions`: `collide.collisions(xml, tables=True)`.
  - `overflow`: `wave4_w_fit.overflow`.
  - `n_sizes`: distinct font sizes set on the slide.
  - `min_pt`.
  - `least`: the smallest body size the renderer settled on, divided by the house body pt (W's `house_pt`).
  - `ok95`: least ≥ 0.95.
- **Compactness:** `numbers`, the count of digit groups (`\d+([.,]\d+)*`) in the drawn text. Real pages use the same
  regex on their annotated text.
- **Exactness:** `invented`, the count of number tokens drawn that the source frame does not hold. This uses
  `wave5_ag.foreign` on the drawn text; footnote markers 1–3 and same-value matches are allowed.

### Per deck
- **Variety:**
  - distinct forms and distinct kinds;
  - Shannon entropy of forms (bits);
  - longest run of one form;
  - graph share of pages;
  - share of graph-eligible frames drawn as a graph.
- **Appropriateness:**
  - practice share: the mean, over pages, of P(real form | shape) from the practice table;
  - modal agreement: the share of pages whose form is the real modal form for their shape.
- **Space:**
  - mean fill and cover;
  - largest band (mean and max);
  - total mid-page gaps;
  - pages with a collision;
  - pages with an overflow.
- **Type:** mean sizes per page, min pt, least (min) and share ≥95% house type.
- **Compactness:** median numbers per page, and pages per frame (rendered pages / frames; continuation pages
  count, missing pages lower it).
- Fallback pages, missing pages and invented numbers.

### Pooled, per split
Deck means of the deck measures, plus page-pooled measures:
- forms and kinds;
- graph pages and graph-eligible pages;
- median and 90th percentile band, and pages with band > 0.15 (`house.MAX_GAP`);
- mid-gap pages;
- collision and overflow pages;
- median sizes per page;
- median least and share ≥95%;
- numbers per page quartiles;
- invented numbers.

## Real-bank reference (from data, split held-out)

- **Source:** every annotated page of the EDGAR corpus (`corpus/edgar/*/*/*.json` with an image). Furniture (cover,
  disclaimer, agenda, contents, divider) is left out by wave 4 R's `form_of`.
- **Split:** filings split by `sha1(accession) mod 2` into a **fit** half and a **check** half.
- **Practice table:** P(form | shape), built on the fit half only.
  - Its held-out quality is reported on the check half: the modal agreement and mean P(form | shape) of real pages,
    pooled and per shape.
  - This is the ceiling a generator can expect on the appropriateness measures.
- **Compactness reference:** quartiles of numbers per page on check-half pages.
- **Space reference:** fill, cover, band and mid_gaps quartiles on 240 check-half pages (the first 240 by
  sha1(path)).
- **Graph reference:** the graph share and form mix of check-half pages.
- **Known limits:**
  - Real-page text is a model transcription of the image, so number counts are approximate.
  - Real pages carry bank furniture (logos, stamps) that our pages draw differently.

## Baseline config ("best" = wave 5 AG best)

- **Generator:**
  - `house.calibrate(house.teardown(load_style(h), auto=False))`;
  - `compose.distinct(k=4, wide=True, balance="stretch", limits=STRICT+tables)`;
  - picks with their balanced style and options.
  - Conventions are off, since they are advisory and never change a pick. The notes anchor applies to auto profiles
    only, so it is not used here.
- **Chooser:** `deck.choose(skeleton=True, exempt_parallel=False)`, one pick per page.
- **Fallback:** as defined above. Continuation is off, as in AG's final sweep (D1).

## Validity bars (the benchmark is registered as usable if all hold)

- **V1.** 0 invented numbers on every baseline page.
- **V2.** The metric code is deterministic. Re-scoring the same renders gives identical numbers, checked by
  running `score` twice.
- **V3.** The practice table's check-half modal agreement is reported per shape. A shape with fewer than 20 fit-half
  pages is flagged as weak; appropriateness on it is reported but not used as a bar by later arms.
- **V4.** The golden renderer test and the full suite pass.
- **V5.** I look at the rendered pages of at least 4 held-out decks (Read the PNGs) and note where the pixel space
  measures disagree with the eye.

## Baseline predictions (registered; reported, not bars)

From AG and the Codex note that graphs never reached ranking:
- **P1.** Held-out graph share of pages ≤ 0.35, mostly football fields. Graph-eligible frames drawn as a graph:
  ≤ 0.40 outside the football-field group.
- **P2.** Fallback pages ≥ 30% of held-out page-frames (AG: 214 of 478 frames had no valid layout).
- **P3.** Median distinct forms per deck ≤ 3. Longest run ≥ 4 in more than half of the decks.
- **P4.** Median numbers per page below the real check-half median.
- **P5.** At least a quarter of held-out pages have band > 0.15.

## How later arms compare

- **Primary:** held-out pooled measures against this baseline. The paired unit is the deck (24 held-out decks);
  use a sign test on per-deck differences.
- An arm registers in its own protocol which measures it targets and its bars.
- An arm must not change the split, the measures or the reference. Any change goes in a dated amendment here.

## How to call it

```
env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
  uv run python scripts/auto_bench.py reference          # once
env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
  uv run python scripts/auto_bench.py run --config NAME --split heldout \
  [--generator module:function] [--chooser module:function]
```

- `generator(slide, house, size) -> [{"slide", "score", "sig", "style", "opts"}]`. Return [] to take the fallback.
- `chooser(pages) -> [index per page]`, with pages as `deck.choose` takes them.
- Runs resume from `OUT/<config>/gen.jsonl`. Scores go to `OUT/<config>/score-<split>.json`.

## Amendment 1 (23 December 2026, after the first baseline run)

Written after baseline data existed. Nothing above is edited; these changes apply from this date.
- **Axis tick labels are not data.** The football field draws scale ticks (shapes named "Tick …", e.g. "7.00",
  "10.00") that are derived from the axis, not from the frame. The first scoring counted them as invented numbers
  (14 dev, 11 held-out tokens, all ticks; checked page by page). `invented` now drops one copy of each tick label
  (`tick_text`, `_without`) before `wave5_ag.foreign`. The tick count is reported per page as `axis ticks`.
  `numbers` (compactness) still counts them, since real-page transcriptions include axis labels.
- **Output names.** A content id with a dot (SOHO1.2) lost its tail in `with_suffix`. Page files are now named with
  dots and colons replaced by "-". No page was ever read under a wrong name (the first run crashed before rendering),
  but the first set of renders was deleted and redrawn.
- **Chooser crash.** `compose.difference` failed on a page with an empty signature (a football field whose
  signature has no blocks, lead None). It now compares leads directly when either is None, and reads `exhibits` with
  `.get`. This changes no comparison between two non-empty signatures.
- **Reference location.** `reference.json` is written to `firm-memory-auto/reference.json` (the parent of `bench/`),
  not inside `bench/`. Left as is.
- **V3 flag.** Shapes with fewer than 20 fit-half pages: bridge (8) and range (16). Range is the largest held-out
  shape (81 of 176 pages, mostly the bumble group), so held-out appropriateness rests mostly on a weak row.
