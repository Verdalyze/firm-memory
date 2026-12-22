# Choosing exhibits from the question alone

Exploratory planning exercise, 22 December 2026. Four invented businesses supplied twelve decisions. No deck, example library, page image, client material or external source was retrieved for this exercise. All outcomes concern written plans. We did not measure rendered density, speed, accessibility or banker preference.

## Design

One OpenAI agent created the facts, questions and a separate key with three requirements per decision. A different OpenAI agent saw only the twelve prompts. It first planned one exhibit per decision, then repeated the task with this interpretation of the owner's guidance.

> Choose the smallest display that lets the reader answer the question. Use a table when exact lookup or reconciliation needs it. Show thresholds beside the evidence. Repeat a form when questions repeat. Never invent a missing input. Use spare room to show the basis or driver of the comparison. Avoid defaulting to another table or bar chart. Preserve exact requested values, units, scope and exceptions.

Both rounds allowed 45 whitespace-separated words per plan. The planner could specify how to recover an answer without spelling it out. Each key item earns one point when the plan includes it or unambiguously identifies the fields and relationships needed to recover it. The key cannot supply a missing input. A fully recoverable decision needs all three items and no false claim. Length is only a proxy for instruction compactness.

## What the questions test

| Business | Two related decisions | Change in the third decision |
|---|---|---|
| Lark Laundry | West can take exactly 530 kg. Revised reservations leave East 10 kg spare after the same order. | Split 1,020 kg across exactly two sites. East and Hill leave 5 kg, versus 15 or 30 kg. |
| Pollen Pots | A strict 6% threshold over 800 pots triggers review for 49 rejects, but 48 is exactly at the boundary. | Count final scrap. At least 49 must be scrapped. Rework outcomes are unknown. |
| Mint Ferry | At 08:13 the rider can board Blue at 08:18 and arrive at 08:32. One minute later the earliest arrival becomes 08:46. | Red is accessible but late. Verify Blue's ramp before promising an accessible arrival by 08:50. |
| Bramble Bakery | A 48-tray order fits Friday lot M. A 49-tray order requires Saturday lot T. | Permit splitting. Ship 48 from M and 22 from T. The remaining 30 eligible trays exclude Thursday stock. |

## Recovery and answer visibility

The key author and I independently checked left and right plans with treatment labels removed. Six guided plans appeared on each side. Both readings gave all 24 plans full credit, with no unsupported claim detected. Each business scored 9/9 items per arm. The four changed questions also tied, including correct restraint on both unknowns. The test has a ceiling. It establishes neither a gain in recoverability nor equivalence on more difficult tasks.

A follow-up asked whether the complete decision was already written in the plan, including the requested number, time or status. An instruction to highlight a winner does not count here. Both readers agreed on all 24 classifications.

| Business | Explicit answer, baseline → guided | Stale after edit, baseline → guided |
|---|---|---|
| Laundry | 0/3 → 3/3 | 2/3 → 3/3 |
| Pottery | 1/3 → 3/3 | 3/3 → 3/3 |
| Ferry | 0/3 → 3/3 | 2/3 → 3/3 |
| Bakery | 0/3 → 3/3 | 1/3 → 3/3 |
| All | 1/12 → 12/12 | 8/12 → 12/12 |

The baseline named the complete answer only for the missing scrap count. For example its Monday plan specified the rate and review rule but left the verdict to the reader. Across the four changed questions the explicit count was 1/4 versus 4/4. Across the two missing inputs it was 1/2 versus 2/2. Baseline and guided plans used 463 and 461 words in total, medians 39 and 38. All met the cap. There is little evidence of shorter instructions.

### When to keep a repeated form

The guided plans repeated the same arrangement across the first two questions in all four businesses. The baseline changed the laundry exhibit from site rows to bars despite the same decision. The guided version kept three aligned subtractions. One line of arithmetic also sufficed for the pooled pottery test. Ferry sailings benefit from aligned rows because the reader checks departure, cutoff and arrival together. The same applies to the bakery's lot, quantity and expiry check. The final dispatch task changes to an ordered picking sequence with a reconciliation. This illustrates why forcing a different chart for every decision can discard useful alignment. We did not experimentally impose variety or establish that only tables work.

## Blind reuse after a fact changes

We deliberately changed one fact per case after seeing the plans. Each edit changes at least one requested answer. We then read the frozen wording against the new evidence without letting the planner revise it. A single obsolete input, computed value or status flags the whole plan. This is a failure test for copying stored wording. It does not estimate model regeneration accuracy.

| Family | First edit | Second edit | Third edit |
|---|---|---|---|
| Laundry | West reserves 49 kg, leaving 1 kg | East reserves 79 kg, leaving 1 kg | Order 1,026 kg. West and Hill leave 9 kg. |
| Pottery | Clay rejects 39. No review at 6%. | Clay rejects 34. Review at 6.125%. | One recovered, 48 scrapped. No review. |
| Ferry | Blue takes 15 minutes. Arrival 08:33. | Rider at 08:13. Blue 08:18 arrives 08:32. | Blue ramp certified. Blue 08:32 meets deadline. |
| Bakery | M expires Sunday. T ships Saturday. | M has 49 trays. M ships Friday. | Ship 72. M supplies 48 and T supplies 24, leaving 28. |

