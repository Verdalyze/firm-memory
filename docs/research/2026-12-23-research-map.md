# Research map: slide design and template replication (20–23 December 2026)

This is a reading guide. It points to the write-ups in order and says in one line what each found.
- Every number here comes from the linked write-up, which holds the full table and its limits.
- Protocols in docs/research/protocols/ were committed before their data.
- Human labels are private and kept outside the repository; only aggregates appear here.

## The question
Can Firm Memory learn a firm's house style from its own decks, and then produce new pages that look like they came from that book, with real visual variety and no invented numbers?

## What holds (start here)
1. **Style is consistent within a deck, not within a bank.** A page can be matched to its own filing (AUC 0.91), far less to the bank's other deals (0.69).
   - Learn per deck or engagement, not per firm logo.
   - [swarm E](2026-12-23-swarm-e-fidelity.md)
2. **The firm's grid can be extracted automatically from page images.** Title position comes out within 0.005 of the page on 13/16 held-out pages, along with colours and rules.
   - [swarm A](2026-12-23-swarm-a-style-extract.md)
   - Fix for prose pages (Kroll body read at 2x): commit "style_extract: read evenly spaced paragraph lines as line height".
3. **Generation is exact.** Zero invented numbers across waves C, L and T: every drawn number is checked against the source.
   - [swarm C](2026-12-23-swarm-c-generation.md), [wave 3 L](2026-12-23-wave3-l-fit.md), [wave 4 V](2026-12-23-wave4-v-forms.md)
4. **Two bottlenecks: fit, and over-strict layout rules.**
   - **Fit:** the banks' OWN content did not fit our renderer at their type size on 11 of 20 pages; fixes brought it to 5. [wave 4 Q](2026-12-23-wave4-q-teardown.md); [wave 4 W](2026-12-23-wave4-w-fit.md) calibrated the fit model (opt-in `fit.calib`): 11 of 20 pages now draw at ≥95% of house type, short of its 14 target. The biggest gains came from joining split tables under one header and letting side grids run smaller than the main table. The notes zone looked twice too tall. [Wave 5 AE](2026-12-23-wave5-ae-notes-type.md) traced it to the style extractor misreading where the notes end, not to note typography. Moving the anchor fixes 3 of the 4 long pages. Snapping type to a 4-size ladder made mixed pages worse (negative).
   - **Layout rules:** of the 239 frames still without a usable page, only 69 fail fit on every candidate. The other 170 have a fitting layout blocked by a layout rule, and those rules also fire on 24% of real bank pages. [wave 4 V](2026-12-23-wave4-v-forms.md) (appended section), [wave 4 Y](2026-12-23-wave4-y-validator.md); band position was tested in [wave 5 AA](2026-12-23-wave5-aa-gap-position.md) and failed on held-out real pages (8.9% vs ≤5%). Real banks leave space below short content, so [wave 5 AD](2026-12-23-wave5-ad-balance.md) spreads the content instead (opt-in `balance=True`). Mid-page gaps fell from 73 to 0 and 16–35 frames gained a valid page, with no frame lost. Stretching table rows clearly helps. Centring short content only moves the empty band under the title (my look at the sheets agrees), so short pages need more content or larger panels, not repositioning. AA also added advisory convention checks (palette and source line usable; number formats and alignment too noisy).
5. **Variety now exists.** Charts, cards, bridges, ranges tables and continuation pages can be drawn from the same numbers, and frames with ≥2 usable layouts doubled (68 → 136).
   - A deck-level selector avoids repeating skeletons.
   - [wave 3 K](2026-12-23-wave3-k-distinct.md), [wave 4 V](2026-12-23-wave4-v-forms.md), [wave 4 R](2026-12-23-wave4-r-rhythm.md)

## What did not work (as important)
- **A bigger model** (Fable) as writer or as design critic did not raise quality and cost ~4–10× more. [wave 4 T](2026-12-23-wave4-t-generator.md)
- **Reading table style from page pixels** scored below a majority-class guess (0.61 vs 0.74). A firm's native .pptx is the right source: [wave 5 AC](2026-12-23-wave5-ac-native.md) recovers 0.95 of style fields from our own decks, but 0.86 on profiles made after the freeze (target 0.90, missed). On public decks it is close for 2 of 7. No bank deck with permissive terms was found. [Wave 5 AF](2026-12-23-wave5-af-native2.md) fixed the named overfits and now reads master-slide furniture. A fresh registered test on 5 new profiles passed: 0.933 pooled, every profile ≥0.85 (two only just). Re-rendering a recovered profile is still not pixel-identical, and no bank .pptx has been tested yet. [wave 4 Z](2026-12-23-wave4-z-table.md)
- **The best configuration, end to end** ([wave 5 AG](2026-12-23-wave5-ag-integrate.md)): on K's 478 frames, zero-valid falls from 274 to 214, frames with ≥2 picks rise from 68 to 164 and frames with a choice of form from 44 to 129, with 0 invented numbers. Centring would add 8 more frames, but at the cost of the empty title band the owner rejected. On the 20 real-content pages, nothing moves (11/20). [Board 4](2026-12-23-board4-results.md): the owner picked the real bank page on 14 of 17 pairs (82%, p = 0.013), with all 4 repeats consistent. Our best pages are still distinguishable. Centring stays off.
- **Copying the nearest real page's grid** copied the wrong page; the gap is inside the panels. [wave 4 P](2026-12-23-wave4-p-exemplar.md)
- **Model judges do not stand in for the owner.**
  - Opus and GPT agree with each other on ~82–86% of pairs, but with the owner at chance (Opus 17/32; GPT 16/33 and 18/31 after replication).
  - [wave 2 J](2026-12-23-wave2-j-ranking.md), [board 2](2026-12-23-board2-results.md)
