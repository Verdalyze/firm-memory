"""Exploratory replay of derived design caches. Public profiles, synthetic approvals only."""

import json
from collections import Counter, defaultdict
from pathlib import Path

from scripts.design_updates import choose
from scripts.preference_lineage import ancestors, resolve


def transitions(rows):
    ids = {str(i) for i in range(len(rows))}
    last = str(len(rows) - 1)
    others = ids - {last}
    events = [(str(i), 1, str(i), "copy" if str(i) == last else "base", "A") for i in range(len(rows))]
    updated = ("replacement", 2, last, "new", "A")
    withdrawn = ("withdrawn", 2, last, "copy", None)
    changed = [*events, updated]
    # The final item is an explicit oracle for eligible input IDs, independent of resolve().
    yield "unchanged", events, set(), events, set(), ids
    yield "duplicate", events, set(), events * 2, set(), ids
    yield "sibling", events, set(), events, {"new"}, ids
    yield "direct", events, set(), events, {"copy"}, others
    yield "parent", events, set(), events, {"old"}, others
    yield "root", events, set(), events, {"library"}, set()
    yield "restored", events, {"old"}, events, set(), ids
    yield "revised", events, set(), changed, set(), others | {"replacement"}
    yield "withdrawn", events, set(), [*events, withdrawn], set(), others
    yield "conflict", changed, set(), [*changed, withdrawn], set(), others
    yield "blocked", events, set(), changed, {"new"}, others
    yield "joint", events, set(), changed, {"base"}, {"replacement"}


def measure(histories, policy):
    out = defaultdict(Counter)
    for rows in histories:
        data = {str(i): r for i, r in enumerate(rows)}
        face = list(rows[-1]["heading"])
        face[1] += 5
        data["replacement"] = dict(rows[-1], heading=face, source="correction")
        for name, before, denied, after, now, expected in transitions(rows):
            cached = resolve(before, denied, "lineage", True)
            fresh = resolve(after, now, "lineage", True)
            assert fresh == expected, name
            nodes = {node for _, _, _, node, _ in before}
            access_delta = denied ^ now
            ancestry = bool(access_delta & set().union(*(ancestors(n) for n in nodes)))
            revision = set(before) != set(after)
            for mode, rebuild in {
                "reuse": False,
                "direct": bool(nodes & access_delta),
                "ancestry": ancestry,
                "revision": revision,
                "combined": revision or ancestry,
                "replay": True,
            }.items():
                stats = out[mode]
                used = fresh if rebuild else cached
                same = choose([data[k] for k in used], policy) == choose([data[k] for k in expected], policy)
                stats.update(
                    n=1,
                    hits=int(not rebuild),
                    value=int(same),
                    exact=int(used == expected and same),
                    extra=len(used - expected),
                    missing=len(expected - used),
                )
    return out


if __name__ == "__main__":
    groups = defaultdict(list)
    for row in json.loads(Path("corpus/research/design-history/observations.json").read_text()):
        groups[row["series"], row["role"]].append(row)
    histories = [sorted(g, key=lambda e: e["issue"]) for g in groups.values()]
    for policy in ("recent", "confirm", "project"):
        for mode, stats in measure(histories, policy).items():
            print(policy, mode, dict(stats))
