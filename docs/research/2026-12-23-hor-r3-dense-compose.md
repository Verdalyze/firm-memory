# HOR-r3 dense compose: side commentary columns and re-planning after copy cleaning

- **Protocol:** [protocols/HOR-r3-dense-compose.md](protocols/HOR-r3-dense-compose.md), committed in 4af835e before any after page, sweep or fill call.
- **Code (opt-in, test-first, 8 tests):**
  - `compose.candidates(dense=True)`, `redrawn(dense=True)` / `as_ranges_table(keep_side=True)`, `distinct(dense=True)`, `notes_row`, `_prefer_side`;
  - `generate.add_fill(side=True)`, `short_firm`, `replan`.
  - Defaults are unchanged. The golden test passes. The renderer was not touched: it already draws a side column beside a football field with a strip. Only compose and the fill had refused to use it.
- **Driver and outputs:** `<workspace>/firm-memory-hor/r3-dense-compose/` (`hor_r3.py`). The real pages there carry bank marks, so the folder stays local.
- **Models:**
  - `claude-sonnet-5-5`: 2 calls of 120, $0.15. This was one new fill (MQ-DCF-v1) and its repair. Every other fill is r1's, cleaned by r2.
  - `claude-opus-5-5`: 24 of 30 calls, $0.59, as the blind band rater.
  - Total $0.75.
- **Owner answers:** not opened.

## Short version

**Not supported. The registered bar fails on 3 of 6 criteria: density, bands, and frames lost.**
- **What worked:**
  - **Aggregate frame counts beat r1:** zero-valid 166, ≥ 2 picks 203, choice of form 139.
  - **Copy tells are cleared on 95.8% of pages.**
  - **Numbers are clean.**
  - **Football fields now carry a methodology column and an assumption box beside a strip or a reference group.** By eye, this is the most bank-like change on these sheets.
- **What failed:**
  - **The ink ratio fell** from 0.626 to 0.584.
  - **Bands remain** on 6 of 18 pages by my eye and on 11 of 18 by Opus.
  - **10 frames are still lost against r1's policy.**

| registered criterion | result | |
|---|---|---|
| 1. Short-set median ink ratio ≥ 0.80 (from 0.626) | **0.584** (n = 18; the same 18 frames were 0.626 before); higher on 6 of 18; 7 of 18 at ≥ 0.80 | **FAIL** |
| 2. ≤ 2 of 20 short-set after pages banded, by me and by Opus | **me 6 of 18, Opus 11 of 18** (2 frames have no page). Opus controls: real pages 0 of 4 banded, r1's two known-banded pages 2 of 2 | **FAIL** |
| 3. K counts with copy on: zero ≤ 169, ≥2 ≥ 192, form ≥ 135, 0 lost vs r1 policy | **166 / 203 / 139** (pass), but **10 frames lost** and 13 gained vs r1 policy | **FAIL** (0 lost is not met) |
| 4. ≥ 95% of the 283 pages with a tell are cleared | 271 / 283 = **95.8%**: 751 primary tells → 5; the 10 lost pages count as not cleared | PASS |
| 5. 0 foreign numbers; each fill number in its own quote | 0 foreign tokens on 696 drawn pages; 0 fill problems (`check_fill` on every cleaned fill, the new one included) | PASS |
| 6. Golden test and full suite green | see the end | PASS |

## 1. What the change did

**(a) Side column beside a strip or reference group.**
- Under r1's policy, 1 frame had a football-field chart with a side column as its first pick. Under r3 there are 8.
- Picks with any side column: 61.
- Examples:
  - **SOHO3.2@7:** the chart, a methodology column and a "Key inputs" box. Ink 0.80 → 0.94. On the sheet it reads as a finished summary page.
  - **GS-FF-v2-s4@0:** previously a ranges table with bands. Now a chart, methodology, "Selected assumptions" and the implied-metrics strip.
  - **GS-FF-v1@5:** gains a "Tax asset and DCF inputs" box under its methodology.
  - **The gained GS-FF-v2-s2 / -s3 frames.**

**(b) Side column preferred over a full-width first row of short bullets.**
- First picks with a notes row fell from 20 under r1's policy to 11.
- The fallback did what it is for. On SOHO3.1@6 and @8 no other layout is valid, so the notes row stays, and both pages keep r1's two bands.

**(c) Re-planning after copy removal (the `replan` ladder).**
- 92 frames ended on a fill variant and 385 on the clean slide.
- **The short firm name never decided a frame.** "Kestrel Lane" was placed in source lines and footnotes only, and in every frame `clean-short` was rejected for the same reasons as `clean`. r2's exploratory 3 recoveries came from shortening the name everywhere: titles, subtitles and panels.

## 2. Frames (K's 478)

| arm | zero-valid | ≥2 picks | choice of form |
|---|---|---|---|
| r1 policy | 169 | 192 | 135 |
| r2 clean policy | 175 | 189 | 135 |
| **r3 policy** | **166** | **203** | **139** |

**Gained vs r1's policy (13):**
- GS-FF-v2-s2 @1, @3, @7, @8, @9;
- GS-FF-v2-s3@7;
- MQ-DCF-v1 @1, @3, @7 (the new fill);
- MS-FF-v1 @5, @9;
- MS-FF-v2-s4@7;
- SOHO1.3@1.

