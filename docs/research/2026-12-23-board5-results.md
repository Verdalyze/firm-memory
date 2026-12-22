# Board 5 results: the hor-stack page beside the real bank page

Protocol: [Board5-human.md](protocols/Board5-human.md), written before the board was shown. Answers and key are private and kept outside the repository (answers sha256 a6d04f96…). Only aggregates are reported here.

## What came back
- Picks on all 19 items. No send-as-is ratings and no reason chips were returned. As with board 4, H2, H3 and the chip counts can't be scored. They are reported as missing, not imputed.

| | result | registered rule |
|---|---|---|
| H1, base items (first showing) | real page identified on **12 of 12** (Wilson 95% 0.76–1.00; one-sided binomial p = 0.0002) | "distinguishable" if the lower bound is above 50% |
| Repeats (sides swapped) | 4 of 4 consistent | ≥3 of 4 |
| Attention items | real page picked 3 of 3 (ratings missing) | ≥2 of 3 |
| Side bias | L picked on 8 of 19 | none |

**H1: distinguishable.** Every hor-stack page was identified.

## Board 4 vs board 5 (exploratory, the 12 shared pages)
- Board 4 (base renderer, older masking): 9 of 12 identified.
- Board 5 (HOR tell fixes stacked, masking symmetric): 12 of 12.

Under the protocol's rule this is **"no movement"**: the HOR tell fixes don't reach what the owner sees. The comparison is confounded, because board 5 also changed the masking. Board 4's three misses may have come from masking noise, not from our pages being better. Either way, removing named tells (duplicated labels, plain footnote markers, placeholder words, padding) doesn't make our pages pass.

## What this changes
- The tell-level fixes stay opt-in and are not promoted to defaults on the strength of this board.
- The gap is above the level of individual glyphs and labels. The next work looks at what a real page *contains*: how many exhibits, how deep each one is, and how typography varies by role. This is the investigation Codex proposed in codex-055, run independently (see `2026-12-23-exhibit-depth-type.md` when it lands).
- Future boards keep one question (the pick). The owner answers that and nothing else, consistently.
