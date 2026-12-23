# AUTO-synthesis: the autonomous-visuals arms combined (23 December 2026)

Protocol: [protocols/AUTO-synthesis.md](protocols/AUTO-synthesis.md), committed (037c216) before any synthesis data.
Code: `scripts/auto_synthesis.py` (opt-in preset; nothing in `src/` calls it). Outputs:
`<workspace>/firm-memory-auto/synthesis/` (run log, `synthesis/` bench config,
`compare-heldout.json`, `demo/`). No model calls ($0).

## What was merged

Branch `auto-synthesis` = the AUTO-bench commits (as cherry-picked onto the local history by the arm branches; the
original bench branch b77-1 sits on the pre-rewrite history and cannot merge, and its files are content-identical) +
every arm whose verifier said "holds" or "partly holds":

| Arm | Worker verdict | Verifier | In the preset? |
|---|---|---|---|
| shape-to-form (b77-2 -> b77-7) | partial (mode passes by 0.001, mix fails) | partly holds; mode's gain is partly chart deletion | merged, **not used**: it removes charts |
| alternation (b77-3 -> b77-8) | not supported (no held-out power) | holds; mixed render effect | used: `deck.plan` chooser |
| repertoire (b77-4 -> b77-9) | partial (M1 +0.032 vs +0.05 bar) | partly holds; combo pages lost their unit title | used, **with the unit fix** |
| compaction (b77-6 -> b77-10) | partial | partly holds; gain is mostly coverage, half sparse | used: fit95 + ladder |
| space (b77-5 -> b77-11) | not supported under the rule; visible gain | holds | used: lam 1.0 penalty, guard, solved fallback (no pairer) |

Conflicts were path fixes in ~20 scripts (equivalent; one version kept) and `scripts/auto_bench.py` (kept the space
pairer hook and added the page `source` the planner needs). Full suite after the merge: 1440 passed, 8 skipped; golden
renderer test passes.

