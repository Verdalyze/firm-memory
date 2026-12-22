# HOR-r2 graded-proxy: a single-page tell count as a graded reward

Protocol: [protocols/HOR-r2-graded-proxy.md](protocols/HOR-r2-graded-proxy.md), committed (9e75cd6) before the first panel call. Code: `scripts/hor_proxy.py` (`tells`, `r2stage`, `r2panel`, `r2score`), tests in `tests/test_hor_proxy.py`.

Raw panel replies, staged images, contact sheets and the second-pass script stay outside the repo in `firm-memory-hor/r2-graded-proxy/`, because the real pages carry bank marks. Only aggregates appear here. Owner labels were read only by the exploratory step (d), and only aggregates are reported.

## Short version
- **The registered bar fails: 2 of 4 criteria hold.** The primary score (consensus tell count) is not adopted as the round-3 reward. **This is a negative.**
  - (1) Sensitivity: the count drops on **6 of 10** changed pages (bar ≥ 7). **Fail.**
  - (2) Stability: on the 7 byte-identical pages the median |after − before| is **1.0 tell** (bar ≤ 0.5). **Fail.**
  - (3) Real pages score lower and the score is not degenerate: mean 3.9 real vs 5.9 ours (12 pages), 8 of 12 real pages inside our range. **Pass.**
  - (4) Test-retest Spearman over the 17 after pages: **0.87** (bar ≥ 0.6). **Pass.**
- **Why it fails:** the count is stable in rank across pages, but its noise on one page (about ±1 tell) is as large as the effect of the r1 fixes (−0.9 tell on average). Byte-identical pages moved by +0.9 on average.
- **The secondary score does better, but it decides nothing.** The judge's 0–100 "bank-made" confidence rose on **8 of 10** changed pages. On identical pages it moved a median of 2.3 points. Real pages scored 56 against our 37, and its retest Spearman is 0.93. That is promising, but it was registered as secondary. Its result is exploratory until a fresh registered test.
- **Unlike r1, the score is no longer saturated.** One real page (CV-COMPS) gets 0 tells, and one of ours (CV-DCF) gets 2 against its real page's 1. A single-page judge without the pairwise comparison does give graded values.

## Results (primary = consensus tell count; secondary = 100 − bank_made so that lower is better in both)

| bar | primary | registered bar | secondary (exploratory) |
|---|---|---|---|
| (1) changed pages improved | 6 / 10 | ≥ 7 | 8 / 10 |
| (2) identical pages, median abs change | 1.0 tell | ≤ 0.5 | 2.3 points (of 100) |
| (3) mean real vs mean ours (12 pages) | 3.9 vs 5.9 | real < ours | 43.7 vs 62.8 |
| (3) real pages inside our range | 8 / 12 | ≥ 3 | 8 / 12 |
| (4) retest Spearman, 17 after pages | 0.87 | ≥ 0.6 | 0.93 |

- **Per-page detail, as aggregates:**
  - Changed pages: the mean change is −0.9 tell. The deltas were −5, −1 (×5), 0 (×3) and +1.
  - Identical pages: the mean change is +0.9. The deltas were −1 (×2), 0, +1 (×2), +2 and +4.
  - Retest: the mean |difference| is 1.1 tell. 6 of 17 pages were identical, and the largest gap was 3.
- **Ranges:** ours (after, 12 pages) 2–11; real 0–12. Over all 17 pages, the before mean is 6.8 and the after mean 6.6.
- **Raw tells per judge (exploratory, not registered):** 6 of 10 changed pages improved, and the median |change| on identical pages was 0.67. That is no better than the consensus count.

**Consensus tells by tag (main run):**

| tag | ours, before (17) | ours, after (17) | real (12) |
|---|---|---|---|
| labels and text | 38 | 32 | 11 |
| notes and footnotes | 18 | 20 | 7 |
| spacing and alignment | 18 | 13 | 9 |
| placeholder or wrong content | 13 | 13 | 0 |
| everything else | 28 | 34 | 20 |

- **Labels fell from 38 to 32 after the dedupe fix, which is the expected direction.**
- **"Placeholder or wrong content" (13 on ours, 0 on real) is the clearest gap.** These are content tells, not layout: no target or acquirer names where the bank used client logos, "n.a." cells, and missing units.

## (d) Exploratory: the owner's board-4 misses (aggregates only; n = 3 against 14)
Board 4 showed the before pages.

| | before pages, tells | bank_made | real pages, tells | gap ours − real (tells) |
|---|---|---|---|---|
| owner missed (n = 3) | 4.3 | 36 | 3.7 (n = 3) | +0.7 |
| owner hit (n = 14) | 7.3 | 26 | 4.0 (n = 9) | +2.9 |

