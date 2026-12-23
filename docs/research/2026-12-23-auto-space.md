# AUTO-space: space allocation for autonomous pages (arm SPACE)

- **Protocol:** [AUTO-space](protocols/AUTO-space.md), committed before any arm data (5eeaf26). Amendment 1 (dev
  tuning) and Amendment 2 (pairing cap) were both committed before any held-out page was rendered or scored.
- **Benchmark:** [AUTO-bench](protocols/AUTO-bench.md). Baseline = config "best" in `firm-memory-auto/bench/best/`.
- **Code (opt-in):**
  - `src/firm_memory/space.py`: the penalty, pairing, and marker relabelling;
  - `scripts/auto_space.py`: generator, chooser, pairer, comparison, sheets;
  - an optional `--pairer` hook in `scripts/auto_bench.py`. Measures, split and reference are unchanged.
- **Outputs:** `<workspace>/firm-memory-auto/space/`. Files:
  - `learned.json`;
  - `heldout/`: `compare-heldout.json`, `score-heldout.json`, decks, `sheets-heldout/`, eye calls, key and result;
  - `dev2-lam*/`: the dev runs.
- No model calls ($0).

## Verdict: not supported (under the registered rule)

The direction is right, but the bars are not met. Under the registered rule, **partial** needs H4–H6 plus two of
H1, H2, H3 and H7. Only H7 holds, so the verdict is **not supported**.
- Pages are measurably fuller. Fill below the real p25 drops from 33.5% to 23.2% of pages, and pages with a band
  over 0.15 drop from 15 to 5. 19 of 24 decks improve and 1 gets worse.
- The eye check passes: after is better on 6 of 12 and equal on 5.
- No page was lost, no collision was added and no number was invented.
- But H1 and H2 miss their "fall by a third" targets narrowly. H3 (mid gaps halved) misses clearly.
- Pairing two short frames on one page was never tested on held-out (Amendment 2).

## Held-out (24 decks, run once), registered bars

| | baseline | AUTO-space | bar | |
|---|---|---|---|---|
| H1: pages with fill < real p25 (0.658) | 33.5% | **23.2%** | ≤ 22.3%, and median not lower (0.754 → **0.806**) | **FAIL** (narrow) |
| H2: pages with band > real p75 (0.084) | 18.2% | **13.0%** | ≤ 12.1% | **FAIL** (narrow) |
| H2: pages with band > 0.15 | 15 | **5** | ≤ 7.5 | pass |
| H3: pages with a mid gap | 37 | **26** | ≤ 18.5 | **FAIL** |
| H4: collision / overflow pages | 14 / 0 | 12 / 0 | ≤ baseline | pass |
| H5: frames with a valid page / missing frames | 115 / 40 | 115 / 39 | ≥ / ≤ baseline | pass |
| H6: invented numbers | 0 | 0 | 0 | pass |
| H7: decks with lower mean pen (check-half targets) | | 19 better, 1 worse | sign test p < 0.05 | pass (p < 0.001) |
| E: blinded eye check, 12 changed items | | 6 better, 5 equal, 1 worse | ≥ 10 better or equal, ≥ 5 better | pass |

**Without bumble** (football fields only), reported and not used as a bar:
- fill < p25: 41.9% → 31.6%;
- band > p75: 24.8% → 19.7%;
- band > 0.15: 15 → 5;
- mid-gap pages: 32 → 24;
- decks: 15 better, 0 worse.

**Secondary measures, held-out (baseline → arm):**
- distinct forms per deck: 2.33 → 2.33;
- form entropy: 0.95 → 0.98;
- graph share: 0.43 → 0.56. The space ranking prefers charts, which fill area. Football-field pages: 56 → 67.
- type sizes per page (median): 7 → 7;
- **share ≥ 95% of house type: 0.636 → 0.559**. This is a cost: fuller layouts are sometimes set smaller.
- numbers per page (median): 97 → 99;
- pages per frame: 0.815 → 0.819;
- fallback pages: 61 → 62;
- pairs: 0.

## Dev (tuning set, 24 decks)

