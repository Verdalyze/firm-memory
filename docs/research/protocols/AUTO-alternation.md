# AUTO-alternation: why graphs lose, and a deck-level form planner (arm on AUTO-bench)

Registered 23 December 2026, before any arm data. Benchmark: [AUTO-bench](AUTO-bench.md) with its Amendment 1,
frozen split `AUTO-bench-split.json`. Baseline = config "best" (wave 5 AG best), already run and scored
(`firm-memory-auto/bench/best/`).

What I had looked at before writing this (dev only, existing baseline files, no new generation):
- The baseline dev funnel from `bench/best/gen.jsonl` and `plan-all.json`. Of 224 dev frames: 22 missing, 81
  fallback, 59 drawn as a graph, 26 with a graph among the picks but a non-graph chosen (score gap of the chosen pick
  over the best graph pick: median about 0.06), 7 graph-eligible with no graph among the picks, 29 not eligible.
- Codex's visual-choice-ceiling note: on 24 eligible frames no graph candidate survived to ranking (rejections:
  fit, orphan, type, stretched, ragged, collision).
- The baseline held-out per-deck form sequences printed in the AUTO-bench results doc (already public in the repo).
No held-out generation, choice or score of any arm exists at registration.

Outputs: `<workspace>/firm-memory-auto/alternation/` (outside the repo). No model
calls ($0).

## Part A: diagnosis (dev only, descriptive, no bars)

Re-run the baseline generator on every dev frame with a logging wrapper around `compose._try` (scoring code
unchanged). For every candidate tried, record whether it is a graph (`auto_bench.is_graph`), its form, and either its
rejection reason or its score terms. Report:
1. **Funnel** per frame: eligible → a graph candidate built (by `redrawn`/`candidates`) → a graph candidate passes
   the strict rules → a graph among the k=4 picks → a graph chosen by the deck chooser.
2. **Rules:** first rejection reason of graph vs non-graph candidates (share of tries), and on frames where every
   graph candidate fails while a non-graph passes, which reason killed the graphs.
3. **Scoring:** on frames with a graph and a non-graph both valid, the mean per-term difference
   (`hole, fill, band, ragged, grid, balance, split`, weighted as in `compose.WEIGHTS`) between the best graph and the
   best non-graph; which term carries the gap.
4. **Chooser:** on frames with a graph among the picks, the score gap to the chosen non-graph against the rhythm
   weights of `deck.choose` (0.02–0.05): can the rhythm terms ever flip it?

## Part B: real-deck rhythm targets (from data, before any arm run)

- **Real decks:** each EDGAR exhibit directory (`corpus/edgar/<accession>/<exhibit>/`) with annotated pages, pages in
  natural filename order, furniture dropped (wave 4 R `form_of`), at least 6 analysis pages. Same fit/check split of
  filings by hash as AUTO-bench.
- **Window measures:** for a deck length L, every window of L consecutive analysis pages of a real deck gives: graph
  share (form in chart, mixed, football_field, bridge), form entropy (bits), longest run of one form, and graph
  switch rate (share of transitions where graph status changes).
- **Targets (fit half):** the planner's graph-share target g* = median window graph share; run cap R(L) = the 75th
  percentile of the window longest run; switch target = median switch rate. Computed per L for L = 4…10.
- **Bank range (check half):** p25–p75 of each window measure per L. Used only for evaluation.

## Part C: the arm

