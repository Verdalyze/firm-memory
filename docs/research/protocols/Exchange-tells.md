# Which design problems do the explanations identify?

**Prioritize the footer and the chart labels.** In the first historical HTML run, free-text explanations mentioned collisions on all 17 pages with an automated geometry warning. The two additional pages they flagged each revealed a real problem on inspection. By contrast, the judge never used our four heading terms despite near-universal dark bands in HTML. Judge silence gives little assurance about house style.

## What we counted

Exploratory audit of [H25-GPT](../2026-12-21-h25-chatgpt.md), 22 December 2026. No new calls. We knew the repeat scores, the layout study and one example of judge wording. Before tallying, we fixed eight case-insensitive substring families from the judge prompt and design concerns. We searched only the AI explanations, separately from the flaw job. One mention per family per response at most. A mention includes praise, negation and ambiguous words such as stock. It cannot establish that an image contains a defect.

The 125 renders produced 250 candidate and 250 matching reference explanations. References recur. The paired columns give candidate minus reference mention rates in percentage points on the same 26 tasks from 12 deals, averaging both passes and both runs per route, then tasks within each deal and deals equally. This excludes nine tasks with missing native slides.

| Family | Candidate / 250 | Filed / 250 | HTML gap | Native gap |
|---|---:|---:|---:|---:|
| Symmetry, cards, grids | 7 | 3 | +1.7 | +1.0 |
| Emoji, icons | 0 | 0 | 0 | 0 |
| Gradients | 0 | 0 | 0 | 0 |
| Generic, stock | 61 | 60 | +11.8 | −11.8 |
| Uniformity, spacing, hierarchy | 91 | 90 | −10.4 | +4.2 |
| Header, band, navy, banner | 0 | 0 | 0 | 0 |
| Typography, font, bold | 0 | 1 | −0.7 | 0 |
| Collision, clipping, overflow | 61 | 0 | +51.7 | 0 |

All 61 collision mentions came from 140 HTML responses. Both passes mentioned collisions on 27 renders and one pass on seven. Zero of 110 native responses did. This cannot certify the native pages. The [H27 pixel test](../2026-12-21-layout-audit.md) found dark bands on 69/70 HTML and 0/55 native renders. On matched tasks the deal-weighted rates were 97.9% HTML, 0% native and 12.5% filed. Measure heading treatment directly against the mapped reference. A universal ban would also discard legitimate bank designs.

## What inspection changed

The archived H26 geometry screen covers 35 first-run HTML pages. Among 17 flagged, 13 had collision mentions twice and four once. Of 18 unflagged, 16 had no mentions. On the remaining two we checked the rendered images and explanation text. Bowhead image 13 had the final note below the footer rule, crowded against the confidentiality label. Baldwin image 15 had a dashed marker through the merger price. Text rectangles alone miss collisions with non-text elements. These checks used the original bank task mapping and historical outputs. The targeted review cannot estimate recall on all pages.

Three HTML images changed AI score by more than 0.40 between passes. Comparing each to the filed page exposed separate analytical losses.

- Clearwater Analytics p. 25, first HTML run, 0.86 to 0.12. Both explanations flagged notes crossing valuation output. The bank table also separates two cohorts and populates transaction multiples. The draft combines cohorts and leaves individual multiples unavailable.
- Soho House p. 18, second HTML run, 0.12 to 0.58. Both flagged notes crossing the peer summary. The filed exhibit walks two forecast bases through to share price. The peer table relegates the valuation ranges to a line at the bottom.
- Soho House p. 9, second HTML run, 0.62 to 0.20. Neither explanation identifies the full loss of the offer line, bottom sensitivity matrix and DCF sensitivity annotation. The filing's $9 line lets the reader compare every method to the deal. The draft requires the reader to supply the comparison.

The generator had restricted evidence. Restore analytical elements only when verified in an authorized source. A reconstruction with the full book belongs in a separate experiment. On unseen books, test notes against a reserved footer boundary and price markers against label bounds, including clean controls where a line crosses only a bar. Preserve chart values and all notes. The current data support those checks and leave the effect of style changes on banker preference unresolved.

## Replay

Run the following from the repository root with Pillow and the local archive. Output triples are total mentions, both-pass occurrences and single-pass occurrences. Route 0 is HTML and 1 is native.

```python
import json, re
from statistics import mean
from scripts.layout_audit import ROOT, band

archive = ROOT / "h25-chatgpt"
runs = json.loads((archive / "results.json").read_text())["runs"]
tables = []
for pair in runs:
    blocks = []
    for run in pair:
        folder = archive / "bench/runs" / run
        rows = [r for r in map(json.loads, (folder / "judgements.jsonl").read_text().splitlines())
                if r["kind"] == "ai" and r["judge"] == "gpt-6.1-sol"]
        log = {(r["task"], r["subject"]): " ".join(r["result"]["tells"]).casefold() for r in rows}
        ids = {p.stem for p in folder.glob("*.jpg")}
        assert len(rows) == len(log) == 2 * len(ids)
        assert set(log) == {(t, s) for t in ids for s in ("candidate", "real")}
        blocks.append(log)
    assert blocks[0].keys() == blocks[1].keys()
    tables.append(blocks)

cases = [(i, t) for i, pair in enumerate(tables) for t, s in pair[0] if s == "candidate"]
common = sorted(set.intersection(*({t for j, t in cases if j == i} for i in range(4))))
meta = {t: json.loads((ROOT / "tasks" / (t+".json")).read_text()) for _, t in cases}
deals = {meta[t]["accession"] for t in common}
assert (len(cases), len(common), len(deals)) == (125, 26, 12)
def avg(f, i):
    return mean(mean(f(j, t) for t in common if meta[t]["accession"] == d
                     for j in [i, i+2]) for d in deals)

terms = ["symmetr|card|grid", "emoji|icon", "gradient", "generic|stock",
         "uniform|spac|hierarch", "header|band|navy|banner", "typograph|font|bold",
         "overlap|occlu|clip|overflow"]
def count(i, t, s="candidate", pattern=terms[-1]):
    return sum(bool(re.search(pattern, p[t,s])) for p in tables[i])

for pattern in terms:
    counts = [[count(i, t, s, pattern) for i, t in cases] for s in ("candidate", "real")]
    print(pattern, [(sum(c), c.count(2), c.count(1)) for c in counts],
          [round(avg(lambda j,t: (count(j,t,pattern=pattern)-count(j,t,"real",pattern))/2, i), 4) for i in [0,1]])

for i in [0,1]:
    print("collision mentions", i, sum(count(j,t) for j,t in cases if j%2 == i))
geometry = json.loads((ROOT / "layout-audit.json").read_text())[0]
assert set(geometry) == {t for i,t in cases if i == 0}
for warning in [True, False]:
    print("collision", warning, [count(0,t) for t,r in geometry.items()
                                 if bool(r["hits"] or r["crop"]) == warning])
flags = {(i,t): band(archive / "bench/runs" / runs[i][0] / (t+".jpg")) for i,t in cases}
real = {t: band(archive / x["slide"]) for t,x in meta.items()}
for i in [0,1]:
    print("bands", i, sum(y for (j,t), y in flags.items() if j%2 == i),
          avg(lambda j,t: flags[j,t],i), avg(lambda j,t: real[t],i))
print("band mentions on actual bands", sum(bool(re.search(terms[5],p[t,"candidate"]))
     for (i,t), y in flags.items() if y for p in tables[i]))
```