| | baseline | lam 0.25 | lam 0.5 | **lam 1.0 (chosen)** |
|---|---|---|---|---|
| fill < real p25 | 41.1% | 31.2% | 30.2% | 29.2% |
| fill median | 0.722 | 0.759 | 0.763 | 0.775 |
| band > real p75 | 22.8% | 18.3% | 18.3% | 18.3% |
| band > 0.15 pages | 31 | 19 | 19 | 19 |
| mid-gap pages | 32 | 35 | 34 | 33 |
| overflow pages | 7 | 4 | 4 | 4 |

- The first dev run, before the overflow guard, raised overflow pages from 7 to 12. Amendment 1 added the guard.
- Dev did not pass H1–H3 either. The held-out result is in line with dev.

## Registered predictions
- **P1 (most of the gain comes from the fallback): right.**
  - Every band > 0.15 page is still a fallback.
  - Of the 6 "after better" eye items, 5 are space-solved fallbacks.
  - Changed pages: 20 of 61 fallback pages, and 30 of 115 valid pages.
- **P2 (pairing rare): right, and more so than predicted.**
  - Dev: 0 pairs. Every adjacent pair fails the title and subtitle length test.
  - Held-out: the only pairs that pass the test are two drafts of one analysis, with 5–6 merged panels.
    `compose.distinct` did not finish on them in 50 minutes, so Amendment 2 capped a merged frame at 4 panels.
  - **Pairing is built and unit-tested, but not evaluated.**
- **P3 (the ranking changes few pages): wrong.**
  - 30 of 115 held-out valid pages changed, mostly toward charts and other forms (graph share 0.43 → 0.56).
- **P4 (H3 most likely to fail): right.**
  - Mid gaps come from stacked layouts. A short table, then a gap, then a second exhibit: the renderer gives spare
    height to each row in proportion, and fixed-height cards and labelled lists do not use it.

## What I saw (blind sheets `heldout/sheets-heldout/blind-1..4.png`, and two unblinded deck sheets)
- **Clearly better:**
  - a precedents fallback page whose table had been stretched over half the page is now a table, a bar chart of the
    multiples and a summary strip;
  - DCF pages whose two short exhibits sat side by side above a half-empty page are now stacked, or rebuilt with a
    revenue/EBITDA column chart.
- **Worse (1 item):** a football field squeezed to make room for a sparse "implied metrics" side table (bumble,
  GS-FF-v2-s3). Its header labels crowd, and the side table is mostly air. Pixel cover rose, but the page reads worse.
  This is the pixel measure's known blind spot: a sparse table counts as ink.
- **Still bad:**
  - very short frames, such as the Goldman letter DCF (methodology list and a 4-row table at small type), stay
    half-empty under every option;
  - several "after" stacked pages trade a tail band for a mid gap between the two exhibits.

  Neither is fixable by rearranging. These pages need more content, larger exhibits, or a second frame (pairing).

## Known weaknesses
- **The pixel measure:**
  - fill counts any inked row, and cover counts sparse tables as ink;
  - the space ranking can prefer a page that looks emptier to the eye (eye item 3);
  - stretched rows read as empty, and AD found stretched rows better by eye.
- **Type:** pages at ≥ 95% of house type fall by 8 points. The penalty has no type term.
- **Pairing:**
  - its equal-title test admits drafts of the same analysis;
  - every real cross-analysis pair fails on subtitle length;
  - merged frames of more than 4 panels are too slow for `distinct`.
- **Compute:** each candidate is rendered (about 5 s under load). A held-out run took about 60 minutes on a
  loaded machine.
- The dev runs and the bars were scored by me, the author of the arm. The eye check is blinded by side only: I knew
  which pages had changed.

## How to run
```
cd <repo or worktree>
env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
  uv run python scripts/auto_space.py learn
env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
  uv run python scripts/auto_space.py run --config NAME --split dev|heldout --lam 1.0
env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/auto_space.py compare --config NAME --split heldout
env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/auto_space.py sheet --config NAME --split heldout
```

## Verifier (adversarial check, 23 December 2026)

