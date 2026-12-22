# Wave 4 P: exemplar-grid generation

Protocol (committed before any code or output): `docs/research/protocols/P-exemplar.md` (commit 712c7af).

**Verdict by the pre-registered rule: not supported.** Pouring content into the measured grid of one real
page of the same filing did not raise style % over compose+fit (wave 3 L) and produced fewer strict-valid
tasks. It does put the title, content top, margins and notes where the real page has them, and it gives
pages for three tasks where L has none.

## What was built

- `style_extract.measure_layout(path)`: XY-cut of one page into panel boxes (kind, text lines, row pitch,
  cap height, column x-positions, header band, row rule). It under-cuts on purpose.
- `exemplar.py`: `retrieve` (kin table + block-class overlap, G's leakage rule), `frame` (boxes plus a
  profile overridden by the single page), `assign` (panels to boxes), `pour` with the overflow ladder
  (heading split, notes moved to a notes page, continuation rows, continuation panels, row drop with a note),
  `paginate`, `render`, `describe` (grid limits as prompt text).
- `render_pptx`: opt-in `frame` key on a spec v2 slide. Default paths unchanged; golden test green.
- `scripts/wave4_p.py`: driver, scoring, contact sheets. Typeface fixed to Arial in every arm.

## Design

13 tasks of L. Arms: L (on disk, rescored with the same references), P-pour (L's spec in the exemplar grid,
0 calls), P-grid (model writes against the grid limits, at most 3 attempts). Style % references are G's
scoring pages minus the exemplar, for every arm. Development used only G's five other tasks.

## Results, run as designed

Sonnet calls: 24 (limit 45 for the arm, 60 in the brief). No judge calls.

Style % of page 1 (T/F = strict valid for the task):

| task | real | L variants | P-pour | P-grid |
|---|---|---|---|---|
| LE-FF | 66.1 | 4.6 | 21.8 T | 59.1 T |
| LE-PREC | 107.2 | 118.6 | 133.0 T | 111.7 T |
| CV-COMPS | 117.6 | 134.3, 115.2, 108.2 | no page F | no page F |
| MO-COMPS | 81.9 | 39.6, 11.8 | 47.5 F | 45.6 F |
| EV-PREM | 65.8 | 61.8, 60.9 | 57.6 T | 83.2 F |
| MQ-SUM | 89.2 | 28.3 | 14.4 T | 4.3 T |
| MQ-PREC | 103.2 | 10.7 | 52.8 T | 97.9 T |
| KR-PREC2 | 75.6 | none | 64.3 F | 62.5 F |
| KR-COMPS2 | 90.7 | none | 52.0 F | 24.9 T |
| KR-SUM | 89.9 | none | 59.1 F | 72.5 T |
| KR-PREC | 95.6 | 62.2 | 62.6 F | 29.5 F |
| EV-COMPS | 87.2 | 82.0, 69.1, 64.3 | 55.9 F | 48.9 T |
| CV-PREC | 97.1 | 92.5 | 55.0 T | 76.8 F |

| | L | P-pour | P-grid |
|---|---|---|---|
| tasks with a page | 10 | 12 | 12 |
| strict-valid tasks (of 13) | 10 | 6 | 7 |
| style % median | 62.0 | 55.5 | 60.8 |
| paired with L (n) | | 9 | 9 |
| median paired difference vs L top-ranked | | +0.4 | -6.9 |
| higher than L | | 5 of 9 | 4 of 9 |
| multi-page tasks | | 2 | 2 |
| ink over real page's ink, median | 0.59 | 0.81 | 0.70 |

Real pages: median 89.9. Rule: supported needs median paired difference ≥ +10, wins on ≥ 2/3 of pairs, and
at least as many strict-valid tasks as L. None of the three holds for P-grid; none for P-pour.

Geometry against the exemplar, median absolute difference in % of the page (descriptive):

| | title top | content top | margin | notes bottom | panel IoU | n |
|---|---|---|---|---|---|---|
| L | 0.3 | 3.8 | 0.4 | 1.7 | 0.80 | 10 |
| P-pour | 0.4 | 0.4 | 0.4 | 0.2 | 0.77 | 12 |
| P-grid | 0.4 | 0.4 | 0.4 | 0.2 | 0.82 | 12 |
| real target page | 0.0 | 1.9 | 0.1 | 0.7 | 0.76 | 13 |

The grid arm lands content top and notes bottom within half a percent of the exemplar, closer than the real
target page itself. Panel IoU does not separate the arms.

### The 274 frames (wave 3 K's zero-pick frames)

Why the page as written fails (own arrangement, strict rules): fit 76, orphan band 67, type under 7pt 39,
stretched 27, collision 22, overlap 19, ragged 13, orphan whitespace 8, already valid 3. Of the 48 frames
labelled DCF: orphan band 27, fit 10, ragged 7, whitespace 2, type 2. The DCF contents are thin (4 to 11
rows); "dense DCF that does not fit" is not what these frames fail on. Many "fit" failures are titles too
long for the heading slot.

