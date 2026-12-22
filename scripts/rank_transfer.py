"""Ablate penalties on verified, mixed shortlists without changing the renderer."""

import argparse
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

from firm_memory.compose import WEIGHTS


def _score(pick, weights):
    terms = pick[3]
    if terms is None:
        raise ValueError("Unmatched pick")
    penalty = sum(w * terms[k] for k, w in weights.items())
    return round(1 - penalty / sum(weights.values()), 4)


def winner(picks, omitted):
    """Earliest pick wins ties at the same four-decimal precision as compose."""
    weights = {k: w for k, w in WEIGHTS.items() if k not in omitted}
    if not weights or set(omitted) - WEIGHTS.keys():
        raise ValueError("Invalid ablation")

    return max(range(len(picks)), key=lambda i: _score(picks[i], weights))


def analyze(rows, omitted):
    seen, families = set(), set()
    stats = Counter()
    for row in rows:
        key = row["content"], row["frame"]
        picks = row["picks"]
        if not row["same"] or key in seen or {bool(p[2]) for p in picks} != {False, True}:
            raise ValueError(f"Expected a unique, reproduced mixed shortlist at {key}")
        seen.add(key)
        families.add(row["family"])
        for pick in picks:
            if _score(pick, WEIGHTS) != pick[1]:
                raise ValueError(f"Unverified score at {key}")
        old = bool(picks[0][2])
        new = bool(picks[winner(picks, omitted)][2])
        stats['original'] += old
        stats['selected'] += new
        stats['gained'] += new and not old
        stats['lost'] += old and not new
    return dict(stats, frames=len(seen), families=len(families))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    rows = [json.loads(line) for path in args.files for line in path.read_text().splitlines()]
    for n in range(3):
        for dropped in combinations(WEIGHTS, n):
            print(json.dumps(dict(omitted=dropped, **analyze(rows, dropped))))
