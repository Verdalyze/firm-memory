# R01 results • The strict agreement rule failed

**Decision.** Do not automatically confirm a source from layout and numbers. Keep verified mappings. The new rule avoided four wrong suggestions at the cost of one correct link, missing the joint criterion in [the frozen plan](R01.md). The plan was committed at 6255562 before scoring. All eight conditions completed. No exclusions, deviations or tuning.

| Condition | Forced correct | Forced wrong | Screened correct | Screened wrong | Screened declined |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original present | 4 | 0 | 3 | 0 | 1 |
| Original absent | 0 | 4 | 0 | 0 | 4 |

Forced selection necessarily gets every absent case wrong. That comparison measures the cost of a missing rejection option. The more informative observation is which usable links the screen discards. With the correct page available the Janus bridge ranked first on numbers and fourth on layout. The joint score placed it first. Requiring both signals to rank it first suppressed the right answer. One of two deals met both requirements across all queries.

| Query | Target ID | Present ranks, layout / digits / joint | Screened present | Absent forced ID | Absent winner ranks, layout / digits / joint | Screened absent |
| --- | ---: | --- | --- | ---: | --- | --- |
| Mister Car Wash history | 263 | 1 / 1 / 1 | 263 | 229 | 21 / 1 / 1 | decline |
| Mister Car Wash plan | 264 | 1 / 1 / 1 | 264 | 275 | 42 / 1 / 1 | decline |
| Janus Henderson bridge | 286 | 4 / 1 / 1 | decline | 285 | 17 / 1 / 1 | decline |
| Janus Henderson seed case | 289 | 1 / 1 / 1 | 289 | 197 | 8 / 10 / 1 | decline |

The IDs are one-based positions in the fixed full pool. The bridge's absent winner was the previous page of the same filing. These two transactions are insufficient to estimate a population error rate. They have now been used for development. Any relaxation of the agreement rule needs separate cases.

## Replay

From the checkout with the ignored packets and local exports, run `python -m scripts.r01` twice and compare stdout byte-for-byte. The script verifies the packet and query digest and all page hashes. Python 3.12.16, NumPy 2.3.5, Pillow 13.0.0, pypdfium2 5.13.0, CPU only. The two outputs matched exactly. The previously generated PDFs are inputs. No generation, reviewer judgments, model calls or external uploads occurred in this test.
