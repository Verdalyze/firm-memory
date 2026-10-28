"""Paired statistics over benchmark runs, so every claim in docs/research/ is reproducible."""
import html
import json
import math
import random
import re
from collections import defaultdict
from pathlib import Path

PAIR = {"better": 1, "same": 0, "worse": -1}


def per_task(root: Path, run: str, judge: str = "opus") -> dict[str, dict]:
    """One row per task: pair (+1 candidate wins, 0 tie, -1 loses), consistency, p_ai, content, flaws."""
    lines = [json.loads(l) for l in (Path(root) / "bench/runs" / run / "judgements.jsonl").read_text().splitlines() if l]
    by = defaultdict(lambda: defaultdict(list))
    for l in lines:
        if l["judge"] == judge:
            by[l["task"]][l["kind"]].append(l)
    out = {}
    for task, k in by.items():
        orders = {l["order"]: l["result"]["verdict"] for l in k["pair"]}
        row = {}
        if {"CR", "RC"} <= set(orders):
            row["consistent"] = orders["CR"] == orders["RC"]
            row["pair"] = PAIR[orders["CR"]] if row["consistent"] else 0
        for kind, field in (("ai", "p_ai"), ("flaws", "flaws")):
            for l in k[kind]:
                v = l["result"][field]
                row[f"{kind}_{l['subject']}"] = len(v) if kind == "flaws" else float(v)
        for l in k["content"]:
            met = l["result"]["met"]
            row["content"] = sum(met) / len(met) if met else math.nan
        html_file = Path(root) / "bench/runs" / run / f"{task}.html"
        if "flaws_candidate" in row and html_file.exists():  # flaws track density (H3): also per 100 words
            text = re.sub(r"(?s)<(style|script).*?</\1>", " ", html_file.read_text())
            words = len(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())
            if words:
                row["flaws_per100"] = 100 * row["flaws_candidate"] / words
        out[task] = row
    return out


def bootstrap(values: list[float], n: int = 5000, seed: int = 0) -> tuple[float, float]:
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(values, k=len(values))) / len(values) for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n) - 1]


def sign_test(diffs: list[float]) -> float:
    """Exact two-sided sign test; zero differences are dropped."""
    pos, neg = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
    n, k = pos + neg, min(pos, neg)
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def paired(a: dict, b: dict, metric: str) -> dict:
    """b minus a over tasks both runs have; mean, 95% bootstrap CI, sign-test p."""
    d = [b[t][metric] - a[t][metric] for t in sorted(set(a) & set(b))
         if metric in a[t] and metric in b[t] and not math.isnan(a[t][metric] - b[t][metric])]
    if not d:
        return {"n": 0}
    lo, hi = bootstrap(d)
    return {"n": len(d), "mean_diff": sum(d) / len(d), "ci": [lo, hi], "p_sign": sign_test(d),
            "up": sum(x > 0 for x in d), "down": sum(x < 0 for x in d)}


def auc(pos: list[float], neg: list[float]) -> float:
    """P(score of a positive > score of a negative), ties count half."""
    if not pos or not neg:
        return math.nan
    return sum((p > q) + 0.5 * (p == q) for p in pos for q in neg) / (len(pos) * len(neg))


def judge_checks(rows: dict) -> dict:
    """Reliability of the model judge on one run."""
    cons = [r["consistent"] for r in rows.values() if "consistent" in r]
    cand = [r["ai_candidate"] for r in rows.values() if "ai_candidate" in r]
    real = [r["ai_real"] for r in rows.values() if "ai_real" in r]
    return {"tasks": len(rows), "position_consistency": sum(cons) / len(cons) if cons else math.nan,
            "p_ai_auc": auc(cand, real)}


