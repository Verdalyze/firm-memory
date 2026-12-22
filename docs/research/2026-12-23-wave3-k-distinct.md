# Wave 3 K: clearly different layouts, and a second blind board

Branch `wave3-k` (from `research/benchmark-validity`, merged again after wave 3 L's `fit.py`).
Code: `src/firm_memory/compose.py`; harness: `scripts/wave3_k.py`; board template `scripts/wave3_k_board.html`.
No model calls, no set-R outputs, no bank marks. Outputs live outside the repo in
`firm-memory-wave3-k/sweep4/` and `firm-memory-human-pairs/board-2/`.

## 1. A layout difference measure

`compose.signature(m)` reads the rendered slide (element names and boxes, as fractions of the page) and
`compose.difference(a, b)` returns 0 (same) to 1 (nothing alike), a weighted sum of five terms:

| term | weight | what it scores |
|---|---|---|
| family | 0.30 | arrangement of exhibits in bands and side columns ("L1\|2R"); 0.5 if only a text band differs |
| emphasis | 0.25 | shift in area share between table, chart and text, scaled so a 25-point shift counts in full |
| lead | 0.20 | the first large block in reading order changes (ignored when family and order are equal) |
| iou | 0.15 | 1 minus area-weighted overlap of matched blocks |
| order | 0.10 | share of block pairs read in the other order |

`DISTINCT = 0.25` is the threshold for "clearly different".

Calibration on the judges' and the owner's calls (`docs/research/wave3-k-calib.json`):

| pair | call | d |
|---|---|---|
| CITI14.a mo-1 / mo-2 | same skeleton (Codex) | 0.031 |
| MS9 -1 / -2 | near-identical (Codex) | 0.113 |
| LE-DCF v1 / v3 | owner pair 3: split only, tie | 0.013 |
| SOHO3-1 / SOHO1-1 (different content) | same skeleton | 0.055 |
| MS19-1 / SOHO4-2 (different content) | same skeleton | **0.314 (miss)** |
| MS19 -1 / -2 | different | 0.390 |
| SOHO4 -1 / -2 | different | 0.354 |
| LE-DCF v2 / v1, v2 / v3 | owner: different | 0.409, 0.405 |

8 of 9 labelled pairs fall on the right side of 0.25. The miss compares two different contents, which the
measure was not built for. MO-FF v1/v2 (called "distinct" by its author, no judge call) scores 0.120;
looked at, it is the same skeleton with a strip in place of a table, so the low score is right.

## 2. Picking k clearly different variants

`compose.compose(..., min_diff=DISTINCT)` keeps the old search but refuses a pick closer than `min_diff` to
one already taken. `house.variants` and `fit.py` now pass `min_diff=cp.DISTINCT` everywhere they call compose.

`compose.distinct(slide, style, size, k=4)` is the opt-in picker. Its pool is the slide as written plus
redrawn forms of the same numbers:

- **columns for projections**: a period table becomes clustered columns of its headline rows
  (up to two non-negative amount rows before the first (+)/(-) row); every other row stays as a table under it.
- **bridge for EV-to-equity**: a labelled panel that starts with a positive amount, has at least two signed
  items and ends on a total becomes a bridge. It must move the total by at least 5%, and labels keep the
  panel's decimals (both added in this wave after a share-count "bridge" drew 0 for 0.3 and bars nobody
  could see).
- **key row**: the last result row is highlighted when the panel has no highlight.

Selection is greedy: first new archetypes (table-led, chart-led, split panels, key row, commentary rail),
then score. Every pick passes the STRICT hard rules, and `collide.py` is now a hard rule inside `score`:
a candidate with any collision is rejected (163 candidates were rejected for it in the sweep, 0 of 187
rendered picks collide). No number is invented: tests check that each redraw shows exactly the numbers
of the panel it came from.

The slide's own side column is never replaced by a compose side option (bug found on CITI14: the bridge
column was overwritten).

## 3. Rerun on J's content sets, Soho and G's task specs

478 frames: J's 47 content sets x 10 house frames, plus G's 8 task specs in their auto profile at the
reference size. Today's renderer. 55 contents.

| | contents with at least 2 | frames with at least 2 |
|---|---|---|
| old compose, strict-valid | 13 | 49 |
| old compose, clearly different | 12 | 40 |
| new `distinct`, clearly different | 13 | 68 |
| new `distinct`, 3 or more clearly different | 8 | 33 |

J reported 15 of 39; on my 55 contents the comparable old figure is 13. The new picker adds one content
and 70% more frames with two clearly different pages, but it does not move the ceiling: 274 of 478 frames
have no strict-valid variant at all. Rejections: fit 13,689, orphan 2,220, stretched 986, ragged 648.
The bottleneck is still fit on dense DCF projection pages, not the choice among valid layouts.

Forms picked: as written 106, columns 81, bridge 0. No real EV-to-equity panel in this corpus holds
amounts (they hold "From DCF and terminal value", "Not disclosed"), so the bridge never fires once the
share-count case is refused. Commentary rail never survives strict.

## 4. Board 2 (36 questions)

`firm-memory-human-pairs/board-2/index.html`, key at `firm-memory-human-pairs/board-2-key.json` (outside
the board folder). Same mechanics as board 1 (keys, as-is checkboxes, autosave, Export), with four answers:
A better / B better / Both acceptable (tie) / Both wrong, and a visible "Tie is fine" line.

30 base pairs plus 6 swapped repeats of first-half pairs, placed 8 to 14 questions later, so the first
thing the board measures is rater consistency (17/32 agreement has a 95% interval of 0.35 to 0.71).

Every pair was looked at side by side before it went in; 30 looked-at pairs were dropped for a visible
defect (empty mid-page band, sparse full-width labelled panel, squeezed table with wrapped labels, the
broken share bridge). The key records, per pair, which axis differs:

| axis | pairs |
|---|---|
| form (table vs columns) | 17 |
| arrangement | 10 |
| lead | 2 |
| split | 1 |

Difference spread: 0.26 to 0.88 (10 pairs at 0.26 to 0.42, 3 at 0.54 to 0.62, 17 at 0.81 to 0.88).
Styles: morgan-stanley 9, citi 8, default 7, goldman-sachs 3, jp-morgan 2, G auto 1. Page types: DCF
(most), selected public companies (2), valuation summary football field (1). Contents: 12, at most 5 per
content.

## 5. Renderer and layout issues seen (for N and the compose owner)

- jp-morgan frames leave empty bands mid-page on most stacked layouts; most jp-morgan pairs were dropped.
- Full-width labelled panels with short values look sparse; strict passes them.
- Squeezed tables wrap labels into 3 lines and shrink the font well below the rest of the page.
- Mid-page empty bands pass strict.
- Columns redraw leaves "% growth" and "% margin" rows in the table under the chart (by design, but it
  reads as a half-table).
- Citi 1056 frames put notes very close to the page bottom.

## Limits

- The measure is calibrated on 9 labelled pairs; its weights are judgement, not fitted.
- "Clearly different" is about layout, not quality; the board is there to find out whether the owner
  prefers either side, and how consistently.
- Bridge redraw is untested on real content because the corpus has none that qualifies.
