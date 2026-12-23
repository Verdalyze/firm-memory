# R06 results • 22 December 2026

The [frozen protocol](R06.md) tested agreement on reused development images. Both high-effort Astra reviewers selected the same decisive winner on **62 of 68** original pairs (91.2%). Four pairs split and GPT-6.3 tied on two others. Equal weighting of the eight families gives 94.1%. Both reviewers preserved all ten decisive winners when the sides switched.

| Reviewer | Left | Right | Tie | Accepted as shown |
|---|---:|---:|---:|---:|
| GPT-6.3 | 43 | 23 | 2 | 74/136 |
| GPT-6.2 | 43 | 25 | 0 | 69/136 |

The 136 positions exclude reversals and include reused slides. Acceptance diverged on 17 positions (exploratory). The written reasons on the six split or tied comparisons suggest a specific tension between widening forecast columns and keeping supporting tables aligned with long labels intact. Preserve both alternatives for human review when these constraints conflict.

| Family | Shared decisive choices / originals |
|---|---:|
| 5and2 | 11/11 |
| bumble | 7/7 |
| coolco | 1/1 |
| golden | 7/9 |
| lakeshore | 5/5 |
| soho | 17/19 |
| surgery | 12/14 |
| ulysses | 2/2 |

The 80% disagreement-review trigger did not fire. Retain both as research reviewers only. Neither should approve slides or supply personal preference labels. Both favored the left side in aggregate. Ten reversals cannot rule out order effects elsewhere. The 17 contents share frames across eight families, two with at most two pairs. These counts describe this fixed set. Each reviewer saw one batch, so shared training, order, and within-batch context may contribute to agreement. This run cannot establish superiority or transfer to complex graphics. No private votes were examined. An independent owner comparison and unseen deal families would be needed to evaluate ranking usefulness.

## Reproduction

From repo root run `.venv/bin/python scripts/r06_score.py` with the local R05 frames and two R06 JSONL files. Python 3.13.14, standard library. Each arm received and reviewed all 78 existing frames. No generation, missing judgments, replacements or discarded attempts. The scorer checked the frame digest, assignment key, index coverage, family consistency and reversed identities. Repeated scoring produced byte-identical local joins. Historical scores stay separate.

## Follow-up received 23 December 2026

In local handoff 038 the independent custodian reported agent agreement with the owner on **16/33** decisive base pairs for matched62 and **18/31** for matched63. Their respective agreements with the historical model reviewer were 58/67 and 56/65. These reused comparisons do not validate either reviewer as a substitute for the owner. Keep the arms separate. No individual ratings were imported.