Verifier branch `worktree-wf_ec7d706d-b77-11`, reset to the worker's `04fd18f`. A merge conflicted: the two branches
sit on different histories. No model calls ($0).

**Verdict on the worker's report: holds.** Under the registered rule the arm is **not supported**, and that is
correct: H1, H2 and H3 fail. The improvement it does claim is real and can be seen on the pages. It does not come from
padding, overlap or lost numbers.

1. **Order of commits.** The protocol (`5eeaf26`, 09:38) comes before the arm code (`6f778d5`, 10:49), Amendment 1
   (`41031b8`) and Amendment 2 (`cd7d8da`), and both amendments come before the results (`04fd18f`). Nothing above the
   amendments was edited.
   - One inaccuracy. Amendment 2 says it came "before any held-out page was rendered". In fact, held-out candidates
     had already been rendered and given a pen inside the generator. Only the chosen pages had not been rendered or
     scored.
   - It does no harm. The amendment only turns pairing off, which leaves the arm identical to running it without the
     pairer, so it cannot have tuned anything toward the bars.
2. **Held-out re-run.** I ran it again as config `verify-heldout`, with the same code, `lam` 1.0 and a fresh output
   folder.
   - The 177 chosen pages are byte-identical in spec to the worker's. They were rendered again from scratch.
   - `compare` gives exactly the worker's numbers: fill < p25 0.232, median 0.806, band > p75 0.130, band > 0.15 = 5,
     mid-gap pages 26, collisions 12, overflow 0, 115 valid / 39 missing, H7 19–1.
   - Caveat: the candidate pixel cache (`space/cache`) was shared with the worker's run. So the choices rest on the
     worker's candidate renders, while the final-page measures are independent.
3. **Full suite:** 1405 passed, 8 skipped, including the golden renderer test.
4. **Opt-in.** The only change under `src/` is the new module `space.py`. `compose`, `render_pptx` and `deck` are
   untouched. `auto_bench` gains an optional `--pairer`, and its defaults are unchanged.
5. **Numbers.**
   - Invented: 0 for the arm and 0 for the baseline (drawn text less axis ticks, against the source frame).
   - Dropped: I also counted source number tokens that are not drawn. On the 176 frames both runs cover, the
     baseline drops 93 and the arm 80. No frame drops more under the arm, and 7 drop fewer.
6. **Eye.** I looked at all 12 blind items (24 renders) and at 8 more changed pages that I sampled myself, outside the
   eye set (seed 7; sheets in `space/verify-heldout/verifier/v-1..3.png`). I was not blind.
   - **My 8 pages: arm better on 4, about equal on 3, worse on 1.**
   - **Better:**
     - GS-FF-v1 and G:MQ-FF: a table of ranges becomes a football field;
     - CV-DCF-v2-s2, on two houses: a column chart of revenue and EBITDA replaces a mid gap or cards.
   - **These graphs are real exhibits of the frame's own numbers, not decoration.**
   - **Worse:** MO-DCF-v1 at Goldman. The methodology becomes narrow yellow cards with text wrapped tall, and the right
     two-thirds stay half empty.
   - **The worker's 12 items: I agree with their calls**, except that I rate item 2 (a table becomes a football field)
     after-better rather than equal, and item 7 (cards with a mid gap) equal-to-worse rather than equal.
   - Several "better" DCF items (9, 10, 11) only turn a tail band into a mid gap. Items 07 and 10 stay mostly empty
     either way.
   - **Costs that are real:**
     - smaller type on some pages: pages with every body size ≥ 95% of house type fall from 0.636 to 0.559;
     - one sparse side table added to a football field (item 3).
7. **Reading notes.**
   - The arm optimises the same pixel measure the bars are scored with, only against different targets. So H1, H2
     and H7 gain partly by construction, and the eye check is the real evidence. It is positive, but modest.
   - **Graph share rises from 0.43 to 0.56 once the ranking pays for space.** This contradicts the earlier note that
     no nonempty graph ever won ranking against a non-graph. With a space term, graphs do win, so the space penalty is
     a working lever for alternating forms.
   - Pairing remains unevaluated.