**Lost vs r1's policy (10):**
- 8 are r2's losses, not recovered: CITI14.a@6, EV-PREC-v2@1, @7, GS-FF-v2-s2@6, KR-COMPS-v1@5, MQ-DCF-v1@2, SOHO1.1@6, @7.
- 2 are new: GS-FF-v2-s3@6 and MS-FF-v2-s2@0. r2 drew both through its fill variant, which added only footnotes to a football field with a strip. The registered ladder has only the side-column fill, and with the side column neither frame composes.

**Lesson.** Re-planning needs the old placement as a rung too, not only the new one. It also needs more than a re-run of compose on a cleaned slide: in every lost frame the cleaned content has no valid layout at all, mostly through fit and orphan rejections.

**MS19@4** did not finish, as in r1 and r2. It counts as zero-valid, which is conservative.

## 3. Density: why the bar failed

- **Two of the three short-set valuation summaries got no fill.** SOHO1.2@0, SOHO2.2@0 and GS-FF-v1@3 drew the side-column fill, but no layout was valid (ragged, orphan, fit). They fell back to the clean ranges table, with a band between the table and the reference cards. Their ink stayed at 0.43–0.60.
- **The ink ratio does not reward the bank-like change.**
  - GS-FF-v2-s4@0 went from a ranges table (0.305) to a full chart page with a commentary column (0.276).
  - A chart has white space between its bars, while a dense table carries rules on every line.
  - The Goldman Bumble real pages (ink 0.312) are filled yellow and grey, so the 5 GS-FF frames cannot reach 0.8 with any content.
- **The copy pass removed content.** On EV-PREC-v2.a@1 the cleaned fill lost its one-row box. The page then took a full-width bullets row, because its bullets run over 150 characters and so are not "short", and its ink stayed at 0.57. EV-PREC-v2.a@3 went from 0.62 to 0.53.
- **Where it rose:**
  - SOHO3.2@7: 0.80 → 0.94;
  - GS-FF-v1@5: 0.34 → 0.39;
  - SOHO3.1@0: 1.07 → 1.15;
  - GS-FF-v1@2: 0.47 → 0.49.

## 4. Bands (the 20 short-set pages)

**My count.** I read the after pages alone first (`eye-alone-01…05.png`, recorded in `eye-bands.json` before the sheets or Opus). I counted 6 banded:
- SOHO3.1@0: an empty block, about 2/3 of the width, under the short methodology;
- SOHO3.1@6 and @8: r1's two bands, kept;
- SOHO1.2@0 and SOHO2.2@0: table to cards, on the clean fallback;
- EV-PREC-v2.a@1: under the full-width criteria row.

Not counted, but noted:
- SOHO2.1@0 and SOHO3.1@2 have tall empty side columns;
- CV-DCF-v1@0 and GS-FF-v2-s4@0 have about 5–6% space above the notes.

**Opus, blind (`bands.json`).**
- It marked 11 of 18 as banded.
- It agrees with me on all 6, and adds SOHO2.1@0 plus 4 "above notes" pages: CV-DCF-v1@0, EV-PREC-v2.a@3, GS-FF-v1@3 and GS-FF-v2-s4@0.
- **Calibration:** it marked 0 of 4 real pages and 2 of 2 known-banded r1 pages. That is consistent with the owner rejecting band pages on board 3.

**On space above the notes.** The protocol counted bands "between exhibits or under the title". Opus also counts space above the notes, and real pages do not show it. So my count is the lenient one.

## 5. Gained frames, by eye (10 seeded, `sheet-gained-01…03.png`)

- **7 of 10 are football fields with a side column** (methodology, implied metrics or assumption box).
  - The GS-FF-v2-s2 / -s3 pages are full, chart-led pages and look finished.
- **MS-FF-v1@5 and @9** are ranges tables with a methodology column and a "Key assumptions" box. The type is small (about the 7 pt floor), and @9 has empty space under the side column.
- **MQ-DCF-v1@1** has a full-width methodology row (its bullets are long, so the preference does not apply) and a gap above the tables. **@7** reads well, as three columns.
- **MS-FF-v2-s4@7** is the clean chart (it was also gained in r2).

## 6. Manifest

- `manifest.json` lists r1's 17 proxy frames (r2's set), `{page, ours_png, real_png}`, for later bank-made scoring.
- Board 4's Q transcription pages are drawn straight from their specs, with no compose and no fill. This change does not touch them.

## What failed, and what I did not check

**Failed:**
- The density bar: 0.584 against ≥ 0.80. The ink ratio penalises chart-led pages and cannot be met on Goldman Bumble.
- Bands: 6 by me and 11 by Opus, against ≤ 2.
- 10 frames lost against r1's policy:
  - the side-only fill ladder lost 2 that r2 kept;
  - re-running compose did not recover r2's 8.
- The short firm name in source lines and notes alone never helped.
- The side-column fill made no valid layout on SOHO1.2, SOHO2.2 and GS-FF-v1@3. It probably needs a commentary-only rung (no assumption box) or a narrower box.

**Not checked:**
- Owner or proxy scores.
- Type sizes (`pdffonts`).
- Pages beyond the first pick.
- The other 3 gained frames.
- Whether a banker reads "Kestrel Lane" in a source line as natural.
- Whether Opus's "above notes" bands matter to the owner.

**Hooks (not built):**
- A ladder rung "fill without the side column" (r2's placement), so that re-planning can never lose a frame r2 kept.
- A commentary-only side rung for summaries.
- A density measure that does not count table rules and background fills as content.
- A renderer option that lets labelled and bullet panels stretch (wave 5 AD's open item), which would close several of the remaining bands.

## Tests

Full suite after merging `research/benchmark-validity` and `hor-r3-base` again (both already contained): 1364 passed, 8 skipped; golden test green.
