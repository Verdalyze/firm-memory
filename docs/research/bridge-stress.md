# A balancing bridge can reverse the ownership story

Exploratory open-reference replay, 22 December 2026. [Perella Weinberg October 2026 investor presentation, PDF p. 12](https://investors.pwpartners.com/static-files/d4d1a9aa-6432-4473-9dda-d662f104c14b#page=12), mapped in [R14](layout-examples.md). The original stacked bars show Class A increasing from 46% to 82% of the instrument count. Swapping every class and matching movement series flips those percentages to 54% and 18%. All six reported totals and five changes still reconcile. The renderer even retains the verb “rose” when the percentage falls.

## Detection counts

One intact control and 29 planted errors. Every case exported through PowerPoint XML and LibreOffice and retained 28 numeric labels. The existing reconciliation accepted all 30. A first pass tested numeric edits only. Two fresh runs adding a legend swap agreed.

| Change | Cases | Per-class arithmetic | Unordered numbers | Ordered numbers | Ordered plus class key |
|---|---:|---:|---:|---:|---:|
| Intact | 1 | 0 | 0 | 0 | 0 |
| Exchange one pair of balance components | 6 | 6 | 0 | 6 | 6 |
| Exchange one pair of movements | 5 | 5 | 0 | 5 | 5 |
| Reverse exchange sign and offset issuance | 5 | 5 | 5 | 5 | 5 |
| Reverse issuance sign and offset exchanges | 5 | 5 | 5 | 5 | 5 |
| Transfer 0.1 million between movement categories | 5 | 1 | 5 | 5 | 5 |
| Transfer 1 million from units to shares at every date | 1 | 0 | 1 | 1 | 1 |
| Swap both series and movements throughout | 1 | 0 | 0 | 1 | 1 |
| Swap only the two class legend labels | 1 | 0 | 0 | 0 | 1 |
| Errors flagged | 29 | 22 | 16 | 28 | 29 |

Per-class arithmetic tests whether each opening component plus its corresponding movement explains the closing component to within 0.1 million. The original has one-tick residuals, so strict equality would flag genuine data. The unordered comparison retains duplicate counts. The ordered comparison follows R14's x buckets then reads top to bottom. The class key compares the vertical order of the two class nouns in the upper-right legend. The two series retain their original color order for this study. Changing only the swatch colors would evade the check.

Use class reconciliation when the source supports the mapping. Ask for a review of unexplained residuals. Tie each amount back to dated category evidence and check legend-to-bar associations separately. A legitimate reversal of stack order with matching colors and keys would also change this page-specific signature. These synthetic variants of one known exhibit cannot establish accuracy across other issuers. No production renderer or benchmark default changed.

## Reproduce

Use the local hash-checked original under corpus/research/coverage-independent and an unused output folder. The outputs contain deliberately incorrect charts. Keep them outside the publication workflow.

```sh
PYTHONPATH=src:. .venv/bin/python -m scripts.bridge_stress corpus/research/coverage-independent/stress-new
```
