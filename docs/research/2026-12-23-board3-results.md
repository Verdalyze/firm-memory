# Board 3: owner results (aggregates only)

- **Protocol:** docs/research/protocols/S-board3.md, registered before any answer existed.
- **Data:** the answers file is held outside the repository; its SHA-256 is `8f7c3441a09c0bd2a1467afef18421a8bc4fdd544139075ee6e21f825d2a2800`. 38 of 38 answered (yes / fix / no = 2 / 1 / 0).

## Primary measures, in the registered order
1. **Consistency:** 3 of 6 repeats got the exact same answer; 4 of 6 were within one step. This triggers the registered rule "3/6 or worse": per-defect cells are noise, and no per-defect decision is taken.
2. **H-strong:**
   - Not as-is on strong-flaw pages: 5/10, against 4/8 clean.
   - One-sided Fisher p = 0.68; Holm p = 1.
   - **Not supported.** This is against the registered expectation, which was that it would be supported.
3. **H-mild:**
   - Not as-is on mild-flaw pages: 5/10, against 4/8 clean.
   - p = 0.68; Holm p = 1.
   - Not supported (as expected).

## Group summary

| group | n | not as-is | reject | mean answer |
|---|---|---|---|---|
| real bank pages | 4 | 1 | 1 | 1.50 |
| clean renders | 8 | 4 | 1 | 1.38 |
| mild flaw | 10 | 5 | 2 | 1.30 |
| strong flaw | 10 | 5 | 3 | 1.20 |

The ordering follows the expected direction (real > clean > mild > strong), but the differences are small against the rater's own repeat noise.

Registered clean-vs-real rules:
- Clean rejects were 1 of 8, under 3, so the baseline renderer is not declared the bottleneck.
- The clean mean is below the real mean.
- One real bank page was rejected outright.

## Descriptive (noise-level per the registered rule; no decision rides on it)
- Only two flaws were answered "No" at both severities: **empty band** and **too sparse**. Both are forms of unfilled space.
- They agree with wave 4 Q's empty-band finding (house.MAX_GAP) and with wave 4 X's fidelity v2 `gap` term.
- Misaligned numbers and overlong titles were accepted as-is at both severities.

## Reading
Across three boards the owner's single-page and pair judgments of clean, house-styled pages are close to indifferent:
- board 1: 1/2 repeats consistent;
- board 2: 1/6;
- board 3: 3/6 exact.

The only signal that has recurred is unfilled space:
- empty band and sparse pages rejected at both severities here;
- fewer type sizes preferred on boards 1 and 2 (H-type).

Per the registered rules this is a hypothesis for the next test, not a finding.

The next owner instrument should use far larger effects (real book page against our render, side by side) or ask for free-text edits on our best pages, rather than small seeded deltas.