- **The direction matches the owner.** Pages he failed to tell apart carry fewer tells and look more bank-made to the panel.
- **With n = 3 this is a hint, not a finding.**

## Checks
- **Inputs.** I read the gridded before | after | real sheets for all 17 pages, then the cropped and erased contact sheets. I re-cropped 8 pages after the first look (title slivers left at the top) before registering. The 7 identical pages stay byte-identical after preparation.
- **Spot check of consensus tells against the images.** I checked 25 tells on 3 images (CITI-PREM before, GS-PREC before, the real MS-FF):
  - **20 are visibly true.** Examples:
    - the duplicated "Median: 40%: 40%";
    - "Rehab Median: 8.9 x: 8.9 x";
    - a note split mid-sentence across columns;
    - median lines running through bar tops;
    - unreferenced footnotes;
    - the lowercase "c" badge and the drop-shadow callout on the real page.
  - **3 come from my preparation:**
    - two real chart labels clipped by the MS-FF crop (a residue disclosed in the protocol);
    - a "no unit" tell on GS-PREC, whose unit was in the cropped subtitle.
  - **2 are false:** "only Equity Value is tinted" (another row is too), and "empty right margin" (a normal margin).
- **Our page bar is an artefact.** After erasing, it leaves a short vertical stroke at the bottom right of our pages. Judges flagged it, or a similar erase or crop residue, as a consensus tell on about half of our pages (7 before, 8 after, out of 17 each), against 4 artefact-like tells on the real pages. It is constant between before and after, so it does not affect bars 1, 2 and 4, but it inflates our level in bar 3 by about 0.5 tell per page. **Fix for round 3:** erase the page bar's full box.
- **Second pass.** `firm-memory-hor/r2-graded-proxy/check/recompute.py` was written separately. It re-parses the raw reply text and uses its own matching and component search. It reproduces every number above:
  - 6/10, 1.0, 3.92 vs 5.92, 8/12 and 0.870;
  - secondary 8/10, 2.33 and 0.929;
  - the (d) table.
- **Cost.** 190 calls to `claude-opus-5-5`: 138 main, 51 retest and 1 retry. There were 0 invalid replies. The CLI reported $13.77 and 330k output tokens.

## Round-3 command (works today; registered result says do not use its primary as the reward)
```
env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run --with pillow python scripts/hor_proxy.py tells MANIFEST.json OUT_DIR [JUDGES]
```
- **MANIFEST.json** is a list of `{"page": "<board-4 key, e.g. CV-DCF>", "ours_png": "<path>", "real_png": "<path>"}`.
- **Optional fields:**
  - `crop`: `[top, bottom]` as page fractions;
  - `erase_ours` and `erase_real`: lists of `[x0, y0, x1, y1]` page-fraction boxes.
- **Defaults:**
  - Crops come from the registered table for the 17 board-4 keys, and are (0.15, 1.0) otherwise.
  - Our marks are read from the `.pptx` beside `ours_png`.
  - Real marks come from the board-4 boxes.
  - Real pages in the dropped list (GS-PREC, JPM-COMPS, JPM-FF, MS-DCF, MS-PREC) are not judged.
- **Output.** It writes `OUT_DIR/scores.json` as `{page: {crop, ours: {tells, bank_made, judges, raw_tells}, real: {...} | null, gap, real_dropped?}}` and logs each call in `OUT_DIR/calls.jsonl`. Each page costs 3 calls, plus 3 for its real page.
- **If round 3 needs a reward now:** the evidence favours `bank_made` (higher is better), averaged over more judges. Its noise on identical pages (median 2.3 points) is small next to the changed-page effects seen here (median −6.5 points). That use is unregistered, and the next registered test should decide it.

## What failed
- The registered primary misses bars 1 and 2. The count's per-page noise is about one tell, the size of the effects we are trying to detect.
- **Five real pages could not be used:**
  - client logos sit inside the content on GS-PREC, JPM-COMPS and JPM-FF;
  - hand-drawn circles sit on values on MS-DCF and MS-PREC.

## Not checked
- **No more judges per page.** 5 or 7 judges would shrink the count's noise. This was not tried, and the bars were not re-run with it.
- **One prompt and one model.** Fable and GPT were not tried.
- **The match rule (IoU 0.1 or centres 0.08) was not tuned or varied.** Different thresholds would change counts.
- **Eye-set crops and erase boxes for the 17 keys.** The default crop for other pages is a blunt (0.15, 1.0) and is not validated.
- **No bootstrap or interval is reported for the bars.**
- **I did not re-judge with the page-bar residue fully erased.**
