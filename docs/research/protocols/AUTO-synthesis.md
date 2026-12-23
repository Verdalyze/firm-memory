# AUTO-synthesis: the supported AUTO arms wired into one opt-in preset

Registered 23 December 2026, before any synthesis generation, render or score. One plumbing smoke test may run first
(one dev frame, scratch folder); it produces no benchmark number.

- Branch `auto-synthesis`: the AUTO-bench commits (as carried by the arm branches) plus every arm branch whose
  verifier said "holds" or "partly holds": shape-to-form (b77-7), alternation (b77-8), repertoire (b77-9),
  compaction (b77-10), space (b77-11).
- Code under test: `scripts/auto_synthesis.py` (preset), in the commit that adds this file. One fix comes with it: a
  combo redraw keeps the source panel title (and its unit, e.g. "$ in millions") when the rest of the table loses its
  title (the AUTO-repertoire verifier's defect). This changes only `repertoire=True` output.
- Outputs: `<workspace>/firm-memory-auto/synthesis/` (outside the repo).
- No model calls ($0). Every render uses `FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf`.

## The preset (all settings frozen from the arms; nothing is tuned here)

- Generator: repertoire candidates -> compaction (fit95 filter, then the ladder with strict fit) -> space scoring,
  overflow/collision guard and the space-solved fallback.
- Chooser: score - 1.0 x space penalty (AUTO-space amendment 1), then `deck.plan` with the AUTO-alternation
  targets and frozen weights.
- Left out: AUTO-shape-to-form choosers (mode passed only by deleting charts; mix failed its own H2). The
  alternation planner's bank-practice floor already carries the shape-to-form idea.
- Not used: the AUTO-space pairer (unevaluated, stalled on held-out).

## Comparison

Held-out split of AUTO-bench (surgery, bumble, mix-1; 24 decks, 216 frames), preset vs `bench/best` (wave 5 AG best
config). Run once. Because nothing is tuned, there is no dev run before held-out (a dev run may follow, reported
separately, and cannot change the verdict).

## Hypotheses and pass bars (held-out)

- **H1 variety.** Form entropy (deck mean) rises, and decks with higher entropy outnumber decks with lower entropy at
  one-sided sign-test p <= 0.05.
- **H2 space.** Fill (median over pages) rises by >= 0.02, and pages with a mid gap do not rise.
- **H3 coverage.** Missing pages + fallback pages fall by >= 10% of the baseline's 101.
- **Guards (all must hold):** invented numbers 0; overflow pages 0; collision pages <= baseline + 3 (baseline 14);
  share of pages >= 95% of house type >= baseline - 0.05 (baseline 0.636); type sizes per page (deck mean) <=
  baseline + 0.5 (baseline 6.07).
- **Verdict.** Supported: H1, H2, H3 and every guard. Partial: at least one of H1-H3 and every guard. Not
  supported: otherwise.
- **Eye check (not a bar).** Three complete demo decks (one per held-out content group, different houses and sizes),
  every page looked at at full size, problems listed by page.

## Known limits, before data

- Held-out power is low: earlier arms changed 6-13 of 24 decks; a sign test needs >= 5 wins and 0 losses.
- The space penalty is the same pixel measure as fill and mid gaps, so H2 gains are partly by construction.
- The space candidate render cache (`firm-memory-auto/space/cache`) is shared with the AUTO-space arm, keyed by the
  exact candidate; renders are deterministic.
