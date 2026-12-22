# Wave 5 AA: where the empty space sits, and convention checks

- **Protocol:** `docs/research/protocols/AA-gap-position.md`, commit fd8633b. It was committed before the thresholds were fitted, before any held-out page was measured with the new features, before the sweep, and before any convention check ran.
- **Driver:** `scripts/wave5_aa.py`.
- **Outputs:** `<workspace>/firm-memory-wave5-aa/`. Files: `bands.jsonl`, `fit.json`, `test.json`, `sweep.jsonl`, `sweep-stats.json`, `conventions.json`, `sheet-admit.png`, `sheet-reject.png`, `sheet-midonly.png`, `eye/`.
- The `private-real-mid-*.png` sheets show real pages with their banks' marks. They stay outside the repo and must not be shared.
- No model calls were made. Board-3 answers and key were not opened.

## Summary

1. **Position matters, and real pages show it.**
   - On real calibration pages, a tall band with a ruled table or chart below it is rare: 2.0% of pages above 0.13 of the content height.
   - Almost every tall "mid-page" band that wave 4 Y counted sits above plain note or source text. As a page, that is space after the last exhibit.
   - All 9 of Y's bad admits have a band of 0.20 to 0.25 with an exhibit below it. So do all 3 seeded band pages.
2. **The registered position rule G is not supported.**
   - It catches 9/9 bad admits and 3/3 seeded band pages (tests 2 and 3 pass).
   - It fires on 8.9% of held-out real pages (23/257), against a bar of 5%, so test 1 fails. STRICT's band rule fires on 23.7% of the same pages.
   - The failure comes from the tail limit (19 pages), not the mid limit (5 pages, 1.9%).
   - 18 of the 23 firings come from 3 of the 12 held-out filings: house style again, not page error.
3. **A tail limit cannot be dropped.**
   - Post hoc, G without its tail limit would admit 37 zero-pick frames.
   - All 12 sampled by eye are content packed into the top half with the notes far below: the second failure the brief names.
   - Real banks leave large tail space often enough (calibration P97.5 = 0.42) that a limit fitted to them is too loose for our pages.
4. **G on the sweep is a small change, and partly a wrong one.**
   - 6 frames gained and 1 lost. 71 candidates newly valid and 19 newly rejected.
   - By eye, 1 of the 6 gained pages is fine; 5 are packed into the top.
   - 4 of 12 newly rejected pages deserve it. 8 are acceptable pages with a 0.125 gap between exhibits.
   - The shape limit (0.10 = pixel 0.13 minus the registered 0.03 offset) is too tight for our renders.
5. **Convention checks** (advisory, opt-in):
   - **Recommended on:** the colour check and the source/units check.
   - **Not as registered:** the number-format check (its decimals sub-check fires on real and clean tables) and the alignment check (two-column key–value tables are left-aligned by design).

## 1. Band features on real pages and our renders (pixel; step 1)

**Sample.** All 846 real pages from Y's set (589 calibration, 257 held out), plus:
- Y's 12 admitted renders;
- S's 8 clean and 20 seeded pages;
- K's 187 strict-valid picks.

**Bands.** Every ink-free band taller than 0.10 of the content height, classified by:
- position;
- the kinds of the blocks above and below;
- how much of the width the ink fills just above and just below;
- the share of inked rows below;
- the widest inked row below;
- the tallest inked run below.

Page-level measures: the gap from the last content to the notes, the vertical centre of ink, and the extent.

Calibration pages (589):

| | real (cal) | K clean picks | Y bad admits (9) | Y fine admits (3) |
|---|---|---|---|---|
| pages with a band labelled mid by position alone | 65 (11%) | 36 (19%) | 9 | 2 |
| pages with 2 or more bands | 2 (0.3%) | 16 (9%) | 6 | 1 |
| median mid height | 0.12 | 0.12 | 0.23 | 0.26, 0.29 |
| tail band P95 | 0.60 | 0.17 | — | 0.15, 0.21 |

Reading the 24 real pages with a mid band of 0.15 or more (private sheets):
- 15 have only notes or a source line below. That is tail space in all but name.
- The real gaps between two exhibits are few:
  - bullets above a chart (two CenterView pages, 0.17 and 0.26);
  - Jefferies' precedents above implied values (0.19);
  - some Kroll pages, where a corner "DRAFT" triangle reads as a tall mark below.
