# Can an agent propose an exhibit without seeing a prior page?

Exploratory test on a new question about the fictional Kestrel deal. The [design study](kestrel-design.md) used public examples. Here the planning agents had no access to those examples.

## Separate planning from rendering

Two fresh OpenAI contexts received the five-year model assumptions in text, the price, the return hurdle and a hypothetical utilization problem. Both were instructed to avoid file and tool access. One received additional text specifying Arial, black 25 pt headings, blue subtitles, a project footer, common comparison bases and decision thresholds. These were manually supplied rules. Neither planner called the MCP server. The new tool option was separately tested on synthetic approved exports.

The first planner proposed a shared price scale with a staffing break point. The other proposed a five-year payroll grid and $1 million of contingent consideration. Both referred to $63 million as the asking price, an error. The buyer's opening indication is $63 million and the seller wants $72 million. I corrected the role label, combined the plans and used the existing Kestrel master. Only planning was isolated. The renderer and reviewer already knew the original designs. This exercise cannot establish that the rules caused a better plan.

| Plan | Components in reading order |
|---|---|
| Additional rules | Three price rows, two exit columns, threshold strip, payment conditions |
| Brief only | Five-year payroll grid, price rows, temporary versus persistent cost explanation, conditional offer |
| Combined exhibit | Payroll grid, three aligned price rows, two exit columns, four versus five hires grid, proposed terms |

## Decision test

At $100,000 per additional technician, the first year reduces cash by $450,000 after tax. A recurring $600,000 cost also reduces exit EV by $4.2 million. The model checks both effects independently using the 6% after-tax interest rate on outstanding debt. The $63 million bid yields 19.41% under plan, 19.26% for one year of extra staffing and 17.59% for permanent staffing. Four permanent positions clear the hurdle. Five miss. The $100,000 cost is an illustrative incremental assumption, unrelated to planned hires in the original forecast.

The proposed $62 million upfront fits the $62.36 million permanent-case ceiling. A $1 million payment after two years adds $0.718 million at today's value at 18%. Paying it in the persistent case would exceed the ceiling. A temporary recovery followed by a relapse remains a risk. Recheck contract protections and the full payment schedule before any offer. This is a separate scenario for the board, not a change to the original deck.

Build with the setup in the design study, setting STAFFING=1 and FINAL=Hiring-sensitivity. The editable price marks use model coordinates. Regenerate after changing payroll assumptions.

## Use with a connected agent

Call `work_brief` with topic `pricing`, mode `independent` and stage `evidence`, then `analysis`, `design` and `review`. Supply the current case separately. Design and review receive approved numbered rules. No library or examples are required. The mode provides instructions and does not revoke other tools. Limit access separately when running a blind evaluation.

For a prospective study, freeze identical decision briefs and permitted inputs. Compare rules alone with rules plus an authorized example on unseen deals. Score correct roles, cash timing, breakpoint, conflicting evidence, unsupported reuse and blinded editing effort. Label components after planning to avoid priming layout choice. A failed price-role check blocks promotion.
