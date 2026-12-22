# HOR-r3 bank-made reward: is the judges' 0-100 "bank-made" confidence a usable graded reward?

Registered 22 December 2026 on branch `hor-r3-bankmade-reward`, before any model call of this experiment. The scorer
fixes were committed first (8578dd6) and the prepared images were looked at on contact sheets; no model has seen them.
Results are appended at the end; nothing above the results heading is edited once data exists.

## Why
HOR-r2's registered primary (consensus tell count) failed: its noise on one page (about ±1 tell) is as large as the
effect of a fix. Its secondary, `bank_made` (the mean of the judges' 0-100 confidence that a bank's own team made the
page), looked usable but was unregistered: 8/10 changed pages improved, median |Δ| 2.3 points on 7 byte-identical
pages, real 56.3 vs ours 37.3, retest Spearman 0.93. This test decides it, with 5 judges and the known scorer defects
fixed.

## Hypothesis
`bank_made`, averaged over 5 fresh judges per image with our page bar fully erased, is stable on retest, near-constant
on byte-identical pages, higher on real pages than on ours, and rises on pages where a tell was removed.

## Scorer changes since r2 (code: `scripts/hor_proxy.py`, commit 8578dd6; tests in `tests/test_hor_proxy.py`)
- **Page bar.** Our page bar is a zero-width line (`p:cxnSp` "Page bar"); `wave5_ag_board.our_boxes` reads only `p:sp`
  shapes, so r2 never erased it and left a short vertical stroke. `connector_marks` now adds every Logo*/Page*
  connector's box, padded by 0.003 of the page on each side. The enlarged bottom-right corners of all 34 of our
  prepared images (`sheets/corners.jpg`) show no stroke.
- **Crops** (`CROPS`, same on before, after and real):
  - GS-PREC 0.20 → 0.155: r2 cut our unit subtitle "($ in millions) | LTM EV / EBITDA"; it is now kept. (Its real page
    stays dropped.)
  - MS-FF 0.197 → 0.162: r2 clipped two real chart labels ("Adjusted Unaffected Share Price" starts at 0.183 on the
    real page, beside the subtitle). The crop now starts under the title, so the subtitle stays on all three versions.
  - JPM-COMPS 0.155 → 0.168: r2 left the bottom half of our italic subtitle at the top edge. (Real page dropped.)
  - All other crops, erase rules, dropped real pages, the JPEG encoding and the prompt are r2's, unchanged.
- **Judges.** The judge count is a parameter; the default is now 5 (`JUDGES`). The r2 commands keep 3.
- **Reuse.** `tells` takes optional earlier panel folders; a reply on a byte-identical prepared image (same sha256) is
  copied (marked `reused`) instead of a new call. Used only for the arm scoring in step 4, never inside the
  validation runs.

## Panel
`claude-opus-5-5` via `firm_memory.llm.ask(PROMPT_TELLS, cwd=<temp dir holding only page.jpg>, tools="Read")`; the r2
prompt verbatim; each call a fresh session. 5 independent judges per image. A reply without a `tells` list is retried
once (counted).

## Score
**Primary: `bank_made`**, the mean over the image's valid judges of the 0-100 confidence (higher = more bank-like).

## Validation sets (the r2 sets, re-prepared: `hor_proxy.py r3stage`, images in `firm-memory-hor/r3-bankmade-reward/stage/`)
- 10 r1 changed pages (CITI-PREM, CV-COMPS, CV-DCF, CV-PREC, GS-FF, GS-PREC, JPM-FF, MO-DCF, MO-PREM, MS-FF) and 7
  byte-identical pages (EV-PREM, GS-DCF, JPM-COMPS, JPM-DCF, KR-COMPS, MS-DCF, MS-PREC), before and after
  (`r1-board4-tells/pages/<key>/{before,after}/best.png`). The 7 identical pages' prepared before and after images are
  byte-identical (checked with cmp) and are judged by separate calls.
- The 12 kept real pages (`firm-memory-wave4-q/<key>/real.jpg`, erased and cropped as above).
- Run `main`: 46 images × 5 = 230 calls. Run `retest`: the 17 after images, 5 fresh judges each = 85 calls.

## Success bar (ALL must hold)
- (a) Spearman (mid ranks) between main and retest `bank_made` over the 17 after pages ≥ 0.85.
- (b) Median |after − before| over the 7 byte-identical pages ≤ 3.0 points.
- (c) `bank_made` rises (after > before, strictly) on ≥ 7 of the 10 changed pages.
- (d) mean(real) − mean(ours) ≥ 10 points over the 12 keys with a real page, "ours" being the after pages of the same
  keys, AND the bootstrap 95% interval of that mean difference excludes 0 (paired real − after per key; 2000
  resamples of keys, seed 20261230, percentile interval; `hor_proxy.bootstrap`).