- The "exhibit below" test in the protocol is: below_ink at least 0.09, and either the widest row at least 0.40 of the width or a run at least 0.05 of the page tall. It separates the two cases on every page looked at, except Kroll's triangle.

Features that did not separate real from bad:
- band height alone;
- how much of the width the blocks fill above or below the gap (real P25 to P75 of the fill below a mid band is 0.22 to 0.69; ours is 0.17 to 0.94);
- the ratio of text-line heights below to above;
- the centre of ink (real P10 to P90 is 0.27 to 0.52, so real pages are packed toward the top as often as ours).

## 2. Registered test of G

Fitted limits, by the protocol's procedure on calibration pages:
- pixel: max_mid 0.13 and max_tail 0.42 (calibration firing 2.0% and 2.2%);
- shape: 0.10 and 0.39 (`compose.GAP`).

| test | bar | result | |
|---|---|---|---|
| 1. held-out real pages (pixel) | ≤ 5% | **23/257 = 8.9%** (mid 5, tail 19); STRICT band 61/257 | fail |
| 2. Y's bad admits (shape) | ≥ 8/9 | 9/9 (pixel 9/9) | pass |
| 3. S seeded band pages (shape) | 3/3 | 3/3 | pass |

Also reported:
- Y's fine admits flagged: 2/3. GS6 and SOHO1.4 both have a real exhibit below a gap of 0.19 to 0.25.
- S sparse pages: 1/2 (strong caught).
- S clean bases: 0/8.
- Other S seeds: 0/18.

The brief's bar was "10 of 12 bad admits". Y called only 9 of its 12 admits bad, so the bar was scaled to 8/9 at registration.

**Verdict: not supported.** `compose.GAP` is added as an opt-in calibration and labelled not supported. STRICT is unchanged.

Per-filing firing on held-out pages:
- 7/20, 6/98 and 5/15 in three filings;
- 3/17, 1/14 and 1/19 in three more;
- none in the other six.

## 3. Sweep of wave 3 K's 478 frames (today's renderer, 19,026 candidates)

| | STRICT | GAP (registered) | mid only (post hoc) |
|---|---|---|---|
| frames with ≥ 1 valid | 197 | 202 | 233 |
| frames with ≥ 2 valid | 96 | 101 | 129 |
| zero valid | 281 | 276 | 245 |
| valid candidates | 638 | 690 | 875 |
| frames gained / lost vs STRICT | | 6 / 1 | 37 / 1 |
| candidates newly valid / newly rejected | | 71 / 19 | 256 / 19 |
| band rejections (first rule) | 713 | 311 | 126 |

- STRICT reproduces Y's counts exactly (281 / 197 / 638).
- Under GAP, ragged becomes the first rule hit for 1,002 candidates, against 652 under STRICT: the band rule no longer gets there first.

**Eye check.** Calls were made page by page, before totals.

- **Newly admitted, GAP:** all 6 gained frames (`sheet-admit.png`).
  - Fine: 1 (SOHO1.1 morgan-stanley, tail 0.16; Y also called this one fine).
  - Not fine: 5 (MQ-DCF-v1 citi and default, SOHO1.1 1600, SOHO3.1 citi and 1600). Each has side-by-side exhibits ending 60 to 70% down the page and a tail of 0.31 to 0.38 above the notes. That is the brief's "packed into the top".
- **Newly rejected, GAP:** 12 of 19, seed 20261227 (`sheet-reject.png`). Every one has a shape mid band of exactly 0.125, four grid rows.
  - Rejection deserved: 4 (CV-DCF-v1 citi: a gap between two tables that reads as a missing exhibit; CV-DCF-v2 gs c1; CV-DCF-v2 gs c4: a narrow table over an empty right half; MO-DCF-v2 1600 gs: everything in the top half).
  - Acceptable pages lost: 8, including KR-COMPS-v2 jp-morgan, GS-DCF-v2 ×2, MO-DCF-v2 ×2 and CV-DCF-v2 gs c6 and c9. Each has a moderate gap between a projections table and the panels under it, like Y's fine GS6.
