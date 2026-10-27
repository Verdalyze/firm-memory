"""Aggregate judgement files into separate scores with intervals, plus judge/human agreement."""
import html
import json
import math
import random
import re
from collections import defaultdict
from itertools import combinations
from pathlib import Path

CODE = {"better": 1.0, "same": 0.5, "worse": 0.0}


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for x in path.read_text().splitlines():
        try:
            out.append(json.loads(x))
        except ValueError:  # truncated final line from an interrupted append
            continue
    return out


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


def _words(root: Path, run_dir: Path, task: str, subject: str) -> int:
    if subject == "candidate":
        f = run_dir / f"{task}.html"
        if not f.exists():
            return 0
        text = re.sub(r"(?s)<(style|script).*?</\1>", " ", f.read_text())
        return len(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())
    t = root / "bench" / "tasks" / f"{task}.json"
    slide = (root / json.loads(t.read_text()).get("slide", "")).with_suffix(".json") if t.exists() else None
    return len(json.loads(slide.read_text()).get("text", "").split()) if slide and slide.is_file() else 0


def summarise(root: Path) -> list[dict]:
    # one row per (model, pack, judge): judges are never pooled, so each (run, task) counts once
    groups: dict[tuple, dict] = {}
    for rj in sorted((root / "bench" / "runs").glob("*/run.json")):
        meta = json.loads(rj.read_text())
        approved = {}
        for t in meta["tasks"]:
            f = root / "bench" / "tasks" / f"{t}.json"
            approved[t] = f.exists() and json.loads(f.read_text()).get("approved", False)
        pending = sum(not a for a in approved.values())
        pairs = defaultdict(list)
        content = defaultdict(list)
        seen = set()
        for l in _read_jsonl(rj.parent / "judgements.jsonl"):
            key = (meta["model"], meta["pack"], l["judge"], meta.get("perturbation"))  # controls never pool
            if key not in groups:
                groups[key] = defaultdict(list) | {"pending": 0}
            g = groups[key]
            if key not in seen:
                seen.add(key)
                g["pending"] += pending
            r = l["result"]
            if l["kind"] == "pair":
                pairs[(key, l["task"])].append(l)
            elif l["kind"] == "ai":
                g["ai_" + l["subject"]].append(r["p_ai"])
            elif l["kind"] == "flaws":
                g["flaws_" + l["subject"]].append(len(r["flaws"]))
                w = _words(root, rj.parent, l["task"], l["subject"])
                if w:  # flaws track density (docs/research): also report them per 100 words
                    g["flaws_per100_" + l["subject"]].append(100 * len(r["flaws"]) / w)
            elif l["kind"] == "content" and approved.get(l["task"]) and r["met"]:
                content[(key, l["task"])].append(sum(r["met"]) / len(r["met"]))
        for (key, _), ls in pairs.items():
            if {x["order"] for x in ls} >= {"CR", "RC"}:  # one order alone is not a tie
                groups[key]["outcomes"].append(pair_outcome(ls))
        for (key, _), v in content.items():
            groups[key]["content"].append(_mean(v))
    rows = []
    for (model, pack, judge, variant), g in sorted(groups.items(), key=lambda kv: tuple(x or "" for x in kv[0])):
        o = g["outcomes"]
        row = {"model": model, "pack": pack, "judge": judge, "variant": variant, "tasks": len(o), "wins": o.count("better"),
               "ties": o.count("same"), "losses": o.count("worse"), "pending_rubric": g["pending"],
               "self_preference": judge == model}
        _stat(row, "win_rate", [float(x == "better") for x in o])
        _stat(row, "win_or_tie", [float(x != "worse") for x in o])
        _stat(row, "p_ai_candidate", g["ai_candidate"])
        _stat(row, "p_ai_real", g["ai_real"])
        _stat(row, "content", g["content"])
        _stat(row, "flaws_candidate", g["flaws_candidate"])
        _stat(row, "flaws_real", g["flaws_real"])
        _stat(row, "flaws_per100_candidate", g["flaws_per100_candidate"])
        _stat(row, "flaws_per100_real", g["flaws_per100_real"])
        rows.append(row)
    return rows


def human_lines(root: Path) -> list[dict]:
    """human.jsonl without double answers: only the LAST line per (rater, run, task, kind, order/subject) counts."""
    last = {}
    for l in _read_jsonl(Path(root) / "bench" / "human.jsonl"):
        last[(l["rater"], l["run"], l["task"], l["kind"], l.get("order") or l.get("subject"))] = l
    return list(last.values())


def agreement(root: Path) -> dict:
    judge, human = defaultdict(list), defaultdict(list)
    for rj in (root / "bench" / "runs").glob("*/run.json"):
        for l in _read_jsonl(rj.parent / "judgements.jsonl"):
            if l["kind"] == "pair":
                judge[(l["judge"], l["run"], l["task"])].append(l)
    for l in human_lines(root):
        if l["kind"] == "pair":
            human[(l["rater"], l["run"], l["task"])].append(l)

    def coded(d, single_ok):
        out = defaultdict(dict)
        for (who, run, task), ls in d.items():
            if len(ls) == 1 and single_ok:  # a human sees each task once, in one order
                out[who][(run, task)] = CODE[ls[0]["result"]["verdict"]]
            elif {x["order"] for x in ls} >= {"CR", "RC"}:
                out[who][(run, task)] = CODE[pair_outcome(ls)]
        return out

    j, h = coded(judge, False), coded(human, True)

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

    cols = ["win_rate", "win_or_tie", "p_ai_candidate", "p_ai_real", "content", "flaws_candidate", "flaws_real",
            "flaws_per100_candidate", "flaws_per100_real"]
    out = ["model | pack | variant | judge | tasks W/T/L | " + " | ".join(cols) + " | pending | note"]
    for r in rows:
        out.append(" | ".join([r["model"], r["pack"] or "nopack", r.get("variant") or "-", r["judge"],
                               f'{r["tasks"]} {r["wins"]}/{r["ties"]}/{r["losses"]}']
                              + [f(r, c) for c in cols]
                              + [str(r["pending_rubric"]), "self-preference" if r["self_preference"] else ""]))
    return "\n".join(out)
