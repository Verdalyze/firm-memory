# Does adding the dated proxy help when page text fails?

## Exploration plan

Use the same 114 frozen scripts from 12 exhibits, including paraphrases and label swaps. No new authored claims. The first-mention rule uses the shortest distance from each value to the first label anchor in a bank page. The proxy may repeat labels in unrelated paragraphs. Compare nearest-distance on the benchmark's matched proxy section against the page rule. For the combined test use the proxy only when the page abstains. If both reach a substantive decision but disagree, abstain. Do not resolve disagreement by voting. Retain the range-order check. Count correct and wrong support, false alarms and abstention separately. The selected proxy section and generated mutation grammar make this easier than auditing free-form prose. Do not deploy based on these examples.

## Results

| Method | Valid supported | Valid flagged | Incorrect flagged | Incorrect supported | Abstentions |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Bank page, first mention](2026-12-21-binding.md) | 15 | 0 | 23 | 0 | 76 |
| Matched proxy section | 44 | 1 | 43 | 1 | 25 |
| Both, abstain on disagreement | 44 | 1 | 43 | 1 | 25 |
| Both, stricter proxy anchors, post hoc | 39 | 0 | 40 | 0 | 35 |

The proxy alone accounts for all improvements over bank text in the unguarded run. Combining sources did not improve the proxy total. The proxy is also where the original 12 claim pairs were checked during construction. This is a favorable test for the proxy. It cannot establish that the same method reconstructs an unrelated book.

Both unguarded mistakes involve Utz. The label “trading peers” had only “trading” in the proxy, in numerous unrelated contexts. The matching code incorrectly supported the reversed paraphrase. After seeing this, I required all label terms distinguishing the two sides to occur in the proxy before using proximity. This lost eight decisions that were correct and withheld both errors. Words may still occur in unrelated paragraphs. Do not interpret 79/79 correct decisions on development variants as an accuracy estimate. The source of truth still needs to bind a value to its case, date and units. A new test needs unseen books, dates, hard negatives sharing every word and true examples with no matching evidence.

Run `python -m scripts.research_dual_source` locally. The checker sees only the claim text and extracted evidence. The evaluation harness uses known labels, preselected deal sections and the existing controlled grammar.
