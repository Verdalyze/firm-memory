# Local spacing repair across historical layouts

The [transfer check](H25-geometry-transfer.md) supports trying local spacing changes on the GPT tables. The effect shrank sharply on the older archive. Treat layout family as a decision variable.

| HTML sample | Measured / available | Text warnings | Padding only | Notes only | Padding and notes | Auto height only | Padding and auto height |
|---|---:|---:|---:|---:|---:|---:|---:|
| GPT first | 35 / 35 | 17 | 13 | 3 | 13 | 1 | 17 |
| GPT second | 35 / 35 | 15 | 11 | 1 | 11 | 0 | 13 |
| Older archive | 271 / 487 | 20 | 3 | 3 | 7 | 5 | 8 |

Counts are cleared warnings using unchanged character count and at least the original number of measured text lines. The combined padding and height change succeeded where both single treatments failed on four first drafts, two second drafts and zero older drafts. This is a page-level diagnostic across repeated briefs. A cleared warning alone cannot establish a good design.

**Regeneration comparison.** Of the 17 flagged first drafts, 11 still had warnings in the second draft. Four of the 18 previously clear pages acquired a warning. Both were independent generations of the same briefs. This leaves 14 pages clear twice. Regeneration can change the analysis along with the layout. The two unresolved second-run cases involved notes and footer text.

**Measurement limits.** The archived 488 eligible assignments had one missing PNG and no duplicate HTML at the same size. All 216 unmeasured files contain SVG. The original DOM check ignores SVG text. It can also miss text crossing rules. The [judge explanations](Exchange-tells.md) on at least one pass mentioned collisions on 17/17 and 12/15 flagged pages. The structured flaw job identified all 32 warnings on both passes and additionally flagged nine geometry-clear pages at least once. These are overlapping signals, with no human sensitivity estimate.

Run `python -m scripts.exchange_spacing` with Chrome and Pillow. Local measurement files are written under corpus/research/exchange. Both historical H25 incomplete HTML runs are excluded. No archived slides are edited.
