# Board 2: owner results (aggregates only)

Protocol: docs/research/protocols/Board2-human.md (with Amendment 1), registered before any answer existed.
- The answers file is held outside the repository; its SHA-256 is `5c0a97ff9c74d6f03e505a67767c353bc6fe59072166753a87ad1b275e437254`.
- 36 of 36 questions were answered; none was marked tie or both wrong.

## Primary measure 1: rater consistency (reported first, as registered)

**1 of 6 swapped repeats got the same verdict.**
- On 5 of the 6, the owner chose the same *position* both times (the same letter), not the same page.
- The repeats were among the most different pairs on the board: difference 0.62–0.88, five "form" pairs and one "lead" pair.
- Position overall: B was chosen on 22 of 36.

Reading:
- At this consistency, any agreement figure from this board is bounded near chance. A rater who reproduces 1 in 6 verdicts cannot be predicted above that level.
- The pre-registered H-type, H-banker and H-gpt tests are still run, as registered, but they are uninterpretable as tests of taste.
- The result does not mean the owner has no taste. It says that, between two clean, defect-free renderings of the same content in the same house style, the choice is close to indifferent. Board 1 agrees: 1 of 2 repeats.
- The product implication:
  - variation of this kind is safe, since either version is acceptable;
  - taste must be learned from cases where the owner rejects something, not from forced choices between acceptable pages.

## Form preference (exploratory)
On the 17 form pairs (a chart redraw against the table as written), "as written" was chosen 10 times and the columns redraw 7. This is not distinguishable from 50/50.

## What changes
- Stop forced-choice boards between acceptable variants.
- Next human signal:
  - absolute accept or reject per page, with the reason in a few words;
  - real defect seeding, where one side of a pair carries a known flaw, to measure sensitivity to the flaws we can control.

## Registered arms H-type and H-banker (wave 4 U; aggregates only)

Driver: `scripts/wave4_u.py`, committed with the banker prompt hash before any model call. The answers file was re-hashed and matches the SHA-256 above. Data: the 30 base pairs (the 6 swapped repeats are used only for consistency and the flip rate). Per-pair data is outside the repository. Both tests are one-sided exact binomial, as registered. Remember the owner reproduced only 1 of 6 verdicts, which caps what either test can show.

| arm | result | raw p | Holm, 2 tests |
|---|---|---|---|
| H-type: owner picked the lower `type_spread` page | 15 of 20 decisive pairs (95% CI 0.51 to 0.91); 10 pairs tie on the feature | 0.021 | **0.041** |
| H-banker: Opus banker persona agrees with the owner | 18 of 30 (60%; CI 0.41 to 0.77); no ties or errors | 0.181 | 0.181 |

- **H-type**: `type_spread` is largest body type size over smallest, minus 1, measured on the pptx each board page was rendered from (the definition in `rank.py`, as used by `scripts/wave3_o.py`). It differs on 20 of the 30 pairs. It is supported before correction and after Holm over the two arms we have. If H-gpt is added as a third test and happens to have the largest p, the Holm-adjusted p for H-type becomes 0.062, so the result does not survive a third test unless H-gpt's p is below about 0.069 (3 x 0.0207 = 0.062 is the case where H-gpt does not enter the first rank; the adjusted value is the larger of 3 x 0.0207 and the next bound). Treat it as fragile.
- **H-banker**: not supported (p = 0.18, Holm 0.18 with 2 tests, 0.36 with 3 in the worst case).
- **Order-swap flip rate of the banker**: 0 of 6 (it chose the same page both times on all 6 repeats, including the 5 where the owner kept the same letter and the 1 pair where the owner chose the same page). So the model is consistent with itself (6 of 6) where the owner was 1 of 6. The banker's position share is 17 A of 36, the owner's is 14 A of 36.
- **Model-vs-model**: the banker agrees with the lower-`type_spread` rule on 17 of 20 pairs where that feature differs, more often than the owner does (15 of 20). The only other model arm (GPT, H-gpt) is still pending from Codex. Compose's hand score agrees with the owner on 12 of 30 and with the banker on 14 of 30 (both at chance).
- **Decision rules, as registered**: H-type is supported after Holm over the two arms in hand, so `type_spread` enters compose as a penalty, with the caveat that the owner's consistency of 1 in 6 weakens any reading and that H-gpt's p can push the adjusted value over 0.05. H-banker is not supported, so the banker persona may not be used to choose; whether it may filter is not decided by this test.
- **Caveats**: `type_spread` may be confounded with the form axis (columns redraws add chart text sizes); the registered analysis does not adjust for that and it was not run as an extra. 40 of 40 Opus calls were used (36 planned, 4 re-asks for 3 replies that did not parse as JSON; q2 and q13 needed a second answer, q13 a third). The prompt was not changed between calls.
