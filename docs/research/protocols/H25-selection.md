# Can a judge choose between two drafts?

The first judge pass picked the lower estimated probability of AI authorship within each pair of drafts. A second pass scored the same images. A positive gain means the chosen draft scored lower than the other draft. Neither pass involved a banker. This retrospective check uses only [the GPT replication](../2026-12-21-h25-chatgpt.md).

| Route | Eligible tasks | First-pass choices | Repeat confirms / ties / reverses | Apparent gain | Repeat gain |
|---|---:|---:|---:|---:|---:|
| HTML | 35 | 31 | 13 / 8 / 10 | .116 | −.014 |
| Native | 26 | 19 | 11 / 2 / 6 | .147 | .093 |

The initial gain is positive by construction. In the HTML arm it vanished on repeat. Requiring at least .10 separation left 11 HTML choices with a repeat gain of −.027 and ten native choices with +.154. These thresholds are exploratory. The two routes have different eligibility and abstention patterns.

On the 26 tasks available in both arms, average the chosen tasks within deals and then weight represented deals equally. HTML gave −.031 across 12 deals, ranging from −.060 to −.008 when omitting each deal once. Native gave +.094 across ten deals, ranging from +.080 to +.110. Reversing selection and evaluation passes gave −.015 for HTML and +.050 for native. Tied first-pass estimates abstain. The second pass uses the same model, so shared bias remains.

A placebo selection uses two ratings of the same bank image assigned to the two drafts. The repeat gain was −.001 for HTML and +.002 for native. A control with bank pages alone understates the volatility of draft judgments.

**Decision.** Keep a single AI score out of automatic draft selection. Native ranking merits a fresh test with an independent judge. Assess the financial question, qualifiers and data coverage separately. See the [omission audit](H25-omission-audit.md).

Run `python -m scripts.h25_selection` from the repo environment with the archived inputs. The final diagnostic lines use routes 0 and 1 for HTML and native and passes 0 and 1 for original and repeat. Pair scores compare each draft to its reference. They are secondary to this diagnostic.