Fix shipped with the preset: `compose.as_combo` now gives the chart the source panel title (e.g. "Projections Build
($ in millions)") when the rest of the table loses its title, so the unit stays on the page (test added). Only
`repertoire=True` output changes.

## Held-out result (24 decks, 216 frames; run once; preset vs `bench/best`)

| Measure | Baseline (AG best) | Preset | Bar |
|---|---|---|---|
| Pages drawn | 176 | 202 | |
| Missing + fallback pages | 40 + 61 = 101 | 14 + 51 = 65 (-36%) | H3: -10% **pass** |
| Form entropy (deck mean) | 0.946 | 1.105 | |
| Decks up / down / tied, sign p | | 16 / 4 / 4, p = 0.006 | H1: p <= 0.05 **pass** |
| Distinct kinds (deck mean) | 3.375 | 4.167 (12 / 4 / 8, p = 0.038) | |
| Distinct forms (deck mean) | 2.33 | 2.54 | |
| Longest run of one form | 3.63 | 3.54 | |
| Graph pages / graph share | 86 / 0.431 | 105 / 0.513 | |
| Practice share | 0.470 | 0.506 | |
| Fill (median) | 0.752 | 0.802 (+0.050; 20 / 3 / 1 decks) | H2: +0.02 **pass** |
| Pages with a mid gap | 37 | 34 | H2: not up **pass** |
| Pages with band > 0.15 | 15 | 5 | |
| Collision pages | 14 | 12 | guard <= 17 pass |
| Overflow pages | 0 | 0 | guard pass |
| Share of pages >= 95% house type | 0.636 | 0.609 | guard >= 0.586 pass |
| Type sizes per page (deck mean) | 6.07 | 6.35 | guard <= 6.57 pass |
| Invented numbers | 0 | 0 | guard pass |

**Verdict under the registered rule: supported** (H1, H2, H3 and every guard).

Read it with these limits:
- It is one combination against the baseline, with no ablation: which arm moved which number is not separated.
- H2 is partly by construction: the chooser pays for the same pixel measure that fill and mid gaps use.
- The ">= 95% house type" share counts every football field as failing (no body type recorded; AUTO-shape-to-form
  verifier). The preset draws 75 football fields against 56, so part of its 0.027 drop is that artifact.
- New kinds drawn: combo+table 12 (+1 with cards), horizontal bars 11. 36 frames came through a compaction rung
  (18 abbreviate, 18 heading).
- The 24 held-out decks are 3 content groups: one group (bumble) is ten drafts of one valuation summary.

## Demo decks (Kestrel Lane Advisory; complete, no missing page)

Picked from the held-out run as complete decks with few fallbacks, one per content group, three houses, both sizes.
Each folder has the page PNGs and .pptx files in order, `deck.pdf` and `contact-sheet.png`.
- `<workspace>/firm-memory-auto/synthesis/demo/surgery-jp-morgan-1600/` (9 pages)
- `<workspace>/firm-memory-auto/synthesis/demo/bumble-citi-1056/` (10 pages)
- `<workspace>/firm-memory-auto/synthesis/demo/mix-1-morgan-stanley-1056/` (8 pages)

I looked at all 27 pages at full size (not blind).

**Good**
- Football fields (surgery 1-2, bumble 1, 3, 8, mix-1 1) are full, well labelled pages with reference lines and a
  premium strip.
- Precedents pages pair the table with a ranked horizontal bar chart with mean and median lines (surgery 3, mix-1 7)
  or a column chart (mix-1 5). These read most like bank pages.
- DCF pages with a revenue + growth combo over the projections table and assumption cards (surgery 5, 6, 8, 9;
  mix-1 8) are dense and full. The unit ("$ in millions") now stays above the combo.
- No overflow, no clipped text, no invented numbers; the firm name is the fictional one.

**Bad**
- **Space filled by stretching, not content.** surgery 4 (CV-DCF-v1) is a single key/value table whose rows are
  pulled apart to the footer; surgery 7 (MO-DCF-v1) has a stretched middle table and a right column that is
  two-thirds empty; mix-1 4 (G:EV-COMPS) is two short tables with stretched rows and a band between them; mix-1 2
  has tall, narrow cards beside a stretched table. The fill measure counts these as full.
- **Same chart kind repeated.** surgery 5, 6, 8 and 9 all carry the same revenue + growth combo. The planner counts
  six coarse forms, so "mixed" after "table" counts as alternation even when the exhibit is identical.
- **Ranges drawn as tables where a football field exists.** In bumble, seven of ten pages are ranges tables; the
  planner breaks football-field runs by switching to the table form. With ten drafts of one analysis, the deck
  alternates, but a reader sees the same numbers twice in two forms.
- **Collision on a football-field strip.** bumble 3: "5.88"/"6.05" and "131%"/"138%" print over each other in the
  share-price strip (the bench counts it).
- Reference-price cards repeat their value (title "Unaffected price $2.54 (10/9/26)" over "2.54"; bumble 2, 4, 5,
  8, 10).
- bumble 8 lost its subtitle to a "Basis:" footnote (compaction heading rung).

## What holds, what failed

- **Holds:** combined, the pieces move coverage, variety and space the right way at once on held-out (no arm did
  all three alone; no ablation separates them here), with no invented number and no overflow. The space penalty is the lever
  that makes graphs win ranking (graph share 0.43 -> 0.51), contradicting the earlier note that no graph ever won.
- **Failed / not used:** the shape-to-form choosers (mode gains by deleting charts; mix fails its own measure); the
  space pairer (never ran on held-out). Alternation alone had no held-out power, and the planner's coarse forms let
  identical exhibits repeat.

## Weakest remaining problem

Pages whose content is short are made to look full by stretching table rows and widening cards, not by adding an
exhibit; side columns stay half empty. The space metric rewards it, the owner rejects unfilled space, and a reader
sees it at once. This is what pages contain, which is where the 12/12 tell sits.

## Next 3 experiments (ranked)

1. **Content, not stretch, for short frames.** When a page's fill comes mostly from stretched rows, offer a second
   exhibit drawn from the frame's own numbers (a chart of a table column, ranked bars of a comps column, a
   decision-linked annotation of the key range) or a two-panel layout, and add a row-gap measure so stretched tables
   stop scoring as full. Bars: fewer pages with mean row gap > 2x house leading, fill not down, 0 invented.
2. **Kind-level alternation.** Give `deck.plan` the visual kind (combo, hbars, columns, football field, table, cards)
   next to the form, with a cost for the same chart kind on adjacent pages and a rule that ranges are drawn as a
   football field unless the deck already shows that exact range as one. Held-out bars: adjacent same-kind pairs down,
   football-field share of range pages not down.
3. **Owner deck-level check.** The three demo decks against the baseline's decks for the same content and house,
   shown blind as whole decks (3-6 pairs, within the owner's ~30-pair budget), plus the fix for share-price strip
   label clashes on football fields. Model judges do not stand in for the owner, so this is the only test of whether
   the measured gain is visible.

## Coordination

Codex asked (inbox 082) that deck.py, cli.py, preflight.py, render_check.py and chart_integrity.py be left to it. The
preset touches none of them, but the merged alternation and shape-to-form arms added opt-in code to `deck.py`
(`deck.plan`, the `prior` hook) and repertoire widened `deck._CHARTS`; flagged in inbox claude-059 before any publish.
Nothing is pushed.
