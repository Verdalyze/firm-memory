# AUTO-alternation: why graphs lose, and a deck-level form planner

Protocol: [AUTO-alternation](protocols/AUTO-alternation.md). It was registered before any arm data. Amendment 1 was written after the dev diagnosis and tuning, before the held-out run. Benchmark: [AUTO-bench](2026-12-23-auto-bench.md).

Outputs are outside the repo, in `<workspace>/firm-memory-auto/alternation/`:
- `diagnose.json` and `diagnose.log`;
- `targets.json`;
- `plan/`, the arm's run (`bench/plan` is a symlink to it);
- `compare.txt`;
- `sheets/`.

No model calls were made ($0).

**Verdict: not supported.** All three held-out hypotheses move in the arm's favour, but none reaches p ≤ 0.05. Every non-inferiority bar holds. On held-out, 19 to 20 of the 24 decks are tied, because the candidate pools give the planner almost nothing to choose between. The limit is the pools, not the chooser.

## Part A: why graphs lose (dev, 224 frames)

| Stage | Frames |
|---|---|
| Not graph-eligible | 48 |
| Graph candidates built, **all rejected** by the rules | 91 |
| — of which nothing of any form is valid (the frame falls back) | 84 |
| Graph valid but not among the k=4 picks | **0** |
| Graph picked, a non-graph chosen by the deck chooser | 26 |
| Graph chosen | 59 |

- **Rules, not scoring.** 85.5% of the 25,452 graph tries fail on fit (text does not fit its box), against 44.6% of the 5,754 non-graph tries. Only 1.2% of graph tries are valid, against 7.8% of non-graph tries.
  - Where every graph fails, the main reason is fit on 76 of 91 frames, stretched tables on 8 and type size on 7.
  - Typical messages:
    - a chart placed beside a table makes the panel row too wide (`panel row [...] does not fit`);
    - a redraw adds a panel beyond the spec's panel limit (CITI14: `a tables slide has 1 to N panels`).
- **Scoring is not the cause.** On the 60 frames where a graph and a non-graph are both valid, the graph has the higher score on 31. The mean gap is −0.011: the fill term costs the graph 0.012 and the band term gives back 0.007.
- **The chooser costs a little.** On 26 frames a graph was picked but not chosen. The score gaps run from 0 to 0.106 and are mostly 0.04–0.10, above the old rhythm weights of 0.02–0.05.
- **So "graphs never win" is really a coverage problem.** In 84 of the 91 frames where graphs die, no layout of any form fits, and the page falls back to the frame as written. The "graph slot" option was dropped (Amendment 1): it would have acted on 0 frames. No rule relaxation was tried, because the cause is not specific to graphs.

## Part B: real-deck targets (EDGAR exhibits, ≥6 analysis pages, windows of the deck's length)
48 fit-half and 26 check-half exhibits (1109 and 466 analysis pages).


| L | Graph share, fit median | Check p25–median–p75 | Entropy, check median | Longest run, check median | Distinct forms, fit median |
|---|---|---|---|---|---|
| 8 | 0.375 | 0.25–0.50–0.75 | 1.41 | 3 | 3 |
| 10 | 0.40 | 0.30–0.50–0.70 | 1.57 | 3 | 4 |

The baseline held-out entropy is 0.95 and its longest run is 3.6, so real books alternate clearly more than our decks do.

## Part C: the planner (`deck.plan`, opt-in)

`deck.plan` runs an exact dynamic program over pages × candidates. Its targets come from the fit half:
- graph share;
- a run cap at the 75th percentile of the longest run;
- the rate of same-form transitions;
- the number of distinct forms.

It also has a practice floor: a candidate whose P(form | shape) is below 0.05 is not allowed when the page has another option. Weights were frozen on dev: w_graph 0.02, w_run 0.05, w_same 0.1, w_forms 0.1. A brute-force test checks the dynamic program.

## Results: baseline vs planner (same generator and pools)

