"""Aggregate judgement files into separate scores with intervals, plus judge/human agreement."""
import json
import math
import random
from collections import defaultdict
from itertools import combinations
from pathlib import Path

CODE = {"better": 1.0, "same": 0.5, "worse": 0.0}


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def pair_outcome(lines: list[dict]) -> str:
    """Both orders must give the same verdict; otherwise (or if one is missing) it is a tie."""
    by_order = {l["order"]: l["result"]["verdict"] for l in lines}
    if set(by_order) >= {"CR", "RC"} and by_order["CR"] == by_order["RC"]:
        return by_order["CR"]
    return "same"


def bootstrap_ci(values: list[float], n: int = 2000, seed: int = 0) -> tuple[float, float]:
    if not values:
        return (math.nan, math.nan)
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(values, k=len(values))) / len(values) for _ in range(n))
    return (means[int(0.025 * n)], means[min(n - 1, int(0.975 * n))])


def _mean(v: list[float]) -> float:
    return sum(v) / len(v) if v else math.nan


def _stat(row: dict, name: str, values: list[float]) -> None:
    row[name] = _mean(values)
    row[name + "_ci"] = bootstrap_ci(values)


def summarise(root: Path) -> list[dict]:
    groups: dict[tuple, dict] = {}
    for rj in sorted((root / "bench" / "runs").glob("*/run.json")):
        meta = json.loads(rj.read_text())
        g = groups.setdefault((meta["model"], meta["pack"]), defaultdict(list) | {"judges": set(), "pending": 0})
        approved = {}
        for t in meta["tasks"]:
            f = root / "bench" / "tasks" / f"{t}.json"
            approved[t] = f.exists() and json.loads(f.read_text()).get("approved", False)
        g["pending"] += sum(not a for a in approved.values())
        lines = _read_jsonl(rj.parent / "judgements.jsonl")
        pairs = defaultdict(list)
        content = defaultdict(list)
        for l in lines:
            g["judges"].add(l["judge"])
            r = l["result"]
            if l["kind"] == "pair":
                pairs[(l["task"], l["judge"])].append(l)
            elif l["kind"] == "ai":
                g["ai_" + l["subject"]].append(r["p_ai"])
            elif l["kind"] == "flaws":
                g["flaws_" + l["subject"]].append(len(r["flaws"]))
            elif l["kind"] == "content" and approved.get(l["task"]) and r["met"]:
                content[l["task"]].append(sum(r["met"]) / len(r["met"]))
        for ls in pairs.values():
            g["outcomes"].append(pair_outcome(ls))
        g["content"] += [_mean(v) for v in content.values()]
    rows = []
    for (model, pack), g in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1] or "")):
        o = g["outcomes"]
        row = {"model": model, "pack": pack, "tasks": len(o), "wins": o.count("better"),
               "ties": o.count("same"), "losses": o.count("worse"), "pending_rubric": g["pending"],
               "self_preference": model in g["judges"]}
        _stat(row, "win_rate", [float(x == "better") for x in o])
        _stat(row, "win_or_tie", [float(x != "worse") for x in o])
        _stat(row, "p_ai_candidate", g["ai_candidate"])
        _stat(row, "p_ai_real", g["ai_real"])
        _stat(row, "content", g["content"])
        _stat(row, "flaws_candidate", g["flaws_candidate"])
        _stat(row, "flaws_real", g["flaws_real"])
        rows.append(row)
    return rows


def agreement(root: Path) -> dict:
    # outcome per (who, run, task), both orders combined as in pair_outcome
    judge, human = defaultdict(list), defaultdict(list)
    for rj in (root / "bench" / "runs").glob("*/run.json"):
        for l in _read_jsonl(rj.parent / "judgements.jsonl"):
            if l["kind"] == "pair":
                judge[(l["judge"], l["run"], l["task"])].append(l)
    for l in _read_jsonl(root / "bench" / "human.jsonl"):
        if l["kind"] == "pair":
            human[(l["rater"], l["run"], l["task"])].append(l)

    def coded(d):
        out = defaultdict(dict)
        for (who, run, task), ls in d.items():
            out[who][(run, task)] = CODE[pair_outcome(ls)]
        return out

    j, h = coded(judge), coded(human)

    def compare(a: dict, b: dict) -> dict:
        shared = a.keys() & b.keys()
        return {"agreement": _mean([1 - abs(a[k] - b[k]) for k in shared]), "n": len(shared)}

    return {
        "judge_vs_human": {f"{jn}|{hn}": compare(j[jn], h[hn]) for jn in sorted(j) for hn in sorted(h)},
        "human_vs_human": {f"{a}|{b}": compare(h[a], h[b]) for a, b in combinations(sorted(h), 2)},
    }


def format_table(rows: list[dict]) -> str:
    def f(row, k):
        v, (lo, hi) = row[k], row[k + "_ci"]
        return "n/a" if math.isnan(v) else f"{v:.2f} [{lo:.2f},{hi:.2f}]"

    cols = ["win_rate", "win_or_tie", "p_ai_candidate", "p_ai_real", "content", "flaws_candidate", "flaws_real"]
    out = ["model | pack | tasks W/T/L | " + " | ".join(cols) + " | pending | note"]
    for r in rows:
        out.append(" | ".join([r["model"], r["pack"] or "nopack", f'{r["tasks"]} {r["wins"]}/{r["ties"]}/{r["losses"]}']
                              + [f(r, c) for c in cols]
                              + [str(r["pending_rubric"]), "self-preference" if r["self_preference"] else ""]))
    return "\n".join(out)
