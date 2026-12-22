# Board 5: the real bank page beside the hor-stack page (owner, blind) — DRAFT

Drafted 22 December 2026 on branch `hor-r3-stack-board5` (HOR-r3). The kit is built; it has **not** been shown to
anyone. This draft mirrors `Board4-human.md`; the differences are listed under "What changed from board 4".
- Board: `<workspace>/firm-memory-hor/r3-stack-board5/board5/index.html` (+ `img/`).
- Key: `<workspace>/firm-memory-human-pairs/board-5-key.json`, mode 600, outside
  the board folder. Real pages carry bank marks: the board stays local and is never shared.
- **No labels or answers go in the repository, ever.** The write-up reports aggregates only.
- Built by `firm-memory-hor/r3-stack-board5/board5.py build` (outside the repo: it reads bank pages). No model calls.
- Board-4 keys and answers were not opened to build or plan this board.

## Why

Board 4 put the bank's own page beside our best render. HOR-r1 to r3 removed named visible tells from our pages
(`HOR-r3-stack-board5.md`). Board 5 asks the same question of the page with those fixes stacked ("hor-stack").

## Items (19)

- **12 base items:** wave 4 Q's 20 transcribed pages, minus board 4's 3 exclusions (CITI-DCF, CITI-FF, EV-DCF), minus
  5 pairs whose real-page cue sits inside the content and cannot be hidden without touching the content (see
  Masking). Our side is the hor-stack page (same content, same house, same page size).
- **4 repeats** of base items from the first half of the order, left and right swapped, at least 8 items after the
  first showing.
- **3 attention checks:** board 4's three (squeeze on G-KR-PREC, type on L-MO-COMPS, palette on G-EV-COMPS), the same
  broken renders. Expected answer: real page picked, ours rated 1 or 2. Reused so attention is measured the same way;
  the owner may recognise them, which can only make them easier.
- Left/right random; order random under the spacing rule (seed 20261223, the first seed from it that meets the rule).
- No extra stratum (board 4's Amendment B4-1 reason holds).

## Masking (what changed from board 4)

- **Every grey box is on both sides, at the same place.** Board 4 put some boxes on the real page only and our
  footer box on ours only; the shape of the masking could give the answer away (HOR-r1's finding).
- A board-4 "real only" box (the bank's mark where ours prints notes) becomes a **fill in the ground colour on the
  real page only** (median colour of the strip beside it: white, or the band it sits on). A fill that blends into the
  ground leaves nothing to see. Same for our Kestrel footer name on ours only. The Morgan Stanley fill was moved
  below the notes rule so the rule is not cut.
- **Real-page cues on empty ground are filled the same way:** the CV-PREC "For Reference Only / As Presented" stamp.
- **Pairs dropped because the cue sits inside the content:** GS-PREC (acquirer / target logos as table content),
  JPM-COMPS (company logos as row names, FRO stamps over the header), JPM-FF (FOR REFERENCE ONLY banner and logos in
  the chart), MS-DCF and MS-PREC (hand-drawn red circles around values). Their removal would need retouching inside
  the content; a later board could colour-key the red ink, but that is not done here.
- Check before building (`board5-check.json`): for each grey box, the ink it hides on our page outside our own marks.
  All base items ≤ 0.081 of the box area, and each was looked at: on GS, MS, JPM, CV, EV the boxes sit on the page
  edge or our logo, not on our text. One attention item (G-EV-COMPS) has a grey box over the first words of our
  notes (as on board 4); it is an attention item, its answer does not depend on the notes.
- Both images resampled to one width (the real page's, at most 1400 px), JPEG quality 85. Every item's masked pair
  was looked at before the build.

## Questions per item (unchanged from board 4)

1. **Which is the real bank page?** Left or right (forced).
2. **Would you send this page to a client as is?** 1 (no) to 5 (yes, unchanged), for each of the two pages.
3. Optional: reason chips (type and fonts, spacing and empty space, table style, rules and lines, colours, notes
   and source, density, alignment, other) and a free note.

## Hypotheses and analysis (base items, first showing, attention items excluded)

- **H1 identification.** Reported as k/n with a Wilson 95% interval. "Indistinguishable" is claimed **only if the
  rate is ≤ 60% and 50% is inside the Wilson interval.** "Distinguishable" if the interval's lower bound is above
  50%. Otherwise inconclusive. With n = 12 the interval is wide (about ±25 points): an "indistinguishable" claim
  needs ≤ 7 of 12, and 10 of 12 or more is needed for "distinguishable".
- **H2 send as is.** Ours rated ≥ 4 on at least 50% of base items for a "client-ready" claim. Also: median of
  ours − real per item; share of items with ours ≥ real.
- **H3 (direction only).** Ours rated lower on items where the real page was identified.
- **Board 4 vs board 5 (exploratory, aggregates only):** identification rate and median rating on the 12 pages both
  boards share, as rates; no per-item labels in the repo.
- **Consistency** on the 4 repeats (same pick ≥ 3/4; our rating within ±1 on ≥ 3/4). **Attention:** ≥ 2 of 3 with
  the real page picked and ours ≤ 2, else every result is marked unreliable.
- Reason chips counted; the counts name the next renderer work.

## What would change our plans

- H1 indistinguishable and H2 met: the renderer is not the bottleneck on these pages.
- H1 distinguishable, chips concentrated: those causes are the next renderer work, in order.
- No movement from board 4 on the shared pages: the HOR tell fixes do not reach what the owner sees.
