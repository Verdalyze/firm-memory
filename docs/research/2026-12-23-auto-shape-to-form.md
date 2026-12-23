# AUTO-shape-to-form: a bank-practice prior on visual form by data shape (results)

- **Protocol:** [AUTO-shape-to-form](protocols/AUTO-shape-to-form.md). It was registered before data. Amendment 1 fixed the weights on dev before held-out was run.
- **Benchmark:** [AUTO-bench](2026-12-23-auto-bench.md).
- **Outputs:**
  - `<workspace>/firm-memory-auto/bench/sf-*` holds the plans, renders and scores.
  - `<workspace>/firm-memory-auto/shape-to-form/` holds the check table, the compare files and the before/after sheets.
- **Spend:** no model calls, $0.

## What was built
- **The prior.** P(form | shape) is learned from 1164 EDGAR bank pages (the fit half).
  - A valuation range is a football field 81% of the time.
  - A time series is a table 42% of the time, a chart plus a table 27%, and a chart 17%.
  - The arm is scored against the **check half** (509 pages), which the prior never saw.
- **`deck.choose` change (opt-in).** A page may carry `"prior": {form: value}`. A `weights["prior"]` adds weight × value for the chosen form. Without that weight nothing changes. The golden test and the full suite pass (1402 passed, 8 skipped).
- **Two choosers** (`scripts/auto_shape_form.py`). Both choose only among the baseline's own candidates, so pages drawn, fallbacks and missing pages are identical by construction.
  - **mode** (w 0.1): rewards the most common bank form for the page's shape.
  - **mix** (w 0.2): sets quotas per deck, so that each shape's forms follow bank frequencies. Forms then alternate where banks alternate.

## Held-out results (24 decks, run once; 23 decks have pages)
| Measure | Baseline | mode (w 0.1) | mix (w 0.2) |
|---|---|---|---|
| Pages changed / drawn | – / 176 | 11 / 176 | 28 / 176 |
| **A1** practice share, check table (deck mean) | 0.431 | **0.452** (+0.021) | 0.462 (+0.032) |
| Decks A1 up / down / tied; sign p | | 8 / 0 / 15; **p 0.004** | 8 / 4 / 11; p 0.19 |
| **A2** TV distance to the check mix (lower is better) | 0.275 | 0.280 (worse) | 0.296 (worse) |
| Practice share, fit table (circular, reported) | 0.499 | 0.525 | 0.552 |
| Distinct forms per deck (mean) | 2.33 | 2.33 | 2.42 |
| Form entropy (bits) / longest run | 0.95 / 3.63 | 0.91 / 3.63 | 1.03 / 3.17 |
| Graph share (deck mean) | 0.431 | 0.437 | **0.537** |
| Form mix (table / FF / mixed) | 90 / 56 / 30 | 89 / 62 / 25 | 70 / 72 / 34 |
| Pages with a mid gap | 37 | 40 (+8%) | 34 |
| Share of pages ≥ 95% of house type | 0.636 | 0.602 (−0.034) | **0.540 (−0.096)** |
| Fill / cover (median) | 0.752 / 0.508 | 0.769 / 0.499 | 0.813 / 0.493 |
| Invented numbers | 0 | 0 | 0 |

On dev, mode gave A1 +0.018 (p 0.004) and mix +0.060 (p 0.0001). A2 got worse for both. Amendment 1 has the full dev sweep.

## Against the registered bars
- **H1 (mode): passes, narrowly.**
  - A1 is up 0.0214 against a bar of 0.02, with sign p 0.004.
  - The guards hold, but two are near their limits:
    - mid-gap pages rose 8% against a 10% limit;
    - the share of pages at ≥ 95% of house type fell 0.034 against a 0.05 limit.
- **H2 (mix): fails.**
  - A2 rose instead of falling.
  - G4 fails: the share at ≥ 95% of house type fell 0.096.
  - The graph share guard held: graph share rose 0.11.
- **Registered predictions:**
  - P1 (mode lowers graph share): wrong in direction. Graph share went from 0.431 to 0.437, because range frames turned into football fields while some DCF pages lost their chart.
  - P2 (few pages change, A1 effect < 0.05): held.
  - P3 (space and type move by noise only): did not hold for mix, which lost type size on its chart pages.

