"""Exploratory edition replay on public observations only. No writeback."""

import itertools
import json
from collections import Counter, defaultdict
from pathlib import Path

FIELDS = ("canvas", "heading", "body", "origin")
POLICIES = ("sticky", "recent", "confirm", "hybrid", "project")


def profile(row):
    return {f: row[f] for f in FIELDS}


def choose(rows, policy):
    """One series and role, sorted by effective issue rather than receipt order."""
    if policy not in POLICIES:
        raise ValueError(policy)
    issues = {}
    sources = {}
    history = []
    for row in sorted(rows, key=lambda e: e["issue"]):
        event = profile(row)
        fresh = row["issue"] not in issues and row["source"] not in sources
        if issues.setdefault(row["issue"], event) != event:
            raise ValueError("conflicting observations in one edition")
        if sources.setdefault(row["source"], event) != event:
            raise ValueError("conflicting observations in one file")
        if fresh:
            history.append(event)
    if not history:
        return None
    if policy == "recent":
        return history[-1]
    current = history[0].copy()
    if policy == "sticky":
        return current
    for prev, event in itertools.pairwise(history):
        if policy == "hybrid" and event["canvas"] != prev["canvas"]:
            current = event.copy()
            continue
        for f in FIELDS:
            if event[f] == prev[f] or (policy == "hybrid" and f == "heading"):
                current[f] = event[f]
    if policy == "project":
        return max(reversed(history), key=lambda e: sum(e[f] == current[f] for f in FIELDS))
    return current


def replay(rows):
    groups = defaultdict(list)
    for e in rows:
        groups[e["series"], e["role"]].append(e)
    scores = defaultdict(Counter)
    for (series, _), events in groups.items():
        events.sort(key=lambda e: e["issue"])
        for i, target in enumerate(events[1:], 1):
            past = events[:i]
            observed = [profile(e) for e in past]
            for policy in POLICIES:
                stats = scores[series, policy]
                memory = choose(past, policy)
                assert memory == choose([*reversed(past), *([past[-1]] * 20)], policy)
                stats["n"] += 1
                stats["joint"] += memory == profile(target)
                stats["unseen"] += memory not in observed
                for f in FIELDS:
                    stats[f] += memory[f] == target[f]
                if i < 2:
                    continue
                for f in ("heading", "origin"):
                    fault = dict(past[-1])
                    fault[f] = fault[f].copy()
                    fault[f][1] += 5
                    contaminated = choose([*past[:-1], fault], policy)
                    stats[f + "_accepted"] += contaminated[f] == fault[f]
                    stats["faults"] += 1
    return scores


if __name__ == "__main__":
    observations = json.loads(Path("corpus/research/design-history/observations.json").read_text())
    for key, counts in replay(observations).items():
        print(
            *key,
            *[
                counts[k]
                for k in ("n", "joint", *FIELDS, "unseen", "faults", "heading_accepted", "origin_accepted")
            ],
        )
