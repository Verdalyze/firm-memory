"""Summarise rule-recovery runs against the pre-registered rules (docs/research/2026-12-20-rule-recovery.md)."""
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

from firm_memory.analysis import spearman


def ci(xs, n=4000, seed=0):
    xs = [x for x in xs if x is not None]
    if not xs:
        return None, (None, None), 0
    rng = random.Random(seed)
    ms = sorted(sum(rng.choices(xs, k=len(xs))) / len(xs) for _ in range(n))
    return sum(xs) / len(xs), (ms[int(.025 * n)], ms[int(.975 * n) - 1]), len(xs)


def fmt(m):
    mean, (lo, hi), k = m
    return "n/a" if mean is None else f"{mean:.3f} [{lo:.3f}, {hi:.3f}] n={k}"


def rows(cond):
    return [json.loads(x) for x in Path(f"corpus/bench/rule-recovery-{cond}.jsonl").read_text().splitlines()]


def table(rs, key, sub=None):
    groups = defaultdict(list)
    for r in rs:
        groups[r[key]].append(r[sub] if sub else r)
    for g, xs in groups.items():
        print(f"  {key}={g}: recall {fmt(ci([x['recall'] for x in xs]))} | precision {fmt(ci([x['precision'] for x in xs]))}"
              f" | auc {fmt(ci([x['auc'] for x in xs]))} | rules {sum(x['rules'] for x in xs) / len(xs):.1f}")
    return groups


def paired_ci(xs, alpha, n=4000, seed=0):
    rng = random.Random(seed)
    ms = sorted(sum(rng.choices(xs, k=len(xs))) / len(xs) for _ in range(n))
    return sum(xs) / len(xs), ms[int(alpha / 2 * n)], ms[int((1 - alpha / 2) * n) - 1]


def h21(rs, variants=("r3a", "r3b", "r3c")):
    """H21 (pre-registered): paired AUC gain over sum_grade, 98.33% bootstrap CI (Bonferroni over 3 variants)."""
    alpha = 0.05 / len(variants)
    verdict = {}
    for v in variants:
        print(f"{v.upper()}:")
        ok, pooled = True, []
        for D in (4, 8, 16, 32):
            pairs = [(r[v]["auc"], r["auc"]) for r in rs if r["D"] == D and r["auc"] is not None]
            gain = [a - b for a, b in pairs]
            m, lo, hi = paired_ci(gain, alpha)
            print(f"  D={D}: auc {sum(a for a, _ in pairs) / len(pairs):.3f} vs base {sum(b for _, b in pairs) / len(pairs):.3f}"
                  f" | gain {m:+.3f} [{lo:+.3f}, {hi:+.3f}] n={len(pairs)}")
            ok &= (lo > 0) if D >= 8 else (hi >= 0)
            pooled += gain if D >= 8 else []
        verdict[v] = (ok, sum(pooled) / len(pooled))
        print(f"  eligible: {ok}; mean gain over D>=8: {verdict[v][1]:+.3f}")
    passing = [v for v, (ok, _) in verdict.items() if ok]
    print("adopt:", max(passing, key=lambda v: verdict[v][1]) if passing else "none (sum_grade stays)")


if __name__ == "__main__":
    cond = sys.argv[1]
    rs = rows(cond)
    v1 = [r["v1"] for r in rs if r["v1"] is not None and r["D"] == 8]
    print(f"V1 (planted edits labelled as intended, D=8): {sum(v1) / len(v1):.3f} over {len(v1)} firms" if v1 else "V1 n/a")
    miss = Counter()
    for r in rs:
        miss.update(r["v1_misses"])
    print("  missed labels:", dict(miss))
    print("current rule:")
    table(rs, "fmt" if cond == "format" else "D")
    if cond in ("r1", "r2"):
        print(f"remedy {cond.upper()} (same fresh seeds):")
        table(rs, "D", cond)
    if cond == "r3":
        h21(rs)
    if "slide_add_remove" in rs[0]:
        print("slide added/removed edits per firm:", round(sum(r["slide_add_remove"] for r in rs) / len(rs), 3))
    if cond == "main":
        ok = [r for r in rs if r["precision"] is not None]
        rho = spearman([r["D"] for r in ok], [r["precision"] for r in ok])
        rng = random.Random(1)
        boots = sorted(spearman(*zip(*[(r["D"], r["precision"]) for r in rng.choices(ok, k=len(ok))])) for _ in range(2000))
        print(f"H18 Spearman(D, precision) = {rho:.3f} [{boots[50]:.3f}, {boots[1949]:.3f}]")
    false = Counter(p for r in rs for p in r["false"])
    print("false rules (firms):", false.most_common(10))