- **Post hoc, mid only (no tail limit):** 12 of the 31 extra gained frames (`sheet-midonly.png`). 0/12 fine. Every page has its exhibits in the top 30 to 50% and an empty half above the notes (tail 0.44 to 0.72).

**What the sweep says.**
- At 0.125, a mid gap is not a defect. At 0.19 and above (Y's admits), it is.
- Tail space above 0.30 on our renders looks unfinished, even though real pages print that much: 4.6% of calibration pages and 14.8% of held-out pages.
- The real-page calibration therefore cannot set either limit on its own: real pages are the wrong reference for the tail.
- Next registered test, not run here: a mid limit of about 0.17 in shape and a tail limit of about 0.20, set from our own eye-checked renders, with real pages used only as a ceiling on false rejects.

## 4. Convention checks (`src/firm_memory/conventions.py`)

The checks work from the spec or the slide XML. They are opt-in: `compose.compose(..., conventions=True)` and `compose.distinct(..., conventions=True)` attach `pick["advice"]` and never reject. `conventions.check(slide, xml, style)` runs them standalone.

| check | seeded mild | seeded strong | other S pages | K clean (187) | Q real specs (20) | registered call |
|---|---|---|---|---|---|---|
| C1 formats (XML) | caught (neg, dec) | caught (dec only) | 10/26 | 77 (41%) | 3 (spec) | **not recommended** (real 3 > 2, clean 41%) |
| C2 source / units | caught (source) | caught (source) | 0/26 | 0 | 2 (units: EV-PREM, KR-COMPS) | **recommended on** |
| C3 off-palette colour | caught (E2EFDA) | caught (ED7D31) | 0/26 | 0 | n/a (no colour in a spec) | **recommended on** (real untested) |
| C4 number alignment (XML) | caught | caught | 17/26 | 173 (93%) | 0 (spec align) | **not recommended** |

Why C1 and C4 fail, from the records:
- **C1.** All false alarms come from the `dec` sub-check. Real and clean tables mix decimals among percentages (premiums of 40% beside growth of 5.0%) and among multiples. Without `dec` (post hoc): clean 0/187, real 1/20 (a "$ 7,209" vs "$5,722" spacing mix in GS-DCF, probably typed by the transcriber). That still catches the mild seed (bracket and minus negatives mixed) but not the strong one.
- **C4.** The renderer left-aligns the value column of two-column key–value tables ("9.75x – 10.75x", "~$3,535"), as banks do. A post-hoc "mixed alignment within a column" rule has no false alarms but misses both seeds, because the seeds change the whole column.

A number-format and alignment check that works will need to know the column's role (series vs key–value). That is the follow-up.

## Code (opt-in; full suite 1,155 passed, 5 skipped after merging research/benchmark-validity)

- `compose.rule_values(...)["bands"]`: [(position, top, height)] for every empty band taller than 0.10 (`compose._bands`).
- `compose.score(..., max_mid=None, max_tail=None)`: with `max_mid`, the band rule is position-aware.
- `compose.GAP` (STRICT with `max_mid` 0.10 and `max_tail` 0.39), in `CALIBRATIONS["gap"]`. Not supported; do not switch it on.
- `compose.compose / distinct (..., conventions=False)`.
- `firm_memory.conventions`: `formats`, `source_units`, `off_palette`, `alignment`, `alignment_spec` and `check`.
- Tests: `tests/test_compose.py` (band positions, GAP, advice is opt-in and never rejects) and `tests/test_conventions.py`.

## Not checked

- The eye calls are the agent's, not the owner's. Y's fine and bad labels were taken as given.
- The shape offset of minus 0.03 came from Y's clean-page measurements. It was not re-measured on gap pages. Here shape ran 0.02 to 0.07 below pixel.
- The palette check was not tested on real pages; banks' palettes come only from extraction. Source/units and formats false alarms on real pages rest on 20 transcribed specs, whose own typing noise counts against the checks.
- C1's strong seed is caught only by the decimals sub-check, the one that also raises the false alarms.
- `graphify update` was not run (the graph lives in the main checkout).
