# H25-GPT | What a unanimous win can hide

This exploratory audit uses the existing [blind replication](../2026-12-21-h25-chatgpt.md). A unanimous win requires the candidate to beat the filed slide in both image orders on both passes of the board preference question. A persistent gap requires the judge to credit a criterion on the filed slide once and reject that same criterion on both candidate passes. The same model family produced and judged the candidates. The votes measure repeated model judgments, with no banker labels.

| Group | Rendered | Unanimous wins | Wins with a persistent gap |
| --- | ---: | ---: | ---: |
| First HTML | 35 | 12 | 12 |
| First native | 28 | 8 | 7 |
| Second HTML | 35 | 14 | 13 |
| Second native | 27 | 7 | 5 |
| Total | 125 | 41 | 37 |

Among winners, 30 had at least two gaps. Of 308 bank-credited criterion opportunities across winners, 129 had persistent gaps. Weighting each of the 11 deals with a win equally gives a 95.1% mean within-deal share of winners with gaps. The 41 winners cover only 18 distinct tasks. The 15 failed native attempts out of 140 assignments remain unscored. See [coverage bounds](H25-GPT-coverage.md).

All 60 unanimous losses and 24 other outcomes also had gaps. That near-universal flag is too blunt for automatic rejection. Compound criteria mix coverage, accuracy and styling. The judge may also err on the single bank pass. The counts do not establish that omissions caused preference or that 37 winners contained material omissions.

## Two deliberately selected examples

I compared the original JPEGs to the first native exports visually and verified both reconstructed initial prompt hashes against the generation cache. These cases illustrate distinct mechanisms.

- **GUESS, filed page 17, image g10665dsp037.** The bank summarizes the one-day premium across 48 transactions with a 34.2% median. The candidate gives an EV to adjusted EBITDA comparison for three retail deals with a 6.2x median. Both the sample size and premium were in the input. The broad precedent transactions label permitted a different analytical question. The two native candidates won unanimously while all four attempts had the same eight persistent gaps.
- **Bowhead, filed page 20, image ny20080231x2_exc12-img20.** The bank lists annual earnings and GAAP equity from 2027 through 2031. The candidate gives assumptions and implied value without either series. None of the original equity figures of 353, 403, 448, 490 and 526 million appeared as those digit strings in the supplied facts. Three attempts won unanimously. All four showed the same two gaps. A generator should request the missing schedule or disclose its absence.

## Next falsification test

Use new deals with multiple plausible analyses and matched source pages. Cross a precise question in the brief with a verified schedule excerpt, holding style and renderer fixed. Give all open-reference arms the same book and page mapping, varying only whether a verified schedule is surfaced alongside the brief. Test missing evidence separately with a deliberately withheld schedule. Have a reviewer blinded to arm check the metric, sample, dates and basis in the exported image against the page. Count unsupported additions and explicit abstentions separately. A wrong multiple in place of a premium fails even if the table looks good. A withheld input must never produce an invented forecast. A consistent improvement from supplying evidence alone on already supported questions would weaken the task-label explanation.

## Reproduction

Run in the repository root with the project environment and local GPT archive. No generation or scoring calls.

```python
from pathlib import Path
import json
root = Path("corpus/bench/h25-chatgpt")
real = {r["task"]: r["result"]["met"] for r in map(json.loads, (root/"bench/real-content.jsonl").read_text().splitlines())}
rows = []
for i, runs in enumerate(json.loads((root/"results.json").read_text())["runs"]):
    jobs = {}
    for run in runs:
        for line in (root/"bench/runs"/run/"judgements.jsonl").read_text().splitlines():
            r = json.loads(line)
            t = r["task"]
            if r["kind"] in ("pair", "content"):
                key = (run, r["kind"], r["order"])
                j = jobs.setdefault(t, {})
                assert key not in j
                j[key] = r["result"]
    for t, j in jobs.items():
        votes = [j[run, "pair", order]["verdict"] for run in runs for order in ("CR","RC")]
        met = [j[run, "content", None]["met"] for run in runs]
        gaps = [k for k, (bank,a,b) in enumerate(zip(real[t], *met, strict=True)) if bank and not (a or b)]
        result = votes[0] if len(set(votes)) == 1 else "mixed"
        rows.append((i, t, result, gaps))

from statistics import mean
from collections import Counter
from scripts.h25_chatgpt import spec, PACK, hashlib

assert len(real) == 35 and len(rows) == 125
print(Counter((r, bool(g)) for i,t,r,g in rows))
wins = [(i,t,g) for i,t,r,g in rows if r == "better"]
print(Counter((i, bool(g)) for i,t,g in wins))
print(len({t for i,t,g in wins}), sum(len(g)>=2 for i,t,g in wins))
print(sum(len(g) for i,t,g in wins), sum(sum(real[t]) for i,t,g in wins))
deals = {t[:20] for i,t,g in wins}
print(len(deals), mean(mean(bool(g) for i,t,g in wins if t[:20] == d) for d in deals))
for i,t,g in wins:
    if i == 1 and t.endswith(("g10665dsp037", "ny20080231x2_exc12-img20")):
        task = json.loads(Path("corpus/bench/tasks", t + ".json").read_text())
        prompt = spec.spec_prompt(task, PACK.read_text())
        assert (root/"1-native"/hashlib.sha256(prompt.encode()).hexdigest()).exists()
        print(task["slide"], [(j,r,m) for j,s,r,m in rows if s == t])
```
