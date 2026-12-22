# HOR-r3 dense compose: re-compose after copy cleaning, with side commentary columns (registered)

Registered 22 December 2026 on branch `hor-r3-dense-compose`, made from `hor-r3-base` (9b8ab15: `research/benchmark-validity`
plus every r1 and r2 head-of-research branch). The code under test (commit 3bc4fd9) is written and unit-tested. This
file is committed before any "after" page, any sweep with the new options and any new fill call. Owner answers are
not opened.

- **Code** (opt-in; defaults unchanged, golden test green):
  - `compose.candidates(dense=True)`: a football field's own side column is kept, and a reference table or strip
    table that goes to the side stacks under it instead of replacing it.
  - `compose.redrawn(dense=True)` / `as_ranges_table(keep_side=True)`: the ranges-table redraw keeps the side column.
  - `compose.distinct(dense=True)`: the above, plus a preference: a layout whose first row is a bullets panel alone, of
    short bullets (every bullet ≤ 150 characters), above other rows (`notes_row`) is kept only when no other layout
    of the frame is valid (`_prefer_side`). No frame can lose its last valid layout through this.
  - `generate.add_fill(side=True)`: a football field takes the fill's commentary column and its assumption box in a
    right side column, even beside a strip or a reference group, stacked under any column of its own.
  - `generate.short_firm`: "Kestrel Lane Advisory" becomes "Kestrel Lane" in the source line and footnotes only.
  - `generate.replan(options, compose, need)`: compose each option in order; stop at the first with ≥ `need` picks,
    else take the one with the most picks (earliest on ties).
- **Driver:** `<workspace>/firm-memory-hor/r3-dense-compose/hor_r3.py`, outside the
  repo, with every output.
- **Models:** `claude-sonnet-5-5` through `llm.ask`, at most 120 calls, for fills only. `claude-opus-5-5` as the second
  blind band rater, at most 30 calls. Every call is logged with its cost.
- **Renders:** `FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf`. Centring stays off everywhere.

## Hypothesis

r1's fill missed its density bar because the football-field and valuation-summary contents could not take a side
column beside their strip or reference group, and because short commentary placed as a full-width first row spread
the page into bands. r2's copy pass lost frames because it dropped content without re-planning. Allowing the side
column, preferring it over a full-width first row of short bullets, and re-composing after every copy removal lifts
the short-set median ink ratio from 0.626 to ≥ 0.80 of the matched real pages and recovers the lost frames, with 0
invented numbers.

## Inputs (reused, no new model call unless stated)

- K's 478 frames (`wave3_k.contents()`, 55 contents, bank names scrubbed).
- Clean slides and clean fills from `r2-clean-copy/clean/<content>.json` (`slide`, `fill`): r2's copy pass is ON.
- **One new fill:** MQ-DCF-v1 had no valid fill in r1 (the number check rejected "Q4"). It gets one new `make_fill`
  (one call plus at most one repair) with the r1 prompt. The fill must pass `check_fill`. Items that admit missing
  data or are boilerplate (r2's checker, `COPY_ADMITS` / boilerplate keywords) are counted as failures and reported,
  then removed by `clean_fill` as for every other fill. No other fill is regenerated.

## Variants per content (each passed through `copy_repair` last)

- `clean`: the r2 clean slide.
- `clean-short`: `short_firm(clean)`, only if it differs.
- `fill`: `add_fill(clean, clean fill, side=True)`, only if the clean fill has any item.
- `fill-short`: `short_firm(fill)`, only if it differs.

## Arm (one, the policy)

Every variant is composed with AG's best configuration (`wave5_ag.ARMS["best"]`: calibration, anchor, `wide=True`,
`balance="stretch"`, `limits=TABLES`, conventions) plus `dense=True`, k = 4. Per frame, `replan` with:
- **short-set frames** (r1's `short.json`: the 8 centring-rescue frames plus 12 K frames): order
  `fill, fill-short, clean, clean-short`, `need = 1`;
- **every other frame:** order `clean, clean-short, fill, fill-short`, `need = 2`.

The frame's pages are the chosen option's picks. All tried options are logged.

## Measures and baselines

- **Density** (as r1): `fidelity.features(png)["ink"]` of the first pick, rendered by LibreOffice at the frame's width,
  over the median ink of the same filing's real pages of that bank (r1's `density.json` `real` values). Before =
  r1's policy pages (median 0.626, n = 18). Frames with no page are listed and left out of the median.
- **Bands** on the 20 short-set after pages:
  - me, on before | after | real contact sheets, counting a page as banded if it shows a visible empty horizontal
    band between exhibits or under the title, wider than about a body line pair;
  - **Opus, blind:** each page alone, shuffled with controls (4 real pages from r1's pairs and r1's two banded after
    pages SOHO3.1@6 and @8), one call per image, asked whether the page shows a visible empty horizontal band in the
    body. It is not told which pages are ours. ≤ 30 calls.
- **K counts** on the 478 frames: zero-valid, ≥ 2 picks, choice of form; frames lost vs r1's policy.
- **Copy tells:** `copy_check` primary tells on the first pick of each frame, as r2. Denominator: the 283 pages with a
  primary tell under r1's policy; a page with no pick after counts as not cleared.
- **Numbers:** `wave5_ag.foreign(pick, source)` on every pick of every chosen option, where the source is r1's slide
  for that content with r1's scrubbed fill added the same way (`add_fill(..., side=True)`); every number of every
  clean fill must be among its own quote's numbers (`check_fill` on the raw fill, as r2).

## Success bar (all must hold)

1. On r1's 20-frame short set, the median ink ratio after is **≥ 0.80** (from 0.626).
2. Of the 20 short-set after pages, **≤ 2** show a visible band by my eye, **and ≤ 2** by the Opus rater.
3. K counts with the copy pass on: zero-valid **≤ 169**, ≥ 2 picks **≥ 192**, choice of form **≥ 135**, and **0**
   frames lost vs r1's policy.
4. Copy tells: **≥ 95%** of the 283 pages have no primary tell after.
5. **0** foreign number tokens on all drawn pages; every fill number in its own quote.
6. Golden test and full suite green, after merging `research/benchmark-validity` and `hor-r3-base` again.

## Checks and outputs

- I read the before | after | real sheets for all 20 short-set frames and for at least 10 gained frames before any
  visual claim. Gained frames: zero picks under r1's policy and ≥ 1 after; if fewer than 10, frames whose picks rose
  from 1 to ≥ 2 fill the sample. Seeded `random.Random(20261225)`.
- `manifest.json` as `[{page, ours_png, real_png}]` for r1's 17 proxy frames (r2's set). Board 4's Q transcription
  pages are drawn without compose and the fill, so this change does not touch them.
- Outputs in `firm-memory-hor/r3-dense-compose/`: driver, `fills/`, `sweep/policy.jsonl`, `density.json`,
  `stats.json`, `bands.json`, sheets, `manifest.json`, `calls.jsonl`, `usage.jsonl`.

Results are appended below this line only. Negatives are reported.
