# H25-GPT | Does the sign survive missing exports?

Exploratory audit of [the completed replication](../2026-12-21-h25-chatgpt.md). Native PowerPoint produced 55 of 70 requested slides. HTML produced all 70. Six tasks failed in both native attempts and three in one. The 26 fully paired tasks cover 12 deals. Valuation range charts lost 10 of 24 attempts and tables lost 5 of 46. The [horizontal label replay](../2026-12-21-render-replay.md) remains separate.

| Native minus HTML | Complete tasks | All tasks, lowest possible difference | All tasks, highest possible difference |
|---|---:|---:|---:|
| Estimated probability of AI authorship | −0.08538 | −0.12379 | +0.09050 |
| Preference score against the filed page | +0.05769 | −0.25714 | +0.17143 |

For comparability with the original estimate each task receives equal weight. Keep every observed attempt, including successes on partially rendered tasks. Assign each of 15 missing attempts either endpoint of the score scale. Treating every missing export as a loss and a maximum AI score yields the adverse column for each metric, respectively −0.25714 and +0.09050. These are sensitivity scenarios. A failed export has no observed appearance. Neither sign is robust to the full range. Weighting each deal equally gives an AI difference of −0.07351 on complete tasks and bounds of −0.12469 to +0.09059 on all tasks. These bounds describe missingness only. They exclude sampling uncertainty.

The 125 stored repeat JPEGs and HTML companions match their originals byte for byte. Both passes contain 875 expected jobs each. This checks stored inputs, with no independent record of provider receipt. The separate shared rejudge path could render orphan word lists. After b8fc64a an offline copy replay reproduced 35, 28, 35 and 27 image sets, skipping 6 and 7 orphan HTML files. The original GPT code already copied only rendered images.

## Offline reproduction

Run from the repository root in the project environment with the local archive. The paired score compares each candidate to its bank reference. Order disagreement contributes zero.

```python
from statistics import mean
from scripts.h25_chatgpt import ROOT, IDS, MODEL, analysis, json

report = json.loads((ROOT / "results.json").read_text())
rows = [analysis.mean_rows(*(analysis.per_task(ROOT, run, MODEL) for run in pair))
        for pair in report["runs"]]
tasks = IDS.read_text().splitlines()
assert len(tasks) == 35 and [len(r) for r in rows] == [35, 28, 35, 27]
for metric, low in [("ai_candidate", 0), ("pair", -1)]:
    for fill in (None, low, 1):
        effects = {}
        for t in tasks:
            if fill is None and any(t not in r for r in rows):
                continue
            scores = [r[t][metric] if t in r else fill for r in rows]
            effects[t] = mean(scores[1::2]) - mean(scores[::2])
        deals = {t[:20] for t in effects}  # EDGAR accession prefix
        print(metric, fill, mean(effects.values()),
              mean(mean(v for t, v in effects.items() if t[:20] == d) for d in deals))
```