## What I saw on the sheets (all changed held-out pages, read as PNGs)
- **Range frames, table to football field (both arms):** the page becomes a graph with the same numbers, and the page stays full. This is the clearest gain, and it matches bank practice.
- **DCF frames, mixed to table (mode, and part of mix):** the column chart is lost.
  - Some after-pages look worse. In surgery@goldman-sachs@1600 CV-DCF-v2-s2, the table-only page leaves an empty lower right.
  - In surgery@jp-morgan@1056 and citi@1056 MO-DCF-v2, the table-only layout leaves a gap above the bridge block.
  - The prior is right on average (banks draw DCF build pages as tables more often), but here it trades away a fuller page.
- **DCF frames, table to mixed (mix):**
  - The chart fills the band that the table-only page left empty.
  - The pages look denser and closer to a bank page.
  - The type gets smaller, which is the G4 loss.
- Overall, mix's pages alternate more visibly than mode's, which is what the owner asked for. It pays in type size. It also loses on A2, because A2 is driven by the range row.

## Verdict: partial
- **Supported by the registered rule.** H1 passes, so by the protocol's verdict rule the arm is supported.
- **Why I report it as partial:**
  - The effect is small: 11 of 176 pages changed.
  - It only just clears the size bar.
  - The independent mix measure (A2) moves the wrong way in both arms, on dev and on held-out.
  - Mode trades some charts for tables where the table page is visibly emptier.
- **Limits on the prior itself:** the bank-practice prior chooses well between forms that already exist, but it cannot create forms.
  - On held-out, only about 58 of 216 frames are offered two forms at all.
  - No held-out frame is offered a pure chart or text form.
  - For real alternation, the bottleneck is still the generator: graphs fail the layout rules before ranking, as the Codex note found. The chooser is not the bottleneck.

## Known weaknesses
- **The range row is weak.** It rests on 16 fit and 19 check pages, and the two halves disagree (football field 0.81 vs 0.58). That is most of the A2 movement, and held-out is half range pages (the bumble group).
- **The taxonomy is coarse.** Shape comes from title keywords and number counts, and form uses six classes. There is no line-vs-columns distinction and no finer "which chart for which series" prior.
- **A1 rewards the modal form.** An arm that alternates more, like mix, is capped by it. A2 is the fairer measure of alternation, but it is noisy with this little data.
- **The weights were tuned on 24 dev decks** that share the same 4 houses as held-out.
- **The sheets were made with Pillow** through `uv run --with pillow` (a scratch script). They are not reproducible from the repo.

## Verifier (adversarial check, 23 December 2026)
Branch `worktree-wf_ec7d706d-b77-7`, reset onto this arm's head `a635214`. No model calls. Outputs under
`<workspace>/firm-memory-auto/bench/vf-*` (fresh re-runs) and `shape-to-form/verifier/` (10 before/after pairs).

**What holds**
- **Order.** Protocol `c48c85d` (09:25) is committed before any arm output. Amendment 1 (weights) is in `8570292` (09:34:17); the held-out plans are written after it (mode 09:34:45, mix 09:35:35). The protocol body is unchanged; the amendment only appends. The protocol says openly that the held-out candidate sets were tabulated before it was written.
- **Re-run.** I re-ran both held-out configs into new folders (`vf-mode-w0.1`, `vf-mix-w0.2`). The picks are identical to the worker's on all 176 pages. Every number in the held-out table reproduces: A1 +0.0214 / +0.0318, sign p 0.0039 / 0.19, A2 0.280 / 0.296, mid gaps 40 / 34, ≥95% type 0.602 / 0.540, graph share 0.437 / 0.537.
- **Suite and opt-in.** Full suite: 1402 passed, 8 skipped. The golden byte-identical renderer test passes. `deck.WEIGHTS` has no `prior` key, and `_value` adds 0 without it. A test checks that the `prior` key is ignored unless a weight is given.
- **Numbers.** On every changed page, no number is invented (0 to 0). No number is dropped either: source numbers missing from the page are 8 → 8 (mode) and 18 → 18 (mix). All of them are range pages that were already missing the same numbers in the baseline.

