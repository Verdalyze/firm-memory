# HOR-r3 bank-made reward: the judges' 0-100 confidence is not yet a usable reward

Protocol: [protocols/HOR-r3-bankmade-reward.md](protocols/HOR-r3-bankmade-reward.md), committed (f7e5dc7) before the
first panel call. The scorer fixes were committed before it (8578dd6): `scripts/hor_proxy.py`, tests in
`tests/test_hor_proxy.py`.

Staged images, raw replies, the calls log, contact sheets and the second-pass script stay outside the repo in
`firm-memory-hor/r3-bankmade-reward/`, because the real pages carry bank marks. Only aggregates appear here. The owner's
board-4 labels were opened only for the exploratory step, and only aggregates are reported.

## Short version
- **The registered bar fails on one criterion of five, so `bank_made` is not adopted as the reward.** This is a
  negative. Per the protocol, the r2 arms (integrate-tells, vertical-ff, clean-copy) were **not scored**.
- **What failed: noise on identical pages.** The 7 byte-identical pages moved by a median of **3.2 points** between two
  5-judge readings (bar ≤ 3.0).
  - Worse than the median suggests: 3 of the 7 moved by 11-15 points, and 6 of 7 moved upward.
  - **The mean move on identical pages (+6.7) is about the same as on the 10 changed pages (+7.8).** So the 8/10
    "rose" in (c) is not evidence that the score sees r1's fixes. The same caveat applies to r2's unregistered 8/10.
- **What holds:**
  - the score ranks pages stably (retest Spearman 0.90);
  - real pages score clearly higher than ours (+18.3 points, 95% interval 6.4 to 29.8);
  - the page-bar fix worked (0 of our pages with an image-processing tell from ≥ 2 judges).
- **Reading:** `bank_made` separates real from ours and orders pages consistently. But a one-page change smaller than
  about 10 points cannot be told from noise at 5 judges. It can rank whole arms over many pages; it cannot reward a
  single-page edit.

## Results (5 judges per image, `claude-opus-5-5`, r2 prompt unchanged)

| bar | result | registered | |
|---|---|---|---|
| (a) retest Spearman, 17 after pages | 0.897 | ≥ 0.85 | pass |
| (b) identical pages, median \|after − before\| | **3.2 points** | ≤ 3.0 | **fail** |
| (c) changed pages where bank_made rose | 8 / 10 | ≥ 7 | pass |
| (d) mean real − mean ours (12 keys) | 58.5 − 40.2 = **+18.3**, 95% CI 6.4 to 29.8 | ≥ 10, CI excludes 0 | pass |
| (e) our after pages with a processing tell from ≥ 2/5 judges | 0 of 17 | ≤ 3 | pass |
| saturated (all real ≥ 90 and all ours ≤ 10) | no | must be no | pass |

**Detail (aggregates):**
- **Identical pages:** the deltas were −0.2, 2.4, 3.0, 3.2, 11.0, 11.8 and 15.4 points (mean +6.7, SD 5.9).
  - On the page with the 15.4 move, the same five tells were listed by every judge, yet the confidences ran from 22
    to 65.
  - The number is not anchored to the tells the judge lists.
- **Changed pages:** the deltas were −2.6, −0.4, 1.0, 4.2, 6.4, 6.8, 9.6, 13.8, 16.4 and 23.2 (mean +7.8, SD 8.1).
- **Noise:** the judge-to-judge SD within one image is 6.8 points (median 5.9). Judges cluster on a few values (12,
  22, 25, 30, 62).
  - The retest after pages averaged 2.5 points lower than the main run.
  - The median |retest − main| was 3.8, and the largest gap was 24.6.
- **Ranges:** real 34-83, ours (after) 9-71. 10 of the 12 real pages fall inside our range, so the score is graded, not
  saturated.
- **Means over the 17 board-4 keys:** before 27.2; after 34.6 (main) and 32.0 (retest).

## Scorer fixes (made before registering; contact sheets read by eye)
- **Page bar.** Our page bar is a zero-width connector line. The board-4 mark reader only looks at `p:sp` shapes, so r2
  never erased it.
  - `connector_marks` now erases every Logo*/Page* connector with a 0.003-page pad.
  - The enlarged bottom-right corners of all 34 of our prepared images show no stroke.
  - Judges flagged a processing residue on 0 of our 17 after pages, against about half in r2.
- **Crops.**
  - GS-PREC now keeps our unit subtitle.
  - MS-FF starts under the title, so the real page's top chart labels are no longer clipped. The subtitle line stays
    on all three versions.
  - JPM-COMPS (found on the sheets) no longer leaves a sliver of our subtitle at the top edge.