After the overflow ladder: **19 of 274 valid** (3 were already valid; 15 of the 76 fit failures, 1 of the 39
type failures, 0 of the rest). 13 by heading split, 3 by dropping 4 to 6 rows, 3 unchanged. **DCF: 3 of 48.**
No frame became a valid multi-page set. Continuation cannot fix a band, a stretch or a collision, which is
most of the set.

## Eye check (as-designed pages viewed side by side with their exemplars; every P-grid page, and every P-pour page except the second page of KR-PREC2)

P-grid, by task: accept 0, near 6 (LE-FF, LE-PREC, MQ-SUM, MQ-PREC, KR-SUM, EV-COMPS), reject 6
(MO-COMPS subtitle over panel title; EV-PREM two-row table stretched across the page; KR-COMPS2 notes
printed over the table; KR-PREC2 and CV-PREC second pages nearly empty; KR-PREC type too small), no page 1
(CV-COMPS). Every page shows "Kestrel Lane Advisory"; no bank name, logo or wordmark seen on any of ours.

Three things the numbers hide:
- **Strict valid passed a page with notes printed over a table** (KR-COMPS2 grid). The check misses it.
- **Style % and the eye disagree.** MQ-SUM grid scores 4.3 and is one of the closest pages to its exemplar
  in structure (label bands, bars, offer line). MQ-PREC scores 97.9 in the same house with a stray rule
  above the table.
- **The exemplar's shape is often wrong for the content.** Retrieval chose chart pages for table tasks
  (EV-PREM and EV-COMPS got a bar-chart page; both Macquarie tasks got pages unlike a table). The frame then
  carries only the header, margins and footer, which the house profile already had.

## Post-hoc fixes (after looking; not the pre-registered run)

Four fixes, each with a test, in commit 45efd6d: framed body never starts above the heading; heading is
settled before the notes floor is measured; a type size or notes floor far from the filing's own is dropped;
rule fragments under half the width are treated as content. Same content re-rendered (arms `pour2`, `grid2`),
3 more calls (27 total).

| | P-pour post hoc | P-grid post hoc |
|---|---|---|
| tasks with a page | 13 | 13 |
| strict-valid tasks | 6 | 6 |
| style % median | 52.0 | 59.1 |
| median paired difference vs L (n=10) | -6.2 | -16.3 |
| higher than L | 5 of 10 | 4 of 10 |

The fixes removed the defects they targeted (MO-COMPS collision gone, CV-COMPS renders, KR-COMPS2 notes clear
of the table) and the numbers did not improve; the verdict stands. KR-COMPS2 lost its strict-valid flag
(stretched 2.4x) once the overprint was removed. CV-PREC gained two empty rules under the subtitle
(a regression from the rule filter on a double-rule house).

## Layout distance (added after the run, on the controller's note that style % rewards shrunken pages)

Wave 4 Q's `fidelity.layout_distance`, median, lower is closer:

| | to exemplar | to real target |
|---|---|---|
| L | 0.420 | 0.387 |
| P-pour | 0.399 | 0.434 |
| P-grid | 0.336 | 0.427 |
| P-grid post hoc | 0.376 | 0.412 |
| real target page | 0.342 | 0 |

P-grid is as close to its exemplar as the real target page is (0.336 vs 0.342). It is not closer to the real
target than L (0.427 vs 0.387). The method copies the exemplar's layout; the exemplar is not the target's
layout. This measure was not in the protocol and does not change the verdict.

## What this says

1. The frame is not the bottleneck. Position errors were already under half a percent of the page for
   title and margins in L; the grid fixes content top and notes bottom, and that does not move style %.
2. What separates our pages from the book is inside the panels: summary-row shading, label-band tables
   where the house uses plain ones, type weight and italics, table width against content. None of that is
   in a box grid.
3. Retrieval by page role is too coarse. A grid is only useful when the exemplar holds the same kind of
   block; a page-type match within the filing was available for few tasks under the leakage rule.
4. Continuation pages fail the house's own rules (half-empty pages). Real books re-cut the content instead.

## Defects for other owners

- Strict check misses notes overprinting a table (KR-COMPS2 grid as designed).
- `_mark` reads the Kroll corner triangle as a bank mark and pushes notes into two cramped columns.
- Two-row tables stretch to the full box width (EV-PREM 3.5x, CV-PREC page 2 5.2x).
- Title weight, italics and summary-row shading are not captured by the single-page profile.

## Not checked

- Post-hoc pages with unchanged scores, and three post-hoc second pages, were not re-viewed.
- No human or judge rating; eye verdicts are one reader's.
- The typeface was held at Arial; the wave 3 N profile fields were not used.
- The graph report was not read or updated in this worktree (it exists only in the main checkout).

## Files

- Outputs: `firm-memory-wave4-p/` beside the repository: `sheets/index.html` (exemplar | ours | L),
  `results.json`, `summary.json`, `results-as-designed.json`, `summary-as-designed.json`, `frames.json`,
  per-arm folders `pour/`, `grid/`, `pour2/`, `grid2/`, `dev/`.
- Code: `src/firm_memory/exemplar.py`, `src/firm_memory/style_extract.py` (`measure_layout`),
  `src/firm_memory/render_pptx.py` (`frame`), `tests/test_exemplar.py`, `scripts/wave4_p.py`.
