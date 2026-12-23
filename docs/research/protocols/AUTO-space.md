# AUTO-space: space allocation for autonomous pages (arm SPACE)

Registered 23 December 2026, before any arm code ran on benchmark frames. What I had seen before writing this:
- the AUTO-bench protocol, its baseline results doc and the research map;
- baseline **dev** page measures (fill, cover, band, mid gaps per page) and 3 baseline dev renders
  (mix-2@jp-morgan@1600: KR-COMPS-v1, G:KR-PREC, GS-DCF-v1);
- a timing check of `best_generator` and of rendering 2 candidates (KR-COMPS-v1, GS6; dev).
No held-out page of the baseline was opened beyond what the AUTO-bench results doc reports. No arm number exists.

Benchmark: [AUTO-bench](AUTO-bench.md), its frozen split, measures and real-bank reference, unchanged.
Baseline: config "best" as run in `firm-memory-auto/bench/best/` (wave 5 AG best).
Outputs: `<workspace>/firm-memory-auto/space/` (outside the repo).
No model calls ($0).

## Question

The owner's target: an autonomous system, not based on a past slide, that manages space and compactness very well.
The owner rejects unfilled space (board 3) and rejected centring short content (it moves the band under the title).
Can a space solver, that sizes and places a frame's exhibits against the space distribution of real bank pages and
pairs two short frames on one page, bring our pages into the bank range without losing pages, adding collisions or
inventing numbers?

## What the arm does (all opt-in: new module and hooks; the default path and the golden renderer test unchanged)

1. **Learned space targets.** The fill, cover and band distribution of real bank analysis pages is measured with the
   benchmark's own pixel code (`auto_bench.space`) on a sample of 240 **fit-half** EDGAR pages (the half the
   benchmark does not use as its reference; first 240 by sha1 of the path). The arm uses the fit-half median fill,
   median cover and p75 band as its targets. The check half stays the evaluation reference.
   - House split ratios (primary / secondary column widths) are already learned per house in `compose.BANKS`; the
     arm keeps them. Gutters and the notes zone are the house profile's; the arm does not change the renderer.
2. **Pixel space penalty.** Every candidate page is rendered (LibreOffice, 400 px wide) and measured:
   `pen = max(0, F_med - fill) + max(0, C_med - cover) + max(0, band - B_p75) + 0.05 * mid_gaps`.
3. **Space-ranked valid pages.** The baseline generator's strict-valid picks keep their order of construction, but
   each pick's score becomes `score - lam * pen`, so the deck chooser trades variety against space. `lam` is tuned
   on dev from {0.25, 0.5, 1.0}.
4. **Space-solved fallback.** When no strict-valid layout exists, instead of the frame as written the arm takes, of:
   the frame as written; the frame as written with rows stretched (`compose.distribute`, no centring); and up to 4
   `distinct` picks under `compose.RELAXED` space limits (collisions with tables and the type floor stay hard),
   the one with the lowest `pen`. It is still marked a **fallback** page (not valid).
5. **Pairing.** Two adjacent frames of a deck go on one page when all hold:
   - both are panel pages (layout "tables", no side column, no strip);
   - both are short: the best candidate of each has fill below the fit-half p25;
   - the merged title ("A and b", second title lower-cased) is at most 70 characters; the subtitles are equal or
     their join ("A; B") is at most 120 characters;
   - footnote markers do not clash: the second frame's "(n)" markers become "(a)", "(b)"... (a marker is "(digit)"
     after a word and a space, or at the start of a footnote; a bare "(2)" cell, a negative number, is untouched);
   - the merged frame has a strict-valid page whose `pen` is below both singles' best `pen`, with no body type below
     95% of the house size.
   Greedy, left to right. The paired page's source frame for exactness is the merged frame (the union of both).
   - Bench plumbing: `auto_bench.run` gets an optional `--pairer MOD:FUNC` hook. A plan row may carry "source" and
     "covers". Measures, split and reference are unchanged; "frames" per deck still counts source frames, so pages
     per frame falls below 1 when pairs are made.

## Tuning and test

- Develop and tune (`lam`, and nothing else unless an amendment says so) on **dev** (24 decks) only.
- Run **held-out** (24 decks) **once**, with the tuned settings, after this protocol and the tuned settings are
  committed (the settings go into an amendment before the held-out run).

## Held-out bars (arm vs baseline, 24 held-out decks; page-pooled unless said)

"Real p25 / p75" are the check-half reference values in `firm-memory-auto/reference.json`.
- **H1 fill.** The share of pages with fill below the real p25 falls by at least a third, and the median fill does
  not fall.
- **H2 bands.** The share of pages with a largest band above the real p75 falls by at least a third, and pages with
  band > 0.15 are at most half the baseline count.
