# Board 2: pre-registration (human layout ratings)

Registered 22 December 2026, before board 2 is built or shown to the owner. Nothing in this document may change after the first board-2 answer exists.

## Data
- The owner's blind answers on board 2: about 30 base pairs of clearly different layouts of the same content (built by wave 3 K), plus 6 swapped repeats.
- Options are A, B, both acceptable, both wrong, plus an "as-is" flag per page.
- Individual labels stay private (outside the repository). Only aggregates are reported.

## Primary measures
1. **Rater consistency:** the share of the 6 swapped repeats given the same verdict. It is reported first because it bounds every agreement figure below.
2. **H-type** (from wave 3 O, fixed direction): the page with lower `type_spread` (fewer distinct body type sizes) is preferred. One-sided exact binomial over decisive pairs where the feature differs. Supported if p < 0.05.
3. **H-banker** (from wave 3 O, fixed direction): the Opus banker-persona prompt with the 24 rules in docs/research/literature/ib-deck-rules.json, run on the same pairs after the human answers are frozen and with no access to them, agrees with the owner. One-sided exact binomial, with the order-swap flip rate reported alongside. Supported if p < 0.05.
- With 2 primary tests, Holm correction is applied.

## Secondary measures
- The share of pages marked "goes in as-is".
- Agreement of compose's hand score with the owner.
- The GPT judge, if Codex supplies one.
- All exploratory; no decision rides on them.

## Decision rules
- If H-banker is supported, a banker-persona Opus may *filter* candidates, never choose for the firm.
- If H-type is supported, `type_spread` enters compose as a penalty.
- If neither holds, model judges stay out of ranking, and human pairs remain the only ranking signal.

## Amendment 1 (22 Dec, before board 2 is built or answered)
- **Third pre-specified arm, H-gpt.** The OpenAI reviewer setup of R05 (docs/research/protocols/R05.md), run by Codex blind on the board-2 pairs after the owner's answers are frozen, agrees with the owner. One-sided exact binomial. Holm correction now covers 3 primary tests.
- **Motivation, from aggregates already known:** on board 1, GPT matched the owner on 21/32 (p = 0.055) against Opus's 17/32, while the two models agreed with each other on 54/66.
- **Axis of difference.** Each pair records which axis differs (form, lead, arrangement or split). An exploratory analysis reports owner consistency and model agreement per axis.
