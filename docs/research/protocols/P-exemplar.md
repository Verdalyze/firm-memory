# Protocol P: exemplar-grid generation (wave 4 P)

22 December 2026, written and committed before any P output is rendered or scored. Branch `wave4-p`.
Rules below do not change once data exists; results are appended to the write-up only.

## Hypothesis

A page drawn in the measured grid of one real page of the same filing (its panel boxes, heading positions, rules,
table header band, row rules, row pitch and type sizes) scores closer to the filing's own pages than a page composed
from blocks in the averaged house profile (compose+fit, wave 3 L), without losing strict validity.

## Tasks

The 13 tasks of wave 3 L, as listed in `scripts/wave3_l_fit.py` (the GuideCap tasks L dropped stay dropped):
LE-FF, LE-PREC, CV-COMPS, MO-COMPS, EV-PREM, MQ-SUM, MQ-PREC, KR-PREC2, KR-COMPS2, KR-SUM, KR-PREC, EV-COMPS,
CV-PREC. None is in set R. The baseline is L's final output on disk
(`<workspace>/firm-memory-wave3-l/`), not re-run.

Development (looking at measured grids and renders while building) uses only wave 2 G's five surviving tasks
(LE-DCF, EV-DCF, CV-FF, MO-FF, MQ-FF) and synthetic pages. These share filings with the test tasks, so the
method has seen the houses; it has not seen a P render of any test task before this commit.

## Exemplar retrieval (fixed)

Candidates are the pages wave 2 G's leakage rule allows: same bank, same filing, the target's own book when it
has 3 or more such pages, never the target, never a page of the target's slide type (that last clause is what
keeps dated copies of the target out). So "same page role" cannot mean the same slide type. It means the nearest
role family:

| task slide type | kin, in order |
|---|---|
| precedent transactions | trading comps; premiums; valuation summary |
| trading comps | precedent transactions; premiums; valuation summary |
| premiums paid | precedent transactions; trading comps; valuation summary |
| football field | valuation summary; analyst price targets |
| valuation summary | football field; trading comps; precedent transactions |
| DCF | financial projections; financial summary; WACC |

Score of a candidate = 2 / (1 + kin rank) if its `slide_type` matches a kin entry, else 0, plus the Jaccard overlap
of word tokens between its `chart_types` and the task's block class ("table" pages for the five table types,
"football field"/"bar chart"/"table" for the two summary types). Highest score wins; ties go to the page nearest
the target in the book, then the lower page. A candidate whose measured grid has no box is skipped. Only the task's
slide type and the candidates' corpus metadata are used: nothing from the target page.

## Arms

- **L** (baseline): compose+fit variants on disk. Representative page = the top-ranked variant; best-of-variants
  is reported too, in L's favour.
- **P-pour** (0 calls): L's final `spec.json` content poured into the exemplar grid. Isolates the grid from the
  content.
- **P-grid** (primary; at most 3 attempts a task, 45 calls, `claude-sonnet-5-5`, tools off): the model writes
  spec v2 against the grid (boxes and their row, column and character capacities stated as limits); the repair
  rounds see the trial render in the grid, plus L's content checks (spec check, price role, dates, thin, no bank
  names).

Content that does not fit is handled in this order, deterministically, with no call: notes compressed to the
exemplar's notes block (source kept; whole footnotes moved to a continuation page), then continuation pages
(rows beyond a box's capacity go to a "(cont'd)" page in the same grid, header repeated), then, only where a
continuation page is not possible, dropping rows from the bottom that are not subtotal, highlight or summary
rows, with a note saying how many are not shown.

**Typeface is held fixed.** Every arm draws in Arial, as L's pages on disk do. Wave 3 N's opt-in font fields
(`font.title`, `font.body`, `font.render_substitute`) are not set in any P profile, because N found that style %
moves with a face's proportions (its line-height term), which would confound the comparison.

## Measures

1. **Style %** (`fidelity.features`, `house.span`, `fidelity.progress`): floor = other banks' pool pages, ceiling =
   the filing's pages against each other, scale from the frozen `validation.json`. References = wave 2 G's scoring
   pages for the task **minus the exemplar**, for every arm and for the real target page (so P is not scored
   against the page it was built from). L's PNGs are re-scored against this same set. Page 1 is the scored page.
2. **Strict valid** (`compose.score` with `compose.STRICT` on the rendered page: no collision, type at least 7 pt,
   no overlap, hole, band, ragged and stretch limits). A P task is valid if its spec passes the content checks and
   every page it renders passes. An L task is valid if it has at least one survivor.
3. **The 274 frames** (wave 3 K's sweep, `sweep4/sweep.jsonl`, frames with no pick): the share that end with every
   page strict-valid after the same overflow ladder (`exemplar.paginate`, hand style, no exemplar boxes), for all
   274 and for the contents labelled DCF. No calls. Also reported: why each frame's as-written page fails.
4. **Geometry against the exemplar** (typeface-neutral, secondary; added on the controller's note before this
   commit). Each rendered PNG (P and L's top-ranked variant) is measured with the same code as the exemplar
   (`style_extract.measure_page` and the new panel measure). Reported per arm, as medians over tasks:
   - title top and title cap height, absolute difference from the exemplar, in % of page height;
   - content top, left margin and notes bottom, the same way;
   - panel IoU: the area of the union of the page's measured panel boxes intersected with the union of the
     exemplar's, over the area of either.
   These do not read glyph shapes or line heights. They are descriptive: P copies the exemplar's boxes by
   construction, so a high IoU for P only confirms the path works; the informative number is how far L sits.
5. Reported, not decisive: empty band, numbers shown, `dark` against the real page, calls, pages per task, and my
   eye verdict on every PNG (accept, near, reject), with any bank name or mark counted as a failure.

## Decision rule

- **Supported**: the median paired difference in style % (P-grid minus L top-ranked, tasks where both have a page)
  is at least +10 points, P-grid is higher on at least two thirds of those tasks, and P-grid has at least as many
  strict-valid tasks as L.
- **Partly supported**: the style conditions hold and the valid condition does not, or the reverse.
- **Not supported**: otherwise.

The same comparison for P-pour is reported beside it. If P-pour passes and P-grid does not, the grid helps and the
grid-aware prompt does not.

## Limits known before the run

- One sample per task, one renderer (LibreOffice), one eye. No human rating; the owner's labels are not used.
- The style measure is carried by colour (swarm E); it is nearly blind to small geometric damage.
- The exemplar is a real page of the same filing by design; a filing with one page gives no exemplar.
- Budget: at most 60 Sonnet calls in total, no judge calls.
