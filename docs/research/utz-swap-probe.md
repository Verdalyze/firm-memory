# A valuation can keep every price and still change its meaning

Exploratory follow-up to the [carryover audit](revision-carryover.md), 22 December 2026. I read the two date panels on printed page 12 of [Citi's July 19 Utz book](https://www.sec.gov/Archives/edgar/data/1739566/000119312526362085/d75151dex9916cxxv.htm) independently from the renderer code. The local 21-page packet preserves the original wording and images. This replay verifies the page image hash and uses the [two existing PDF exports](utz-transfer.md). No new slide or modified document was created. The reviewer knew the source and prior study. This is one chart with two paired renderings, without independent replication or blind scores.

The key records 34 prices in cents. Each panel has two benchmarks, seven low and high pairs, and one analyst median. The observations are June 18 and July 17. June 19 in the title is a committee date. Poppler supplied PDF word locations. A manually bounded region locates each panel, row and endpoint in the exports. The first intact check failed because a $15.51 footnote entered the grid. Limiting the grid to y below 470 points in top-down coordinates excluded this note. Both intact exports then matched all 34 slots.

## Perturbations after extraction

Every trial swaps values in a fresh in-memory copy of the readback. Of 561 possible single swaps, three exchange identical prices. They correctly pass as no-ops. The whole-range test exchanges complete pairs among the 12 ranges without medians and exchanges the two analyst triples. Its initial test expected 67 because it counted the identical trading intervals. Excluding that no-op leaves 66 changed trials.

| Check | Single swaps caught / 558 | Whole ranges caught / 66 |
|---|---:|---:|
| Whole page price counts | 0 | 0 |
| Low ≤ high, median in range and spot ≤ proposal on this exhibit | 257 | 0 |
| Price counts by date panel | 286 | 36 |
| Price counts by method row, pooling dates | 504 | 60 |
| Either date or method counts differ | 538 | 66 |
| Either difference or invalid order | 558 | 66 |
| Exact source price by panel, row and endpoint type | 558 | 66 |

Both exports gave identical counts. The 301 ordered single swaps all fail at least one grouped count. For example, exchanging the June and July DCF lows still leaves two plausible intervals and the same four values on the DCF row. A date-specific check catches it. The 20 swaps missed by both grouped counts occur inside a single panel and row. Ordering catches those here. Offer premiums are specific to this page and cannot be universal constraints.

A source key indexed by the intended observation date, method and endpoint is useful only if their labels remain attached. This probe assumes correct fixed positions. Changing the two date headers alone would leave this check unchanged. Likewise it cannot detect a displaced bar, clipping, a stale workbook, or an incorrect key shared by two reviewers. A future probe should independently extract visible date and method labels before assigning numeric roles and test label-only mutations. Do not promote this fixed grid to a general production rule.

## Replay

With Poppler and the local original packet and exports, run the commands below from the checkout. Four tests passed. Two final replays matched.

```sh
PYTHONPATH=src:. .venv/bin/python -m pytest -q tests/test_utz_swap_probe.py
.venv/bin/python -m scripts.utz_swap_probe
```
