"""Compare additional proxy passages against other deals as negative controls."""
import json
import re
from pathlib import Path
from statistics import mean

from research_depth import BASE, anchors, estimate

OUT = Path("corpus/research/sources")
TOPICS = {
    "price": ["unaffected", "closing (?:stock |share )?price", "premium", "per share price",
              "merger consideration", "per share in cash", "trading day"],
    "forecast": ["projections", "forecast", "free cash flow", "ebitda", "revenue",
                 "capital expenditures", "net income", "margin"],
    "bridge": ["net debt", "cash and cash equivalents", "total debt", "fully diluted",
               "enterprise value", "equity value", "shares outstanding"],
    "valuation": ["discount rate", "perpetuity", "multiple", "terminal", "sensitivity",
                  "comparable", "median", "precedent", "implied"],
}


def retrieve(proxy, excerpts):
    other = proxy
    for excerpt in excerpts:
        offset = proxy.index(excerpt)
        other = other[:offset] + " " * len(excerpt) + other[offset + len(excerpt):]
    blocks = {i: other[i:i + 2000].lower() for i in range(0, len(other), 2000)}
    selected = {}
    for topic, patterns in TOPICS.items():
        scores = {i: sum(bool(re.search(p, block)) for p in patterns)
                  for i, block in blocks.items() if i not in selected}
        for i in sorted(scores, key=scores.get, reverse=True)[:3]:
            if scores[i]:
                selected[i] = topic
    return selected, set().union(*(anchors(blocks[i]) for i in selected))


def run(sample):
    ids = (BASE / f"set-{sample}.txt").read_text().splitlines()
    tasks = [json.loads((BASE / "tasks" / (tid + ".json")).read_text()) for tid in ids]
    assert all(t["approved"] for t in tasks)
    sources, index = {}, {}
    for task in tasks:
        deal = task["accession"]
        if deal in sources:
            continue
        root = Path("corpus/edgar") / deal
        proxy = (root / "proxy.txt").read_text()
        excerpts = {t["facts"] for t in tasks if t["accession"] == deal}
        offsets, extra = retrieve(proxy, excerpts)
        index[deal] = dict(offsets=offsets, length=len(proxy), supplied=sorted(map(len, excerpts)),
                           url=json.loads((root / "proxy.json").read_text())["url"])
        sources[deal] = dict(passages=extra, full=anchors(proxy))
    rows = []
    for task in tasks:
        deal = task["accession"]
        slide = (Path("corpus") / task["slide"]).with_suffix(".json")
        filed = anchors(json.loads(slide.read_text())["text"])
        source = sources[deal]
        missing = filed - anchors(task["facts"])
        row = dict(id=task["id"], deal=deal, n=len(filed), missing=sorted(missing))
        for method in ("passages", "full"):
            row[method + "_found"] = sorted(missing & source[method])
            for label, targets in [("", missing), ("decimal_", {x for x in missing if "." in x})]:
                if not targets:
                    continue
                key = label + method
                row[key] = len(targets & source[method]) / len(targets)
                row[key + "_control"] = mean(len(targets & d[method]) / len(targets)
                                              for k, d in sources.items() if k != deal)
                row[key + "_delta"] = row[key] - row[key + "_control"]
            if filed:
                row[method + "_gain"] = len(missing & source[method]) / len(filed)
        rows.append(row)
    stats = {k: estimate(rows, k) for k in sorted({k for r in rows for k in r if isinstance(r[k], float)})}
    print(sample, len(rows), sum(len(r["missing"]) for r in rows), stats, flush=True)
    (OUT / (sample + ".json")).write_text(json.dumps(dict(index=index, stats=stats, rows=rows), indent=2))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for sample in "ra":
        run(sample)
