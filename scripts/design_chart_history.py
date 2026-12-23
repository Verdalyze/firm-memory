"""V11. Compare earlier complete panel arrangements with no access to the target content."""

import itertools
import math
import random
from collections import Counter
from statistics import fmean

from scripts.design_vintage import _quarter


def _area(box):
    x, y, end, bottom = box
    if not (0 <= x < end <= 1 and 0 <= y < bottom <= 1):
        raise ValueError("expected a nonempty normalized rectangle")
    return (end - x) * (bottom - y)


def iou(a, b):
    w = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    return w*h / (_area(a) + _area(b) - w*h)


def similarity(a, b):
    from scipy.optimize import linear_sum_assignment

    if not a or not b:
        return 0.
    weights = [[iou(x, y) for y in b] for x in a]
    ii, jj = linear_sum_assignment(weights, maximize=True)
    return 100 * math.fsum(weights[i][j] for i, j in zip(ii, jj, strict=True)) / max(len(a), len(b))


def masks(rows, series, target):
    q = _quarter(target)
    history = sorted((r for r in rows if r["series"] == series and _quarter(r["issue"]) < q),
                     key=lambda r: r["issue"])
    if any(n != 1 for n in Counter(r["issue"] for r in history).values()):
        raise ValueError("duplicate historical issue")
    past = [r for r in history if r["status"] == "single" and r["boxes"]]
    same = [r for r in past if tuple(map(round, r["canvas"])) == tuple(map(round, past[-1]["canvas"]))]
    return {"all": past, "old": [r for r in past if _quarter(r["issue"]) < q - 4],
            "two": [r for r in past if _quarter(r["issue"]) >= q - 2],
            "four": [r for r in past if _quarter(r["issue"]) >= q - 4],
            "latest": past[-1:], "canvas": same,
            "canvas_four": [r for r in same if _quarter(r["issue"]) >= q - 4]}


def choose(rows):
    if not rows:
        return None
    scores = [fmean(similarity(r["boxes"], t["boxes"]) for t in rows) for r in rows]
    win = max(scores)
    return max((r for r, score in zip(rows, scores, strict=True) if win - score <= 1e-9),
               key=lambda r: r["issue"])


def recommend(history, series, target, seed=20261223):
    pools = masks(history, series, target)
    choices = {key: choose(v) for key, v in pools.items()}
    k = len(pools["four"])
    past = pools["all"]
    if not k:
        picks = []
    elif math.comb(len(past), k) <= 100:
        picks = [choose(g) for g in itertools.combinations(past, k)]
    else:
        rng = random.Random(seed)
        picks = [choose(rng.sample(past, k)) for _ in range(100)]
    return {key: ([item] if item else []) for key, item in choices.items()} | {"random_four": picks}


def score(picks, target):
    eligible = target["status"] == "single" and bool(target["boxes"])
    return {name: {"prior": dict(Counter(p["issue"] for p in use)),
                   "coverage": bool(use),
                   "unsupported": bool(use) and not eligible,
                   "score": fmean(similarity(p["boxes"], target["boxes"]) for p in use)
                            if use and eligible else 0.}
            for name, use in picks.items()}


def replay(rows):
    for r in sorted(rows, key=lambda x: (x["series"], x["issue"])):
        if _quarter(r["issue"]) >= _quarter("2025Q1"):
            picks = recommend(rows, r["series"], r["issue"])
            yield {"series": r["series"], "issue": r["issue"], "sha256": r["sha256"],
                   "status": r["status"], "page": r["page"], "arms": score(picks, r)}


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path, help="one reviewed observation per issue, as JSON lines")
    args = parser.parse_args()
    data = [json.loads(line) for line in args.records.read_text().splitlines()]
    if len({(r["series"], r["issue"]) for r in data}) != len(data):
        parser.error("duplicate issue")
    if len({r["sha256"] for r in data}) != len(data):
        parser.error("repeated source")
    for prediction in replay(data):
        print(json.dumps(prediction, sort_keys=True))