- **Planner** (`deck.plan`, opt-in, new function; `deck.choose` unchanged): one candidate per page over the whole deck
  by exact dynamic programming with state (pick, run length, graph count, same-form count). Objective: sum of page
  scores, minus `w_run` per page beyond R(L), minus `w_same` × |same-form transitions − target same-form rate ×
  transitions| (target from the fit half, as wave 4 R's TARGET_SAME), minus `w_graph` × |graph pages − g*·n|, minus
  `w_switch` × |graph switches − switch target × transitions| (not tracked if it makes the state too large: then
  dropped and reported).
- **Appropriateness constraint:** a candidate is allowed only if P(form | frame shape) ≥ 0.05 in the fit-half practice
  table, unless no candidate of the page meets it (then all are allowed; no frame is lost).
- **Generator option "graph slot"** (opt-in flag on `compose.distinct`): if any graph candidate passes the strict
  rules and none is among the picks, the best such graph replaces the last pick (or is appended if fewer than k).
  Every pick still passes the same strict rules. Whether the arm uses it, and the weights `w_*`, are set on dev only
  and frozen in a dated amendment before the single held-out run. A rule-relaxing rescue for graphs is out of scope
  unless Part A shows a single dominant cheap cause; if so it also goes in that amendment, before held-out.

## Hypotheses and bars (held-out, 24 decks, deck is the paired unit, run once)

Arm vs baseline on the same held-out decks. Sign tests are one-sided, on non-tied decks.
- **H1 (graph share toward the bank):** per deck, |graph share − check-half median for its length| is smaller for the
  arm on more decks than not; sign test p ≤ 0.05. Also reported: decks inside the check-half p25–p75 range.
- **H2 (more alternation):** form entropy per deck higher for the arm; sign test p ≤ 0.05; deck mean higher.
- **H3 (shorter runs):** deck-mean longest run lower; sign test p ≤ 0.05.
- **Non-inferiority (all must hold):**
  - N1: generated (non-fallback) pages ≥ baseline and missing pages ≤ baseline.
  - N2: practice share (deck mean) ≥ baseline − 0.05; no page with P(form|shape) < 0.05 unless its frame had no
    other candidate.
  - N3: 0 invented numbers.
  - N4: pooled median fill ≥ baseline − 0.03; pages with band > 0.15 ≤ baseline; pages with a mid gap ≤ baseline + 5;
    collision pages ≤ baseline; overflow pages ≤ baseline.
  - N5: golden renderer test and full suite pass.
- **Verdict:** supported if H1–H3 and N1–N5 hold; partial if at least one of H1–H3 and all of N1–N5 hold; not
  supported otherwise. Held-out also reported without bumble (ten drafts of one football field), not as a bar.
- **Visual check:** a before/after contact sheet of held-out decks, which I look at before any claim about quality.

## Amendment 1 (23 December 2026, after Part A and dev tuning, before any held-out run of the arm)

Nothing above is edited. Decided on dev only:
- **Part A result in one line:** of 176 graph-eligible dev frames, 91 have every graph candidate rejected, and in 84 of
  them nothing at all is valid (the frame falls back); 76 of the 91 die on fit. When a graph and a non-graph are both
  valid (60 frames) the graph wins on score in 31; the mean score gap is −0.011. No frame has a valid graph that
  `distinct` leaves out of its picks.
- **Graph slot: dropped.** It would act on 0 dev frames ("graph valid, not picked" never occurs), so it is not part
  of the arm and its code was removed.
- **No rule-relaxing rescue.** The dominant cause is not graph-specific: on 84 of 91 frames no layout of any form is
  valid. That is coverage (fit of the whole frame), not graph ranking, and is left to a coverage arm.
- **Planner extended:** a distinct-forms term, `w_forms` per form short of the fit-half median window count of
  distinct forms (`forms`, added to Part B's window measures; the DP state carries the set of forms used). Added
  because the same-form target alone moved entropy little on dev.
- **Frozen weights** (`deck.PLAN_WEIGHTS`): w_graph 0.02, w_run 0.05, w_same 0.1, w_forms 0.1; practice floor 0.05.
  Chosen from a grid on dev (w_graph 0.02/0.05, w_same 0.02/0.05/0.1, w_forms 0/0.02/0.05/0.1) for entropy without a
  practice-share loss. Dev (planner on the baseline pools, no render): entropy 1.028 → 1.150, longest run 4.00 → 3.79,
  graph share 0.357 → 0.380, practice share 0.442 → 0.463, mean page score 0.190 → 0.188.
- **Dev ceiling of the pools** (any choice of one form per page): entropy 1.275, longest run 3.33; only 31% of dev
  pages have a choice of form. Real windows of the same lengths: entropy ≈ 1.4–1.57.
- **Arm config:** baseline generator unchanged (its `gen.jsonl` is reused, since the generator is identical and
  deterministic), chooser `auto_alternation:planner`. Unchanged pages reuse the baseline renders; changed pages are
  drawn fresh.