- **Judges** are a parameter, 5 by default.
- **`tells` can reuse replies** on a byte-identical prepared image (by sha256) from earlier panel folders. This was
  built for the arm step, which did not run.

## Exploratory: the owner's board-4 misses (aggregates only; n = 3 against 14)
Board 4 showed the before pages.

| | before pages, bank_made | real pages, bank_made | gap (before − real) |
|---|---|---|---|
| owner missed (n = 3) | 36.1 | 60.7 (n = 3) | −24.7 |
| owner hit (n = 14) | 25.3 | 57.8 (n = 9) | −26.2 |

- **The direction matches r2:** pages the owner failed to tell apart look more bank-made to the panel (36 vs 25).
- **The gap to the real page is about the same** for misses and hits.
- With n = 3, and with identical-page noise of this size, this is a hint only.

## Checks
- **Inputs.** I read the before | after | real contact sheets for all 17 keys and the corner sheet before registering.
  This is how I found the JPM-COMPS sliver.
- **Scored pages read by eye:** GS-DCF after, MS-FF after, CITI-PREM after, the GS-FF real page's left margin, and the
  sheets for the rest.
- **Judge reasons spot-checked against the images: 29 reasons** on GS-DCF after (9), MS-FF after (8) and CITI-PREM
  after (12).
  - **27 are visibly true.** Examples:
    - "$in millions" with no space;
    - the run-on footnote ¹;
    - the empty band above the sensitivity tables;
    - "5.0 %" against "1.5%";
    - the duplicated "1M Unaffected VWAP: $4.92";
    - the "EBITDAx" typo;
    - the "19.5.1MM" typo;
    - the unnumbered notes;
    - the dashed box over the precedent bar;
    - the median line through the 2023 bar;
    - no year labels under the bars;
    - an unmarked partial-year 2026.
  - **2 are true but caused by the crop**: "no metric or units label" on CITI-PREM, whose metric is in the cropped
    title, flagged by 2 judges.
- **Every regex-flagged processing tell was read** (11 in all runs):
  - On real GS-FF, 3 of 5 judges saw faint green residue where the A–D badges were erased. I confirmed it on the image.
    This is a real erase residue, but on a real page, so it biases (d) against us, not for us.
  - JPM-COMPS before: our own grey notes band, misread as an artefact (2 judges, a false positive of the regex).
  - The rest are single-judge mentions: two compression or shadow remarks on real pages; CITI-PREM's "cropped title"
    (above); one "clipped header"; and two design remarks ("orphan line", "floating artefact").
  - Reading them does not change (e): 0 of our after pages.
- **Second pass.** `check/recompute.py` was written separately and does not import `hor_proxy`. It re-parses the raw
  reply text with its own JSON finder, mid-rank Spearman and processing rule. It reproduces:
  - 0.897, 3.2, 8/10, 58.5 vs 40.2 and +18.3, and 0/17;
  - its own bootstrap (10000 resamples, another seed): 6.6 to 29.5.
- **Cost.** 315 calls to `claude-opus-5-5`: 230 main and 85 retest, with 0 retries and 0 invalid replies. $23.06 and
  555k output tokens, as logged per call (budget 500).
- **Nothing was rendered**, so no number tokens were drawn and no number check was needed.

## What failed
- **Bar (b).** Per-page noise at 5 judges is too large for single-page rewards: 3 of 7 identical pages moved by 11-15
  points.
- **The arms were not scored as a reward.** Step 4 was conditional on a pass.
- **Found while preparing step 4, not yet fixed:** the r2 arm manifests point at `ours.png` copies that have no
  `.pptx` beside them, so `tells` would not erase our marks on them. Derived manifests that point at the pptx-backed
  copies are in `firm-memory-hor/r3-bankmade-reward/arms/`. On integrate-tells, `ours.png` equals the before page on 8
  of 17 keys.
- **The real GS-FF badge erase leaves visible residue** that judges notice.

## Not checked
- **Whether more judges fix (b).** With a judge SD of about 7 and heavy tails, about 10-15 judges per image would be
  needed to bring the identical-page median under 3. Not run.
- **Whether the upward drift on identical pages (6 of 7) is chance or an order effect.** Before and after of a key are
  judged concurrently. Not tested.
- **Other models, other prompts, or a pairwise or anchored scale** (for example, showing a fixed reference page) that
  might tie the number to the tells.
- **The default crop (0.15, 1.0)** for non-board-4 pages (clean-copy's frames) is still not validated.
- **Using `bank_made` to rank whole arms** over many pages, where per-page noise averages out. This is plausible from
  (a) and (d), but was not registered or tested.
