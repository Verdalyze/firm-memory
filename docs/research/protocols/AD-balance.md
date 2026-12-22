# AD: give free vertical space out instead of rejecting it (wave 5 AD)

Registered 22 December 2026 on branch `wave5-ad`. This was before the sweep ran with the balance pass and before any eye-check pair was drawn.
- Code under test: `compose.distribute`, with `compose / distinct (..., balance=True)`, in the commit that adds this file.
- Driver: `scripts/wave5_ad.py`.
- Outputs: `<workspace>/firm-memory-wave5-ad/`.
- No model calls. Board-3 answers and its key are not opened.

## Background

- Wave 5 AA found that our bad pages pack content into the top 30 to 50% and leave a 0.31 to 0.38 tail above the notes, or split exhibits with a 0.20 to 0.25 gap.
- A rejection rule cannot be calibrated on real pages, because real banks leave tails when their content is short.
- The hypothesis: the generator should distribute free vertical space the way a banker would, rather than reject the page.

## The pass (frozen in the registering commit)

`distribute(slide, style, size, limits=BALANCE)` tries drawings in order. It stops at the first one whose bands are all within the limits.

`BALANCE` is AA's suggested limits, in shape units: lead 0.20, mid 0.17, tail 0.20.

1. **As drawn.**
2. **Body runs to the page's own notes** (profile `fit.frame: "notes"`). Type that the frame shrank can grow back. The renderer never sets type above the house size.
3. **Rows stretch** into spare height (`body.justify`), one rung at a time: 0.5, 0.75, 1, 1.5, 2, 3 em.
   - Only rungs above the house's own value are tried.
   - 3 em is the largest stretch measured on a real bank page (Morgan Stanley; swarm D).
4. **Tighten and centre.** The block group is drawn in a body area of 0.9, 0.8, 0.7 or 0.6 of its height (spec v2 `frame.body`).
   - It is then shifted so the space left above and below is equal.
   - A gap between exhibits closes as the lower one moves up. What is left is split between the heading and the notes.

**Guard.** A drawing from steps 2 to 4 is used only if it breaks no rule that the first drawing kept (`_no_worse`):
- no new collision, with `collide.collisions(tables=True)`;
- no smaller minimum type;
- no table type above the house body size;
- no new orphan whitespace, ragged bottoms, stretched table or overlap.

If no drawing meets the limits, the pass returns the one with the least excess. Excess is the sum, over bands, of the height above the limit. The first drawing is always eligible.

**Bands are read from where the content area starts** (the first drawing's top block), not from the first block of the new drawing. Space pushed under the heading therefore counts, as a *lead* band. This applies to every "after" measure below.

House styles without a profile (the default house, 2 of K's 10 frames) can only use step 4: the renderer's `justify` and `fit` need a profile. Labelled (key–value) panels and bullets do not stretch in the renderer, so step 3 can only lengthen the table beside them, and the ragged guard limits that.

## What was looked at before registering (discount it)

- The pass was built on the test fixtures and on 5 frames from AA's eye check: MQ-DCF-v1@1056_citi, SOHO3.1@1600_default, SOHO1.1@1600_default, SOHO1.1@1056_morgan-stanley and GS6@1056_jp-morgan.
- Two changes came from looking at them:
  - the 0.75 and 1.5 em rungs were added after Citi's labelled panel turned the 1 em rung into ragged bottoms;
  - re-centring was added after the first tightened pages split their space 0.12 above and 0.22 below.
- These 5 frames are part of the sweep. They are excluded from the eye sample.
- From AA's existing sweep (the "before" data): 1,001 candidates pass every STRICT rule except the band rule (V0), and 303 of them (30%) have a tail over 0.20 or a mid gap over 0.17. 49 of STRICT's 281 zero-valid frames have a candidate whose only failure is the band rule.

## Sweep

Wave 3 K's 478 frames, with every candidate as in AA (`wave5_aa._cands`). Each candidate is measured as drawn ("before") and after `distribute` ("after"). Y's registered rule values are used, with text inside a table counted as a collision; "after" is read from the content top.

Validity:
- **V0:** every STRICT rule except the band rule.
- **STRICT:** wave 4 Y's `fails(c, STRICT)`. Its band rule is the tallest empty band, lead included, at most 0.15.
- **GAP:** V0, plus no mid band over 0.10 and no tail or lead band over 0.39. These are `compose.GAP`'s shape limits, with a lead band held to the tail limit.

Reported, before and after:
- among V0, STRICT-valid and GAP-valid pages, the share with a tail over 0.20, a mid gap over 0.17, a lead over 0.20, and any of these;
- frames with at least 1 and at least 2 valid candidates, and zero-valid frames, under STRICT and GAP (V0 too);
- frames gained and lost;
- the modal table type size over the house body size on V0 pages (median and P10);
- harm counts: new collisions, smaller minimum type, type over the house size;
- which step each candidate ended on.

## Criteria (registered)

| | criterion | bar |
|---|---|---|
| P1 space | share of V0 pages with any band over BALANCE (tail > 0.20, mid > 0.17, lead > 0.20) | after ≤ half of before |
| P2 no harm | new collisions (tables=True), type over the house, smaller min type | all 0 |
| P2 no harm | frames lost | STRICT 0, GAP ≤ 2 |
| P3 yield (secondary) | zero-valid frames under STRICT | falls by ≥ 10 |
| P4 eye | 12 blinded pairs | ≥ 10 judged after better or equal, and ≥ 6 after better |

**Supported** if P1, P2 and P4 hold. P3 is reported against its bar but does not decide.

## Eye check (criteria written before any pair is drawn)

**Sample.** Pages that would ship but for their space: before is V0, before has a band over BALANCE, and `distribute` changed the page.
- One candidate is drawn at random from each eligible frame, the 5 dev frames excluded.
- 12 frames are drawn at random, seed 20261228.
- Each pair is shown left and right in a random order. The key is written to `eye-key.json` and opened only after all 12 calls are written down.

**Calls.** For each pair: L better, R better, or equal.

A page is **better** if its empty space reads as intended: no band of more than about a fifth of the body area sits under the last exhibit or between two exhibits that belong together. It must also not do any of the following:
- (a) stretch rows so far that a table reads as isolated lines (row pitch over about 3 text lines);
- (b) overlap, clip or crowd text;
- (c) use smaller type;
- (d) pull apart exhibits that belong together;
- (e) leave the content floating, with a gap under the heading clearly larger than the space a banker would leave. If one page has (e) and the other has a tall tail, the calls are **equal**.

**Equal** if neither page is clearly better.

After unblinding, a call of "before better" counts against the pass.