- (e) No image-processing tell on more than 3 of our pages. Our pages = the 17 after images of run `main`. A page counts
  if ≥ 2 of its 5 judges list at least one tell whose text matches `PROC_RE` (crop / erase / mask / artifact / residue
  / smudge / patch, a stray or isolated short line, mark or stroke, "cut off at the top", "clipped at the top"). The
  regex decides; I also read every flagged tell against the image and report how many are really about our
  processing, but that reading does not change the verdict.
- **Degenerate-pass rule:** if every real page scores ≥ 90 and every one of our after pages ≤ 10, the test fails as
  saturated, whatever (a)-(e) say.

If all hold, `bank_made` from `hor_proxy.py tells` (5 judges) is adopted as the graded reward for generator arms. If any
fails, that is the result, and step 4 is not run as a reward.

## Step 4 (ONLY if the bar passes): scoring the r2 arms
- Each arm's after page and its own before page are scored with the same command (`tells`, 5 judges), our pages only:
  the arm's real pages are not judged (the Δ does not use them).
- **The arm manifests point at `ours.png` copies with no `.pptx` beside them**, so our marks would not be erased. I
  therefore score derived manifests (kept in the outputs folder) that point at the identical images that have their
  pptx: integrate-tells `pages/<k>/after/best.png` (ours) and `before/best.png`; vertical-ff `A.png` (ours; the
  registered arm A) and `before.png`; clean-copy `ours.png` and `before.png`. Board-4 keys keep their registered
  crops; clean-copy's keys get the default crop (0.15, 1.0), which is not validated.
- **AG-best baseline:** for board-4 keys this is r1's before page (the page shown on board 4), already scored in run
  `main`; it is reused by hash. For each arm I report: mean Δ `bank_made` vs its own before pages (n), and, for its
  board-4 keys, mean Δ vs AG best. **Owner-relevant reward = mean Δ `bank_made` vs AG best over the 17 board-4 pages**
  (only integrate-tells covers all 17; vertical-ff covers 5 of them; clean-copy none, since its frames are not board-4
  pages and have no AG-best render in the arm folder).
- Prepared images byte-identical to an image already judged in this experiment reuse those replies (no new calls).
- **Budget:** ≤ 500 calls to `claude-opus-5-5` in all (validation included, retries counted). Arms are scored in the
  order integrate-tells, vertical-ff, clean-copy; an arm is started only if the remaining budget covers all of its new
  images × 5; otherwise it is reported as not scored.

## Step 5 (exploratory, decides nothing)
Board-4 owner misses (3) vs hits (14), read from the private key and answers only at scoring time: mean `bank_made` of
the before pages (the pages board 4 showed), of the real pages where kept, and the gap, with n. Aggregates only.

## Checks before claiming
- Contact sheets of the prepared inputs (done before this file) and of ≥ 6 scored pages, read by eye.
- ≥ 20 judge reasons spot-checked against the images; the count visibly true is reported.
- Every headline number recomputed by a separately written script from the raw replies.
- Raw replies, images and the calls log stay in `firm-memory-hor/r3-bankmade-reward/`; only aggregates enter the repo.
- Nothing new is rendered, so no new number tokens are drawn.

## Results
(appended below after the data)

### Results (appended 22 December 2026, after all 315 calls were on disk)
- 315 calls (230 main, 85 retest), 0 retries, 0 invalid replies; $23.06 and 555k output tokens as logged per call.
- (a) retest Spearman 0.897 (bar ≥ 0.85) — pass.
- (b) median |after − before| on the 7 byte-identical pages **3.2 points** (bar ≤ 3.0) — **fail**.
- (c) rose on 8 of 10 changed pages (bar ≥ 7) — pass.
- (d) mean real 58.5 vs ours 40.2 over 12 keys: +18.3, bootstrap 95% interval 6.4 to 29.8 — pass.
- (e) 0 of our 17 after pages with a processing tell from ≥ 2 judges (bar ≤ 3) — pass.
- Not saturated.
- **Registered bar not met (4 of 5). `bank_made` is not adopted as the reward; step 4 (scoring the r2 arms) was not
  run.**
- Recomputed by a separately written script (`check/recompute.py`) from the raw reply text; every number matches
  (its own bootstrap, 10000 resamples with another seed, gives 6.6 to 29.5).
- Write-up: `docs/research/2026-12-23-hor-r3-bankmade-reward.md`.