**What does not hold, or needs rewording**
1. **About 40% of mode's A1 gain comes from deleting charts.** Mode makes 11 moves:
   - 6 range pages go from table to football field;
   - 4 time-series DCF pages go from mixed to table;
   - 1 precedent page goes from mixed to table.

   Without the range pages, mode's A1 gain is +0.013, below the 0.02 bar. The rest comes from taking charts off pages, because a table is the most common bank form for time series (0.51 in the check table). So A1 rewards the most common form, which works against variety. Mode's net graph change is +1 page (6 gained, 5 lost). The registered rule still says H1 passes. But for the owner's goal (alternating visuals), mode is close to neutral.
2. **The mix G4 failure is mostly an artifact of the measure.** Football-field pages have an empty `used` list, so the bench's `ok95` marks every football field as failing. Converting 16 tables to football fields therefore costs 16 / 176 = 0.091 of G4 by itself. Mode's −0.034 is exactly its 6 football fields. On pages where body type is measured, the ≥95% share is 0.933 (baseline), 0.922 (mode, −0.011) and 0.905 (mix, −0.028). Mix is inside the 0.05 guard on that basis.
   - This also corrects the results doc. The doc says type gets smaller on table-to-mixed DCF pages, but those pages stay at 1.0 of house size.
   - The real type losses are elsewhere:
     - two mixed-to-table pages: surgery@morgan-stanley@1056 MO-DCF-v2 drops to 0.74, and surgery@citi@1600 MO-DCF-v2 to 0.78. On both, the assumption rows render visibly tiny.
     - one football field: bumble@morgan-stanley@1056 GS-FF-v2-s4 at 0.84.
   - The measure is blind in the other direction too. The small grey "basis" captions on every football field are not counted.
   - Mix still fails H2, because A2 gets worse (+0.022).
3. **Type sizes per page go up.** Each football field brings 7–9 type sizes against 4–7 for the table it replaces. The mean per page rises from 6.28 to 6.36 (mode) and 6.49 (mix). The owner prefers fewer, and no guard covers this.
4. **The mix chooser moves charts around rather than adding them.** In surgery@morgan-stanley@1056, mix takes the chart off MO-DCF-v2 and puts one on G:LE-DCF. Of its 28 changes, 24 move toward a graph and 4 away from one.

**Renders I read** (10 pairs, `shape-to-form/verifier/00–09.png`)
- **Clear gains:**
  - Table to football field (bumble@citi@1056 GS-FF-v2 and bumble@morgan-stanley@1056 GS-FF-v2-s4). The numbers are the same and the page is full. The basis captions are very small.
  - Table to mixed (surgery@goldman-sachs@1056 CV-DCF-v2-s2 and mix-1@jp-morgan@1600 MQ-DCF-v2). The chart fills the empty band, with no overlap.
  - G:LE-DCF on surgery@morgan-stanley@1056 also gains a chart. Its card labels are smaller.
- **Clear losses:**
  - Mode on surgery@goldman-sachs@1600 CV-DCF-v2-s2: the chart is gone and the bottom half of the page is empty.
  - Mode on mix-1@citi@1600 EV-PREC-v2.a (fill 0.86 to 0.50): the bar chart is gone, and the table is stretched with very tall rows.
  - Mix on the two MO-DCF-v2 pages above: the chart is gone and the type is tiny.
- **Neutral:** mode on surgery@morgan-stanley@1056 MO-DCF-v2. The chart is gone, but the page stays full.

**Verdict: partly holds.** The figures reproduce exactly. The arm is opt-in and safe, and draws no invented or dropped numbers. The H1 pass is real by the letter of the rule, but its improvement is not visible: much of it comes from replacing charts with tables, which is the opposite of the owner's goal. The football-field and table-to-mixed moves are a visible gain. A variant that only allows moves toward a graph form (24 of mix's 28 changes) looks like the useful part. It is untested here and would need its own protocol. G4 should count football-field label type before it is used as a guard again.