def _ranks(v: list[float]) -> list[float]:
    order = sorted(range(len(v)), key=v.__getitem__)
    r = [0.0] * len(v)
    i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x: list[float], y: list[float]) -> float:
    """Spearman rank correlation (Pearson on average ranks)."""
    rx, ry = _ranks(x), _ranks(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sx, sy = math.sqrt(sum((a - mx) ** 2 for a in rx)), math.sqrt(sum((b - my) ** 2 for b in ry))
    return cov / (sx * sy) if sx and sy else math.nan


def power(diffs: list[float], n: int, alpha: float = 0.05, sims: int = 2000, seed: int = 0) -> float:
    """Share of n-task resamples of the observed per-task differences where the sign test rejects at alpha."""
    rng = random.Random(seed)
    return sum(sign_test(rng.choices(diffs, k=n)) < alpha for _ in range(sims)) / sims


def hier_paired(a_runs: list[dict], b_runs: list[dict], metric: str, n: int = 4000, seed: int = 0,
                clusters: dict | None = None) -> dict:
    """Effect of B over A with several runs per condition: per task, mean over runs. The CI resamples runs
    (once per replicate: a run's noise hits every task together) and tasks, so run noise widens it (docs/research, H1).
    With clusters ({task: deal}) it resamples deals, then tasks within each drawn deal (Addendum K)."""
    tasks = sorted(set.intersection(*({t for t, r in run.items() if metric in r} for run in a_runs + b_runs)))
    va = {t: [run[t][metric] for run in a_runs] for t in tasks}
    vb = {t: [run[t][metric] for run in b_runs] for t in tasks}
    mean = lambda v: sum(v) / len(v)
    point = mean([mean(vb[t]) - mean(va[t]) for t in tasks]) if tasks else math.nan
    by_deal: dict = {}
    for t in tasks:
        by_deal.setdefault((clusters or {}).get(t, t), []).append(t)
    deals = sorted(by_deal)
    rng, stats = random.Random(seed), []
    for _ in range(n if tasks else 0):
        ra, rb = rng.choices(range(len(a_runs)), k=len(a_runs)), rng.choices(range(len(b_runs)), k=len(b_runs))
        if clusters:
            ts = [t for d in rng.choices(deals, k=len(deals)) for t in rng.choices(by_deal[d], k=len(by_deal[d]))]
        else:
            ts = rng.choices(tasks, k=len(tasks))
        stats.append(mean([mean([vb[t][i] for i in rb]) - mean([va[t][i] for i in ra]) for t in ts]))
    stats.sort()
    ci = (stats[int(0.025 * n)], stats[int(0.975 * n) - 1]) if stats else (math.nan, math.nan)
    return {"n": len(tasks), "mean_diff": point, "ci": ci, **({"deals": len(deals)} if clusters else {})}


def real_met(root: Path) -> dict[str, list[bool]]:
    """Rubric items each real slide meets (scripts/real_content.py, docs/research H8); last line per task wins."""
    f = Path(root) / "bench/real-content.jsonl"
    return {d["task"]: d["result"]["met"] for d in map(json.loads, f.read_text().splitlines())} if f.exists() else {}


def calibrated(rows: dict, root: Path, run: str, real: dict[str, list[bool]], judge: str = "opus") -> dict:
    """Add content_cal: share of the rubric items the real slide meets that the candidate also meets (H8)."""
    for l in map(json.loads, (Path(root) / "bench/runs" / run / "judgements.jsonl").read_text().splitlines()):
        ref = real.get(l["task"])
        if l["kind"] == "content" and l["judge"] == judge and ref and any(ref) and len(ref) == len(l["result"]["met"]):
            hits = [c for c, r in zip(l["result"]["met"], ref) if r]
            rows.setdefault(l["task"], {})["content_cal"] = sum(hits) / len(hits)
    return rows


def mean_rows(*passes: dict) -> dict:
    """Average several judge passes of the same run, per task and metric (docs/research H7: average >= 2 passes)."""
    out = {}
    for t in set().union(*passes):
        vals = defaultdict(list)
        for p in passes:
            for k, v in p.get(t, {}).items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    vals[k].append(v)
        out[t] = {k: sum(v) / len(v) for k, v in vals.items()}
    return out