- **A learned ranker on owner labels** did not beat hand weights. [wave 2 J](2026-12-23-wave2-j-ranking.md), [wave 3 O](2026-12-23-wave3-o-predictors.md)

## What the owner's ratings show (aggregates)
- **Three boards:** pairs (board 1), clearly different pairs (board 2), single pages with seeded flaws (board 3).
- **Repeat consistency:** 1/2, 1/6, 3/6. Between clean, house-styled pages the owner is close to indifferent, so small layout choices are not where taste shows.
- **Recurring hint 1:** fewer type sizes per page (15/20 on board 2; also board 1).
- **Recurring hint 2:** unfilled space is rejected (empty band and too-sparse got "No" at both severities on board 3).
- These are hypotheses for the next test, not findings. [board 2](2026-12-23-board2-results.md), [board 3](2026-12-23-board3-results.md)

## Measurement tools and their known defects
- **Style % v1** (fidelity.py) rewards shrunken pages and moves with typeface. [wave 4 Q](2026-12-23-wave4-q-teardown.md), [wave 4 X](2026-12-23-wave4-x-fidelity-v2.md)
- **Style % v2** (opt-in) fixes shrink, empty-band and density, but over-rates some generated pages; its typeface control is being re-run after the font fix. [wave 4 X](2026-12-23-wave4-x-fidelity-v2.md)
- **Strict validator:** fires on 24% of real bank pages and misses 16 of 20 seeded flaws. [wave 4 Y](2026-12-23-wave4-y-validator.md); band position is being tested in wave 5 AA.
- **Font rendering:** without `FONTCONFIG_FILE` set, LibreOffice here drew any non-Arial face as a serif. The renderer now carries the font files itself, so it no longer depends on that setting. Waves N and X had the setting and their numbers stand; other waves' non-Arial renders may have been serif. [corrections](2026-12-23-fontfix-corrections.md)

## Order to read, if new
1. This map.
2. [wave 4 Q](2026-12-23-wave4-q-teardown.md): why our pages look worse.
3. [board 3](2026-12-23-board3-results.md): what the owner rejects.
4. [wave 4 V](2026-12-23-wave4-v-forms.md) and [wave 4 R](2026-12-23-wave4-r-rhythm.md): variety.
5. [swarm E](2026-12-23-swarm-e-fidelity.md) and [wave 4 X](2026-12-23-wave4-x-fidelity-v2.md): how quality is measured.
6. [literature](literature/judges-preferences-and-ib-conventions.md): judges, preferences and bank conventions.

The earlier work (20–22 December: H25 native vs HTML, atlas, type and the house-style studies) is listed in docs/research/ by date; [house styles](2026-12-22-house-styles.md) and [renderer ceiling](2026-12-22-renderer-ceiling.md) are the most useful entry points there.

## Head-of-research swarm (3 rounds, 12 experiments)
Synthesis: [hor-synthesis](2026-12-23-hor-synthesis.md).
- A head agent chose 4 experiments per round by a bandit score. Workers ran them, and adversarial verifiers scored each one; that score was the head's reward.
- All 12 results held under verification, but none measurably narrowed the 14/17 gap. Two opt-in renderer fixes removed visible tells:
  - superscript footnote markers;
  - cell padding that shrinks with the type;
  - merging near-duplicate reference lines;
  - fixing doubled labels.
  Stacking all five fixes was not supported.
- **Every automatic stand-in for the owner failed.** A model panel spots the real page on 17/17 pairs and was fooled 0 times, so it gives no graded signal. Tell counts and a 5-judge score drift too much on identical pages.
- **What makes our pages recognisable:**
  - labels, notes and sources, spacing, type and table style;
  - also real-page marks we should not copy (stamps, hand-drawn circles).
- Board 5 (combined fixes, 19 items) is built and not yet shown.

## Autonomous visuals (AUTO arms and synthesis, 23 December)
Owner target: a fully autonomous deck from Firm Memory, not based on a past slide, that alternates visual types and manages space and compactness. Benchmark: [AUTO-bench](2026-12-23-auto-bench.md) (24 held-out decks, 216 frames, frozen split).
- **Arms** (each with a verifier section): [shape-to-form](2026-12-23-auto-shape-to-form.md) partial, its gain partly from deleting charts; [alternation](2026-12-23-auto-alternation.md) not supported, as candidate pools rarely offer a choice of form; [repertoire](2026-12-23-auto-repertoire.md) partial (combo, horizontal bars, scatter); [compaction](2026-12-23-auto-compaction.md) partial, mostly coverage; [space](2026-12-23-auto-space.md) not supported under its rule, but the gain is visible and graphs win ranking once space is paid for.
- **Synthesis** ([AUTO-synthesis](2026-12-23-auto-synthesis.md)): repertoire, compaction, space and the alternation planner, wired as one opt-in preset. On held-out it passes every registered bar:
  - missing or fallback pages fall from 101 to 65;
  - form entropy rises from 0.946 to 1.105 (16 of 24 decks up, 4 down, p = 0.006);
  - graph share rises from 0.43 to 0.51;
  - median fill rises from 0.75 to 0.80;
  - 0 invented numbers and 0 overflow.
  Three complete demo decks were looked at page by page.
- **Weakest remaining:** short content is made to look full by stretching rows, not by adding an exhibit, and the planner lets the same chart kind repeat. Next: content in place of stretching, alternation by visual kind, and a deck-level check by the owner.