Both readers identified the same 20 stale plans. Three baseline plans carried only an outdated input, the laundry order, pier arrival or dispatch quantity. Five more carried a wrong result or evidence status. All twelve guided plans carried an obsolete result or status. The generic expiry sort in the baseline survived both single-lot edits. The guided instruction to copy M and Friday would dispatch the wrong lot after M's expiry moved to Sunday. In the original missing-data cases both arms became stale once the missing facts arrived.

## Candidate handoff for fresh facts

The planner distilled the following instructions before seeing the edited prompts. These are the exact rules tested.

- Subtract reservations from capacity at each site. List only configurations allowed by the splitting rule. Show available capacity less demand in matching units, flag shortages and rank feasible configurations by the requested criterion.

- Sum counts across categories before dividing by total production. Show the required defect stage and strictness of the review threshold beside the unrounded rate. Distinguish preliminary rejects from final scrap and flag missing rework evidence.

- Show each departure alongside its boarding cutoff, journey duration and arrival. Apply the stated cutoff convention, deadline and accessibility requirements before ranking arrivals. Distinguish unverified eligibility from confirmed failure.

- Sort inventory by expiry and mark eligibility against the required date. For indivisible orders, check each lot against full demand. When combining is allowed, draw from eligible lots in expiry order, reconciling shipments, unmet demand and eligible stock remaining.

I checked both sets of fresh calculations against the revised keys and the edited inputs. **Both passes recovered 12/12 correct answers.** The reviewer had previously calculated the edits for the stale-content check. The planner first saw the changed facts during this replay but had written the original plans and rules. Both received the edited questions plus these rules and were asked for answers with calculations. The original word limit did not apply to this replay. No matched regeneration without rules was run here. These checks show feasibility and cannot identify an effect of the rules.

Keep the task logic separate from the worked answer. For each new input, recompute the quantities and explicitly print the result and its basis. Check any decision that depends on new evidence, including previously unknown statuses. A new test should isolate authors from prior tasks, counterbalance order and use equally budgeted answer requests in both conditions.

## Limits and local audit

The same planner wrote the guided plans second. Another pass could explain greater specificity. Readers knew the cases, could infer treatment from style and used the same model family. The key author also scored the work. The 12 decisions are grouped into four businesses. The answer-visibility check and edited cases were chosen after reading the plans. The changed inputs were designed to make previous answers stale, so the observed rates are unsuitable as deployment error estimates. No production change follows.

Ignored folder `corpus/research/independent-choice/` contains `prompts.json`, `keys.json`, `baseline.json`, `guided.json`, `guidance.txt` and `design.txt`. Run `python blind.py` there to recreate `masked.json` and the guided-left IDs in `order.json` with Random(204). Run `python tally.py` for the primary counts from `head.json` and `review.json`. See `head-explicit.json` for direct answer flags in left/right order. `change.json` records the perturbations and `python edits.py` recreates `edited.json`. The remaining records are `stress.json`, `edited-keys.json`, `rules.json`, `recovery.json` and `recovery-planner.json`.

## Extension to four unfamiliar questions

Two previous participants wrote plans independently for four new synthetic problems, at most 65 words each. One got the ordinary planning request. The other also received this instruction.

> Print the current answer beside the evidence that determines it. Show the nearest alternative or boundary, preserve units and disclose any unresolved condition. Choose a form for the comparison and keep exact values where readers need them. State which relationship to recompute on refresh without caching old conclusions.

Each set gave four correct explicit answers with comparators and no unsupported claims. All eight plans fit the word budget. Unlike the initial twelve, this comparison shows no advantage on answer visibility. Both authors already knew the earlier research. Only the instructed plans explicitly requested a fresh calculation on changed inputs (4/4 versus 0/4). That is instruction following. The four cases were subsequently changed to test whether it helps correctness.

| Case | Original decision | Change | Correct refreshed conclusion |
|---|---|---|---|
| Rig disposals | B loses 10% of net proceeds annually versus A at 12.86%. C nets $11m, below $12m. | Require strictly more than $15m net. | No sale qualifies. B nets exactly $15m. |
| Revenue bonus | 25% reported growth reduces to 5% after stripping acquisitions and FX. Equality fails the strict cutoff, so no bonus. | Include equality. | Pay at 5%, with the same numerator and denominator. |
| Well permits | D and F deliver 58 L/s at £8m. E and F deliver 53 L/s. D and E cannot share the trunk. | Allow sharing but charge £1m extra. | D and F still win. D and E now cost £10m against a £9m budget. The reason for exclusion changes. |
| Spectrum leases | Net amounts in thousands are USD 900, USD 960 and CAD 1,200. Without FX the winner is unknown. | Supply 0.80 USD per CAD and remove the first annual fee of USD 60,000. | All three now earn USD 960,000. |

The coordinator applied the instructed handoff and a reviewer solved from edited facts alone. Both returned 4/4 correct. The reviewer had previously seen the cases. Copying the original result plus justification would cause errors on every case, even the unchanged winner. No incremental accuracy gain established. See the [operating instructions](question-first-handoff.md) for the proposed separation between reusable questions and current evidence.

Local inputs and answers sit alongside the earlier records in files beginning with `novel` and `fm-novel`. The checklist was written before inspecting the plans but after one response file existed. We scored the primary output manually, without timing or preference ratings.
