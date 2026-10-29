"""H20 manipulation check (layer score) and H21 colour counts. Judge-free.
usage: uv run python scripts/depth_check.py layers <runA> <runB> ...   (prints per-run mean layer score)
       uv run python scripts/depth_check.py h21                         (real vs v3b colour counts)"""
import json
import random
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

from firm_memory.palette import palette_of

ROOT = Path("corpus")


class _Tables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth, self.tables, self.buf = 0, [], []

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.depth += 1
            if self.depth == 1:
                self.buf = []

    def handle_endtag(self, tag):
        if tag == "table" and self.depth:
            self.depth -= 1
            if not self.depth:
                self.tables.append(" ".join(self.buf))

    def handle_data(self, d):
        if self.depth:
            self.buf.append(d)


def layers(html: str, png: Path) -> dict:
    p = _Tables()
    p.feed(html)
    metrics = any(re.search(r"premium", t, re.I) and re.search(r"(equity|enterprise|aggregate) value|\bEV\b", t, re.I)
                  for t in p.tables)
    return {"colours": len(palette_of(png)) >= 4, "metrics_table": metrics,
            "dashed": bool(re.search(r"(border|outline)[^;{}]*dashed|stroke-dasharray", html, re.I)),
            "marker": bool(re.search(r"rotate\(\s*45deg\)|[◆♦]|<polygon", html, re.I))}


def boot(diffs, n=4000, seed=0):
    rng = random.Random(seed)
    s = sorted(sum(rng.choices(diffs, k=len(diffs))) / len(diffs) for _ in range(n))
    return sum(diffs) / len(diffs), (s[int(0.025 * n)], s[int(0.975 * n) - 1])


def tasks_of(run):
    return json.loads((ROOT / "bench/runs" / run / "run.json").read_text())["tasks"]


def score_run(run):
    d = ROOT / "bench/runs" / run
    out = {}
    for t in tasks_of(run):
        if (d / f"{t}.html").exists():
            ls = layers((d / f"{t}.html").read_text(), d / f"{t}.png")
            out[t] = sum(ls.values()), ls
    return out


if sys.argv[1] == "layers":  # last half of the runs is arm B; paired per task over arm means
    runs = sys.argv[2:]
    a, b = runs[: len(runs) // 2], runs[len(runs) // 2:]
    sa, sb = [score_run(r) for r in a], [score_run(r) for r in b]
    common = set.intersection(*(set(s) for s in sa + sb))
    mean = lambda xs: sum(xs) / len(xs)
    diffs = [mean([s[t][0] for s in sb]) - mean([s[t][0] for s in sa]) for t in sorted(common)]
    for name, ss in (("A", sa), ("B", sb)):
        for dev in ("colours", "metrics_table", "dashed", "marker"):
            print(name, dev, round(mean([s[t][1][dev] for s in ss for t in common]), 3))
    m, ci = boot(diffs)
    print(f"layer score B − A: n={len(diffs)} diff={m:+.2f} CI [{ci[0]:+.2f}, {ci[1]:+.2f}]")
else:
    tasks = {json.loads(p.read_text())["id"]: json.loads(p.read_text()) for p in (ROOT / "bench/tasks").glob("*.json")}
    rows = []
    for run in ("sonnet-xbank-v3b-20261220020614", "sonnet-xbank-v3b-20261220050511"):
        for t in tasks_of(run):
            png = ROOT / "bench/runs" / run / f"{t}.png"
            if png.exists():
                rows.append((tasks[t]["accession"], len(palette_of(ROOT / tasks[t]["slide"])), len(palette_of(png))))
    deals = sorted({r[0] for r in rows})
    by = {d: [r for r in rows if r[0] == d] for d in deals}
    rng, n, stats = random.Random(0), 4000, []
    for _ in range(n):
        rs = [r for d in rng.choices(deals, k=len(deals)) for r in rng.choices(by[d], k=len(by[d]))]
        stats.append(sum(r[1] - r[2] for r in rs) / len(rs))
    stats.sort()
    m = sum(r[1] - r[2] for r in rows) / len(rows)
    print(f"H21: n={len(rows)} deals={len(deals)} real mean {sum(r[1] for r in rows)/len(rows):.2f}, "
          f"AI mean {sum(r[2] for r in rows)/len(rows):.2f}, real − AI {m:+.2f} CI [{stats[100]:+.2f}, {stats[3899]:+.2f}]")
    print(f"single hue: AI {sum(r[2] <= 1 for r in rows)/len(rows):.0%}, real {sum(r[1] <= 1 for r in rows)/len(rows):.0%}")