- **H3 mid gaps.** Pages with a mid gap (>= 5% of the page height) are at most half the baseline count.
- **H4 no new collisions.** Collision pages and overflow pages each at most the baseline count.
- **H5 coverage.** Frames covered by a valid (non-fallback) page at least the baseline; missing frames at most the
  baseline.
- **H6 exactness.** 0 invented numbers.
- **H7 decks.** Per deck, the mean `pen` of its pages (computed with the **check-half** targets: real median fill,
  median cover, p75 band) is lower than the baseline in more decks than higher; one-sided sign test, ties dropped,
  p < 0.05.
- **E eye (blinded).** 12 held-out frames whose page changed (pairs count as one item; sampled with seed 20261223,
  pairs first up to 4), shown before and after side by side with sides drawn at random. I write my calls (left
  better / equal / right better) to a file before opening the key. Bar: after better or equal on at least 10, and
  better on at least 5.

**Verdict.** Supported: all of H1-H7 and E. Partial: H4, H5 and H6 hold, and at least two of H1, H2, H3, H7.
Not supported: otherwise.

## Reported, not bars
- The same measures on dev (tuning set).
- Variety (distinct forms and kinds, entropy, graph share), type sizes per page, share >= 95% house type, numbers per
  page, pages per frame, the number of pairs and of space-solved fallbacks.
- Held-out with and without the bumble group (football fields only; pairing cannot apply there).

## Predictions (registered, not bars)
- P1. Most of the gain comes from the space-solved fallback: every baseline page with band > 0.15 was a fallback.
- P2. Pairing fires rarely (under 10% of held-out frames): every frame carries its own subtitle and footnotes.
- P3. The space ranking of valid pages changes few pages: most frames have 0 or 1 strict-valid pick.
- P4. H3 (mid gaps halved) is the bar most likely to fail: real pages themselves have mid gaps (p75 = 1).

## Amendment 1 (23 December 2026, after dev runs, before any held-out arm run)

Written after dev data existed; nothing above is edited. These apply to the held-out run.
- **Learned targets** (fit half, 240 pages): fill median 0.870 (p25 0.724), cover median 0.643, band p75 0.060.
  Fit-half pages are fuller than the check half (fill median 0.82). Baked into `space.TARGET`.
- **Overflow and collision guard (new, from dev).** The first dev run (lam 0.5) raised overflow pages from 7 to 12:
  the chooser and the fallback solver were picking candidates whose text overflows its box. Now valid picks that
  overflow or collide are dropped when a clean pick exists (`auto_space.guard`), and a space-solved fallback may not
  have more overflow or collisions than the frame as written.
- **lam = 1.0**, chosen on dev from {0.25, 0.5, 1.0} by the share of pages below the real fill p25 (0.312, 0.302,
  0.292) and deck pen (0.198, 0.196, 0.193); bands, collisions and overflow were equal across the three.
- **Pairing never fired on dev** (0 pairs): every adjacent dev pair fails the registered title / subtitle length test
  (subtitles are 33–105 characters, so joins exceed 120). It stays as registered; no rule was loosened.
- Bench plumbing used: `auto_bench.OUT` is pointed at `firm-memory-auto/space/` by the driver; the reference is read
  from `firm-memory-auto/reference.json` as in the benchmark.
- Dev with these settings (config `dev2-lam1.0`) did **not** pass H1, H2 or H3 on dev (H4, H5, H7 pass). The held-out
  run is the registered test regardless.

## Amendment 2 (23 December 2026, during the held-out run, before any held-out page was rendered or scored)

- The held-out run finished generating every single frame (its `gen.jsonl` is kept and reused unchanged). The pairer
  then stalled: one merged frame ran `compose.distinct` at 100% CPU for 50 minutes without finishing (MS19, a
  4-panel frame, already takes about 10 minutes a frame).
- The only held-out adjacent pairs that pass the title and subtitle test are two drafts of the same analysis
  (CV-DCF-v1 + CV-DCF-v2-s2, CV-DCF-v2-s2 + CV-DCF-v2, EV-PREC-v1 + EV-PREC-v2, EV-PREC-v2 + EV-PREC-v2.a), with 5 or
  6 merged panels. I looked at their panel kinds only, not at any page or score.
- Change: a merged frame may hold at most 4 panels (`space.MAX_PANELS`). This rules out all four held-out pairs, so
  **pairing is not tested on held-out**. Pairing two drafts of the same analysis would in any case repeat one analysis
  on a page; the rule's equal-title test lets drafts through, a known flaw.
- The run was restarted with the same config name; generation resumes from the kept `gen.jsonl`.