| Measure | Dev base → arm | Held-out base → arm | Held-out without bumble |
|---|---|---|---|
| Form entropy (deck mean) | 1.028 → 1.150 | 0.946 → 0.993 | 1.132 → 1.194 |
| H2 sign test (better / worse / tied) | 8 / 0 / 16, p = 0.004 | 4 / 1 / 19, **p = 0.19** | 3 / 1 / 12, p = 0.31 |
| Longest run (deck mean) | 4.00 → 3.79 | 3.625 → 3.375 | 3.125 → 2.75 |
| H3 sign test | 3 / 0 / 21, p = 0.125 | 4 / 0 / 20, **p = 0.0625** | 4 / 0 / 12, p = 0.0625 |
| Graph share (deck mean) | 0.357 → 0.380 | 0.431 → 0.453 | |
| H1 \|graph share − bank median\| | 4 / 2 / 18, p = 0.34 | 4 / 1 / 19, **p = 0.19** | 3 / 1 / 12, p = 0.31 |
| Decks in bank graph-share range (of 24) | 16 → 16 | 13 → 16 | 12 → 14 |
| Distinct forms (deck mean) | 2.63 → 2.96 | 2.33 → 2.38 | |
| Practice share (deck mean) | 0.442 → 0.463 | 0.470 → 0.475 | |
| Graph-eligible pages drawn as a graph | 0.42 → 0.45 | 0.652 → 0.682 | |
| Fill (median) | 0.722 → 0.728 | 0.752 → 0.761 | |
| Pages with a mid gap | 32 → 30 | unchanged | |
| Mid gaps (count) | 35 → 33 | 46 → 48 | |
| Pages with band > 0.15, collisions, overflow, fallback, missing | unchanged | unchanged | |
| Type sizes per page (median) | 6 → 7 | unchanged | |
| Invented numbers | 0 | 0 | |

Non-inferiority on held-out:
- N1 holds: pages, fallback pages and missing pages are unchanged.
- N2 holds: practice share rose. No page breaks the floor where its frame had another option (checked: 0).
- N3 holds: 0 invented numbers.
- N4 holds: fill rose, and band, mid-gap pages, collision and overflow pages are unchanged.
- N5 holds: 1402 passed and 8 skipped, including the golden renderer test.

The planner changed 21 pages on dev and 13 on held-out, in 6 of the 24 held-out decks.

**Rendering incident (reported, not a re-run).** The first held-out render of the arm drew none of its 34 changed pages. The cause was a path bug: the `<workspace>` path chore made scripts resolve the corpus relative to the worktree folder. That run's numbers were never used. The picks are deterministic and did not change. I fixed the path (`scripts: derive the workspace from the repo folder name`), deleted the 34 error records and rendered only those pages again. The table reports that second render.

## Contact sheets

Each sheet has a before row and an after row; red frames mark the pages the planner changed. They are in `<workspace>/firm-memory-auto/alternation/sheets/`:
- `surgery@morgan-stanley@1056.png`
- `surgery@citi@1056.png`
- `surgery@citi@1600.png`
- `bumble@morgan-stanley@1056.png`
- `soho-b@citi@1056.png`

What I saw:
- **surgery@morgan-stanley@1056.** The second valuation summary is now a football field instead of a second ranges table. It is a full, clean page (looked at full size). One DCF page gained a column chart above its table; another lost its chart for a table. The deck now reads table, football field, table, table, mixed, mixed, table, table, mixed instead of five tables in a row.
  - The LE-DCF page with the new column strip (looked at full size) is full, with no gap.
- **surgery@citi@1056.** The planner swapped which of the two valuation-summary drafts is the football field. The mix does not change, only the order. That is a real effect of the same-form term, but a reader gains little from it.
- **Same-form swaps.** Several dev changes (mix-2) swap one table layout for another of the same form. The new planner has no skeleton-repeat term, so it takes the higher-scoring table where the baseline chooser had picked a lower-scoring one to avoid repeating a layout.

## Known weaknesses
- **The pools are the ceiling.** Only 31% of dev pages offer a choice of form. Even the best possible choice from the dev pools reaches entropy 1.275, against about 1.5 in real books. The next lever is coverage: valid layouts on the 84 dev frames where nothing fits. A planner cannot supply that.
- The planner drops `deck.choose`'s skeleton-repeat penalty, so repeats of the same layout can come back within one form.
- The graph-share target from the fit half (0.375–0.40) sits below the check-half median (0.50), and H1 is measured against the check half.
- The 24 decks per side are 3 content groups × 8 house frames, so the deck-paired sign tests are not 24 independent books.
- Bumble (ten drafts of one football field) caps variety on held-out.

## Verifier (adversarial check, 23 December 2026)

