"""AN protocol: tables for both arms from the coded pages and the scored reader answers.
Usage: python scripts/an_analyse.py ANN_DIR  (ANN_DIR holds sample.csv, coding/, armb/scores.json)"""
import csv
import json
import math
import random
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ACROSS = 2000  # bootstrap resamples


def wilson(k, n, z=1.96):
    if not n:
        return (float("nan"),) * 2
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(xs):
        j = i
        while j + 1 < len(xs) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2
        i = j + 1
    return r


def spearman(x, y):
    if len(set(x)) < 2 or len(set(y)) < 2:
        return float("nan")
    return statistics.correlation(ranks(x), ranks(y))


def cluster_boot(groups, stat, seed=1):
    """Percentile 95% CI of stat(list of items) resampling whole clusters (dict key -> items)."""
    rng, keys, vals = random.Random(seed), list(groups), []
    for _ in range(ACROSS):
        items = [it for k in (rng.choice(keys) for _ in keys) for it in groups[k]]
        v = stat(items)
        if v == v:
            vals.append(v)
    vals.sort()
    return (vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]) if vals else (float("nan"),) * 2


def load(d):
    rows = {r["page_id"]: r for r in csv.DictReader(open(d / "sample.csv"))}
    for n in (1, 2):
        for f in sorted((d / "coding").glob(f"pass?_{n}.jsonl")):
            for line in open(f):
                if line.strip():
                    rows[json.loads(line)["page_id"]].update(json.loads(line))
    return list(rows.values())


def arm_a(pages):
    print("## Arm A\n")
    for split in ("dev", "held-out", "all"):
        ps = [p for p in pages if split == "all" or p["split"] == split]
        an = [p for p in ps if p["question"] != "non_analytical"]
        print(f"### {split}: {len(ps)} pages, {len(an)} analytical\n")
        print("| page type | pages | mean tokens | complete chains | partial chains | chains (c+p) per 100 tokens |")
        print("|---|---|---|---|---|---|")
        for t in ("chart", "table", "text", "other"):
            g = [p for p in an if p["page_type"] == t]
            if not g:
                continue
            tok = sum(int(p["tokens"]) for p in g)
            c, pa = sum(p["complete_chains"] for p in g), sum(p["partial_chains"] for p in g)
            print(f"| {t} | {len(g)} | {tok / len(g):.0f} | {c} | {pa} | {100 * (c + pa) / tok:.2f} |")
        x = [int(p["tokens"]) for p in an]
        y = [p["complete_chains"] + p["partial_chains"] for p in an]
        books = defaultdict(list)
        for p in an:
            books[p["exhibit"]].append(p)
        st = lambda items: spearman([int(p["tokens"]) for p in items], [p["complete_chains"] + p["partial_chains"] for p in items])
        lo, hi = cluster_boot(books, st)
        print(f"\nSpearman(tokens, complete+partial chains) = {spearman(x, y):.2f} (book bootstrap {lo:.2f} to {hi:.2f}); "
              f"pages with any chain {sum(v > 0 for v in y)}/{len(y)}; complete chains {sum(p['complete_chains'] for p in an)}\n")
        dec = [p for p in an if p.get("decision")]
        cond = [p for p in dec if p.get("condition")]
        cs = Counter(p["condition_status"] for p in cond)
        k = cs["explicit"]
        lo, hi = wilson(k, len(cond))
        byb = defaultdict(list)
        for p in cond:
            byb[p["exhibit"]].append(p)
        blo, bhi = cluster_boot(byb, lambda it: sum(p["condition_status"] == "explicit" for p in it) / len(it))
        print(f"Decisions {len(dec)}/{len(an)}; grounded reversal conditions {len(cond)}: " + ", ".join(
            f"{s} {cs[s]}" for s in ("explicit", "footnote", "data", "absent")) +
              f". Explicit {k}/{len(cond)} = {k / max(1, len(cond)):.0%} (Wilson {lo:.0%} to {hi:.0%}; book bootstrap {blo:.0%} to {bhi:.0%})\n")
        if split == "all":
            q = Counter(p["question"] for p in ps)
            print("Questions: " + ", ".join(f"{a} {b}" for a, b in q.most_common()) + "\n")
            ch = [p for p in an if p["page_type"] == "chart"]
            tot = Counter()
            for p in ch:
                tot.update(p["annotations"])
            print(f"Chart pages {len(ch)}: annotations per chart page " + ", ".join(
                f"{a} {tot[a] / len(ch):.1f}" for a in ("value_labels", "event_labels", "refline_labels", "callouts", "plot_footnotes")) +
                  f"; pages with any callout {sum(p['annotations']['callouts'] > 0 for p in ch)}, any event label "
                  f"{sum(p['annotations']['event_labels'] > 0 for p in ch)}\n")
            for p in ch:
                print(f"- {p['page_id']} ({p['question']}): {p['annotations']}, condition {p.get('condition_status')}")
            print()


def arm_b(rows):
    print("## Arm B\n")
    ms = ("value", "unit", "period", "scope", "exception", "exception_exact", "implication")
    print("| variant | " + " | ".join(ms) + " |")
    print("|---" * (len(ms) + 1) + "|")
    for v in ("V0", "V1", "V2a", "V2b"):
        g = [r for r in rows if r["variant"] == v]
        cells = []
        for m in ms:
            k = sum(r[m] for r in g)
            lo, hi = wilson(k, len(g))
            charts = defaultdict(list)
            for r in g:
                charts[r["chart"]].append(r)
            blo, bhi = cluster_boot(charts, lambda it: sum(r[m] for r in it) / len(it))
            cells.append(f"{k}/{len(g)} ({lo:.0%}–{hi:.0%}; {blo:.0%}–{bhi:.0%})")
        print(f"| {v} | " + " | ".join(cells) + " |")
    print("\nImplication on the four 'depends' charts only:")
    for v in ("V0", "V1", "V2a", "V2b"):
        g = [r for r in rows if r["variant"] == v and r["depends_item"]]
        k = sum(r["implication"] for r in g)
        lo, hi = wilson(k, len(g))
        print(f"- {v}: {k}/{len(g)} (Wilson {lo:.0%}–{hi:.0%})")
    print("\nPer chart × variant (exception lenient / implication):")
    for c in sorted({r["chart"] for r in rows}):
        print(f"- {c}: " + "; ".join(
            f"{v} {sum(r['exception'] for r in rows if r['chart'] == c and r['variant'] == v)}/"
            f"{sum(r['implication'] for r in rows if r['chart'] == c and r['variant'] == v)}" for v in ("V0", "V1", "V2a", "V2b")))


if __name__ == "__main__":
    assert wilson(0, 10)[0] == 0 and abs(spearman([1, 2, 3], [3, 2, 1]) + 1) < 1e-9 and ranks([5, 5, 1]) == [1.5, 1.5, 0]
    d = Path(sys.argv[1])
    arm_a(load(d))
    arm_b(json.loads((d / "armb" / "scores.json").read_text()))
