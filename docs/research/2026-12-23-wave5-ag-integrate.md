# Wave 5 AG: the best configuration, end to end, and board 4

Protocols: `docs/research/protocols/AG-integrate.md` (with deviation D1) and
`docs/research/protocols/Board4-human.md` (with amendment B4-1). Both were registered before any data was collected.
Drivers: `scripts/wave5_ag.py` and `scripts/wave5_ag_board.py`. Outputs are local, outside the repo, in
`firm-memory-wave5-ag/` and `firm-memory-human-pairs/board-4/`.

## Short version

- **Test 1 (K's 478 frames): best passes its decision rule.**
  - Frames with zero valid picks: 274 for K, 214 for best.
  - Frames with two or more picks: 68 for K, 164 for best.
  - Frames with a choice of page form: 44 for K, 129 for best.
  - Best beats V's 239 / 136 / 99 on all three counts.
  - Against K-today, best gains 69 frames and loses 2.
- **The registered "no centring" choice fails the harm rule on counts.**
  - The `best+centre` ablation is better on all three counts: 206 / 170 / 134. It gains 8 frames over best and loses none.
  - By the rule we registered, dropping centring is therefore named harmful *on the counts*.
  - We still keep it dropped, because of the eye data. All 8 rescued frames are centred pages. In the three I looked at, the empty band sits under the title, the pattern the owner rejected on board 3.
  - The trade is reported, not hidden. Your call is listed under "What would change plans".
- **Test 2 (20 real-content pages): best scores 11/20 on the primary, the same as W.**
  - No page is gained or lost.
  - Median layout distance is 0.219, against W's 0.217. Against W, best wins on 4 pages, loses on 4 and ties on 11.
  - AD's balance step left all 19 drawn pages "as drawn". The pieces after W add nothing on these pages.
- **Test 3, corrected 23 December.** The check flagged zero foreign numeric tokens in 774 specifications from test 1 and the assessed subset of test 2. Only 19 of 20 pages rendered per arm. The original summary called this “0 invented numbers” and counted 20 drawn pages. The [replay](pipeline-evidence-audit.md) shows why the check cannot establish factual accuracy.
- **Test 4: the suite is green.** 1260 passed and 6 skipped, after the merge of `research/benchmark-validity`. Before the merge it was 1212 passed.
- **Board 4 is built.** It has 24 items: 17 real-versus-ours pairs, 4 repeats and 3 attention checks.
  - 3 of Q's 20 pages were excluded as broken.
  - The extra G/L stratum was dropped (amendment B4-1).

## Test 1: K's 478 frames

| arm | zero-valid | ≥2 picks | choice of form | gained / lost vs K-today | gained / lost vs best |
|---|---|---|---|---|---|
| K (sweep4, recorded) | 274 | 68 | 44 | | |
| K-today (drift control) | 281 | 68 | 44 | | |
| **best** | **214** | **164** | **129** | 69 / 2 | |
| best-calib (no calibration, no anchor) | 234 | 144 | 109 | 47 / 0 | 7 / 27 |
| best-wide (wide off) | 251 | 82 | 51 | 35 / 5 | 0 / 37 |
| best-balance (balance off) | 218 | 157 | 122 | 66 / 3 | 0 / 4 |
| best-tables (tables=True off) | 214 | 164 | 129 | 69 / 2 | 0 / 0 |
| best+centre (balance=True) | 206 | 170 | 134 | 76 / 1 | 8 / 0 |
| best-anchor (8 auto frames only) | 2 of 8 | 3 | 3 | 3 / 0 | 0 / 0 |

**Drift.** K-today is 7 frames worse than K's recorded sweep (281 against 274). V found the same 281.

**What each piece contributes to the counts:**
- `wide` matters most: 37 frames lost without it.
- Calibration is next: 27 lost and 7 gained without it.
- AD's row stretch adds 4.
- `tables=True` changes nothing at the frame level.
- The notes anchor changes nothing on the 8 auto frames.
- Conventions were not ablated, as registered, since they never reject.

**Where best still has zero picks, by house:** Goldman Sachs 65, Morgan Stanley 40, default 38, Citi 36, JP Morgan 33, auto 2.

**Picks:**
- By page form: table 319, mixed 179, football field 84, chart 7, bridge 1.
- None of best's picks is framed, which is what "no centring" means.

**Convention advisories on best's picks:** palette 0, source/units 12. The two checks that are not recommended, formats and alignment, flagged 168 and 251 picks. That agrees with AA's finding that they are too noisy to switch on.

**Continuation (D1).** Continuation pairs were dropped from the run after 141 frames, because they made it too slow. Within those 141 frames, 47 had a continuation pair. The count is not comparable to a full run.

**Decision.**
- Best is the recommended configuration under the registered rule: (1) to (3) are all better than V's numbers, and it loses 2 frames against K-today (at most 5 were allowed).
- On the harm clause, only `best+centre` beats best on all three counts without losing more frames.
- I rendered 3 of its 8 rescued frames: SOHO3.1 for Citi, MQ-DCF for Citi, and SOHO2.3 for Citi.
  - All three are legible and complete.
  - Each has a visible empty band between the title block and the body.
  - The DCF page also has a second band between its two tables.
- That is the board-3 pattern. The eye evidence and the counts disagree, so this is left as an owner decision.

## Test 2: the 20 Q/W real-content pages

| arm | primary | primary, with table collisions | layout distance median | foreign numbers |
|---|---|---|---|---|
| W (re-drawn today) | 11/20 | 11/20 | 0.217 | 0 |
| AE-composite | 11/20 | 11/20 | 0.219 | 0 |
| best | 11/20 | 11/20 | 0.219 | 0 |

**Against W:** no page gained or lost on the primary. On layout distance, best wins on 4 pages, loses on 4 and ties on 11. CITI-DCF does not draw in any arm.

**Against AE-composite:** identical. AD's balance step returned "as drawn" on every drawn page, because the teardown profile already sets `justify` and the notes frame.

The prediction (at least 11/20, no page lost, median no worse than W's) is met only in part. The median is 0.002 worse.

**Pages that fail the primary under best:**
- CITI-DCF: does not draw.
- CITI-FF: scale 0.8, with collisions.
- CV-COMPS: type at 0.62 of house size.
- CV-PREC: 0.75.
- EV-DCF: 0.52.
- KR-COMPS: 0.85.
- MO-PREM: smallest type 0.82.
- MO-DCF: smallest type 0.73.
- MS-DCF: 0.84 / 0.74, with 2 wrapped cells.

**Faces.** I converted five renders to PDF with `FONTCONFIG_FILE` set (GS-DCF, JPM-DCF, KR-COMPS, MO-PREM, MS-FF). The embedded faces match the faces each slide asks for: Arial on four, Nunito Sans on KR-COMPS.

## Board 4: real page or ours

The board is at `firm-memory-human-pairs/board-4/index.html`. The key is `board-4-key.json`, chmod 600, and is not in the repo. It holds 24 items:
- 17 pairs: Q's 20 pages minus 3 exclusions. Each pair shows the real bank page beside our best render in "Kestrel Lane Advisory", with sides chosen at random.
- 4 repeats, shown with sides swapped, each at least 8 items after its first showing.
- 3 attention checks.

**Excluded as broken (3 of 20), each looked at:**
- CITI-DCF: our render does not draw.
- CITI-FF: overlapping reference-line labels (4 collisions), and the implied value columns are missing.
- EV-DCF: type at 0.52 of house size, which is unreadable.

**Kept, with known flaws the owner may notice:**
- CITI-PREM: a duplicated median label ("40%: 40%").
- GS-FF: a duplicated offer label.
- CV-COMPS: small type.
- MO-DCF and MO-PREM: long notes that run to the page edge.
- GS-PREC and JPM-COMPS: company logos are replaced by text names.
- JPM-FF and MS-FF: a chart design different from the bank's.

**Attention checks** (amendment B4-1). These are G/L pages drawn deliberately broken:
- a squeezed G-KR-PREC;
- L-MO-COMPS with body type at 0.55 and title type at 1.6;
- G-EV-COMPS in a garish palette.

I looked at all three, and each is clearly broken.

**Masks.**
- Bank marks are hidden with grey boxes: logos, page numbers and wordmark footers.
- Our page numbers, logo block and Kestrel footer are hidden the same way.
- Each box goes on both sides, so a box alone does not reveal which page is real. The exceptions are a few boxes that would cover our notes text: those go on the real page only, as do our footer boxes on ours only.
- I checked every pair image after the final masks.

**Not checked:** the board was not opened in a browser. Its script passes `node --check`, and all 48 image references resolve.

## What failed, and limits

- The continuation step made the sweep too slow on dense tables: up to about an hour per frame, with 15 workers. It was dropped mid-run (D1).
- Test 2 shows that today's pieces after W do not move the real-content pages. The remaining failures are type-scale failures (5 pages), plus collisions and missing columns on CITI.
- V's deck-level view (secondary b) was not run: V's output directory no longer exists.
- The `best+centre` rescue was eye-checked on only 3 of its 8 frames.

## What would change plans

- If the owner accepts a title band on dense pages, `balance=True` (centring) should replace `"stretch"`. It is worth 8 frames, and loses none.
- If board 4 shows our pages are distinguishable, and the reason chips point at type size or chart design, the next work is the 5 type-scale pages and a bank-style chart for the football field, not composition.