A separate session tried to refute the worker's report. It started from the worker's branch at `5c6ff79` and re-ran everything from scratch. Its outputs are in `firm-memory-auto/alternation/verify/` (`bench/plan-verify` is a symlink to that folder). That folder holds `run.log`, `compare.txt` and `changed-pages.txt`.

**Verdict: the worker's report holds.** "Not supported" is the correct verdict, and the numbers reproduce exactly. The visual effect is mixed, a point the doc above understates.

1. **Order of commits.** The protocol (`514733b`, 09:11) came before the code and Amendment 1 (`74f6176`, 10:12:30). Every held-out arm output is dated after that commit: the `plan/decks` folders from 10:12:35 and `compare.txt` at 10:14:04. Before 10:12 there are only dev diagnosis files (`diagnose.json` at 10:04) and `targets.json` (10:11). So the order holds. The protocol file was edited once after it was registered, and only by appending the Amendment section.
2. **Re-run.** I ran `seed` and `run --chooser auto_alternation:planner` into a fresh config. It reused 344 pages and rendered 34 again, with 0 render errors. `compare.txt` is byte-identical to the worker's. `score-all.json` matches on every deck and field (0 differences). The pooled non-inferiority counts are also equal:
   - fallback, missing, band > 0.15, mid-gap pages, collisions and overflow are unchanged;
   - held-out fill rose from 0.752 to 0.761;
   - 0 invented numbers.
3. **Tests.** The full suite gives 1402 passed and 8 skipped. The golden renderer test (`tests/test_render_pptx.py`) passes and is not among the skips. The only change in `src/` outside the new opt-in `deck.plan` is in `compose.difference`. It is a None-safe fix to the lead and exhibits comparison, and it came from the cherry-picked AUTO-bench Amendment 1, not from this arm. `deck.choose` is unchanged, and nothing in `src/` calls `plan`, so the new behaviour is opt-in.
4. **Numbers.** I checked all 34 changed pages, comparing the source-frame numbers shown in the baseline with those shown in the arm. The counts are equal on every page. The only token difference is on the two `G:MO-FF` football fields: the share-price scale `12 / 16 / 20 / 28` is now printed `12.00 / 16.00 / 20.00 / 28.00`. It is reformatted, not lost. No page has an invented number.
5. **Renders.** I looked at 9 pages at full size, before and after.

   Better:
   - `bumble@morgan-stanley@1056` GS-FF-v1, table → football field: the half-empty ranges table becomes a full chart.
   - `soho-b@citi@1056` SOHO3.2 (dev), table → football field: the same kind of gain. Fill goes from 0.58 to 0.92.
   - `surgery@morgan-stanley@1056` G:MO-FF, table → football field: a clean page, and its axis matches the value bars.

   Worse, which the doc above does not say:
   - `surgery@citi@1056` G:CV-FF, football field → table. A full football field becomes a ranges table with an empty band of about 10% of the page, between the table and the reference prices. Fill drops from 0.93 to 0.56.
     - N4 does not catch it, because the band is 0.10, under the 0.15 bar.
     - The deck only swaps which of its two valuation pages is the chart. The mix does not change, so that page's loss buys nothing.
   - `surgery@morgan-stanley@1056` MO-DCF-v2, mixed → table. To break a run, a chart, a table and card grid becomes a plain table with two thin key/value lists. Those lists use small type and leave most of their value column empty. The page reads poorer than before.
   - `surgery@morgan-stanley@1056` G:LE-DCF, table → mixed. Revenue and EBITDA move into a column strip. That leaves "% growth" and "% margin" rows in the table with no parent row to refer to.
   - Football-field swaps raise the number of type sizes on the page (for example 4 → 7 and 7 → 10, see `changed-pages.txt`). That runs against the owner's preference for fewer type sizes.
6. **Statistics.** Held-out changes touch only 6 decks: 5 surgery decks and 1 bumble deck, so in practice one content group. A one-sided sign test needs at least 5 wins and 0 losses to reach p ≤ 0.05. With 19–20 ties, H1–H3 had almost no power, so "moved in the arm's direction" is weak evidence. There is also a design problem. The planner pulls graph share toward the fit-half target (0.375–0.40), but H1 is scored against the check-half median (0.50). On any deck with a graph share between those two values, the planner works against H1.

**For the next arm:** the binding problem is the pool, not the chooser. Add a guard to the chooser: do not swap a graph page for a non-graph one unless the deck's form mix improves.
