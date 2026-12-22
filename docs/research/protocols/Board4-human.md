# Board 4: the real bank page beside ours (owner, blind)

Registered 22 December 2026 on branch `wave5-ag`, before any board-4 image was rendered or looked at.
- Board: `<workspace>/firm-memory-human-pairs/board-4/index.html` (+ `img/`).
- Key: `<workspace>/firm-memory-human-pairs/board-4-key.json`, mode 600, outside
  the board folder like boards 2 and 3. Real pages carry bank marks: the board stays local and is never shared.
- **No labels or answers go in the repository, ever.** The write-up reports aggregates only.
- Built by `scripts/wave5_ag.py board`. No model calls.

## Why

Boards 1 to 3 compared our pages with each other. Between clean, house-styled pages the owner is close to
indifferent (repeat consistency 1/2, 1/6, 3/6). Board 4 has the largest contrast available: the bank's own page.

## Items

- **Base items: wave 4 Q's 20 transcribed pages** (the bank's own content, copied exactly). Our side is the page
  drawn in the best configuration of `AG-integrate.md` (test 2's "best" arm) in the same house, same page size.
- **Extra stratum, up to 4 items:** wave 2 G / wave 3 L checked specs (our generated content for the same task as a
  real page of that filing), drawn in best (W calibration on Q's teardown, auto anchor, rows-only balance), chosen in
  a seeded random order (seed 20261229) among those that pass the look check. Their content differs from the real
  page's, so they are analysed apart from the base items.
- **4 repeats** of base items, left and right swapped, placed at least 8 items after the first showing.
- **3 attention checks:** a further G/L page (not used elsewhere on the board) with ours deliberately broken:
  (a) the body squeezed into the top 45% of the body area, (b) body type at 0.55 and title at 1.6 of the house size,
  (c) a garish off-house palette. Expected answer: real page picked, ours rated 1 or 2.
- Left/right is random (seed 20261229). Item order is random under the repeat spacing rule.

**Look check (before the board is built).** I look at every item's two images. An item is excluded if ours is
broken: text overlapping text or rules, clipped or overflowing text, a missing panel, unreadable type, or a page
that does not draw. Each exclusion and its reason is reported (count and reason in the write-up; page key in the
key file only).

**Masking, the same on both sides.** Bank logos, wordmarks, bank names, "Confidential"/draft marks and page numbers
are covered with flat grey boxes on the real page (boxes set by eye per page); our Kestrel logo and page number are
covered the same way (boxes from the pptx shapes). The board says that grey boxes hide logos and page numbers on both
sides. Both images are resampled to the same pixel width (the real page's, at most 1400 px) and saved as JPEG at
quality 85, so sharpness and compression do not give the answer away.

## Questions per item

1. **Which is the real bank page?** Left or right (forced).
2. **Would you send this page to a client as is?** 1 (no) to 5 (yes, unchanged), **for each of the two pages.**
   Deviation from the brief's wording, made here before any data: asking "would you send ours" would reveal which
   page is ours and teach the owner across items. Rating both keeps the board blind, and the real page's rating is
   a within-item reference.
3. Optional: what gave it away (chips: type and fonts, spacing and empty space, table style, rules and lines,
   colours, notes and source, density, alignment, other), and a free note.

## Hypotheses and analysis (base items, first showing, attention items excluded)

- **H1 identification.** Prediction: the owner identifies the real page on 70% to 95% of base items. Reported as
  k/n with a Wilson 95% interval.
  - "Indistinguishable" is claimed only if the rate is ≤ 60% and the interval includes 50%.
  - "Distinguishable" if the interval's lower bound is above 50%.
  - Otherwise: inconclusive.
- **H2 send as is.** Bar for a "client-ready" claim: ours rated ≥ 4 on at least 50% of base items. Prediction:
  30% to 60%. Also reported: the median of ours − real per item, and the share of items where ours ≥ real.
- **H3 (direction only).** Ours is rated lower on items where the owner identified the real page than on items
  where he did not (mean rating, both groups reported with n).
- **Consistency.** On the 4 repeats: same real-page pick on at least 3 of 4, and our rating within ±1 on at least
  3 of 4. Reported whatever it is.
- **Attention.** The board counts as attentive if at least 2 of 3 attention items have the real page picked and ours
  rated ≤ 2. If not, every result is reported but marked unreliable, and nothing is decided from it.
- **Extra stratum:** H1 and H2 reported apart (n ≤ 4: descriptive only).
- **Exploratory only:** identification and rating by house kind (hand profile vs auto profile) and page type; reason
  chips counted; Spearman correlation of our rating with the AG primary pass and with layout distance (n ≈ 20).

## What would change our plans

- H1 indistinguishable and H2 met: the renderer is not the bottleneck; the next work is content and deck writing.
- H1 distinguishable with the reason chips concentrated on one or two causes: those causes are the next renderer
  work, in that order.
- H2 failed with ours rated far below the real page: a gap the strict rules do not see; the notes name it.

## Amendment B4-1 (before the board was built or shown; no answers exist)

- **The extra stratum is dropped (0 items, within "up to 4").** Looking at the first G/L candidates showed that their
  content is not the real page's: other titles, other panels, other rows (e.g. a "Valuation Summary" football field
  beside a "Summary of financial analysis" page). They do not test "the same content", so they would mix a content
  difference into the identification question. The board has the base items, the repeats and the attention checks.
- **Attention checks use G/L pages** (their content mismatch does not matter there: ours is broken). Seeded order
  gave G-MO-FF, L-MO-COMPS, G-EV-COMPS; the squeeze did not draw on G-MO-FF ("text does not fit") nor on the next
  three, so the squeeze uses the next candidate that draws (G-KR-PREC). Breaks: squeeze (G-KR-PREC), type
  (L-MO-COMPS), palette (G-EV-COMPS). All three looked at: clearly broken.
