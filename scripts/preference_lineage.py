"""Synthetic advisory replay. Event IDs and approvals are trusted inputs, never client records."""

from firm_memory.taste_evidence import compare

QUERY = {
    "firm": "lab",
    "reviewer": "lead",
    "task": "heading",
    "deal": "new",
    "content": "target",
    "left": "light",
    "right": "bold",
}
# These links describe required dependencies, distinct from duplicate deal/content links.
PARENTS = {
    "library": (),
    "old": ("library",),
    "new": ("library",),
    "base": ("library",),
    "copy": ("old",),
    "blend": ("base", "copy"),
    "cycle": ("loop",),
    "loop": ("cycle",),
}
CLEAN = [(name, 1, name, "base", "A") for name in "abc"]
SHARED = CLEAN + [("d", 1, "d", "copy", "B"), ("e", 1, "e", "blend", "B")]
CHANGED = CLEAN + [(name + "2", 2, name, "new", "B") for name in "abc"]
# Explicit event IDs and choices, independent of the policy implementations.
CASES = {
    "intact": (CLEAN, set(), set("abc"), "A"),
    "conflicting": (SHARED, set(), set("abcde"), "tie"),
    "shared": (SHARED, {"old"}, set("abc"), "A"),
    "one_child": (SHARED, {"copy"}, set("abc"), "A"),
    "root": (SHARED, {"library"}, set(), "tie"),
    "switch": (CHANGED, set(), {"a2", "b2", "c2"}, "B"),
    "partial": (CHANGED[:4], set(), {"a2", "b", "c"}, "tie"),
    "withdrawal": (CLEAN + [("a2", 2, "a", "base", None)], set(), set("bc"), "tie"),
    "blocked_replacement": (CHANGED, {"new"}, set(), "tie"),
    "withdraw_shared": (SHARED + [("a2", 2, "a", "base", None)], {"old"}, set("bc"), "tie"),
    "broken": (CLEAN + [("b2", 2, "b", "missing", "B")], set(), set("ac"), "tie"),
    "cycle": (CLEAN + [("c2", 2, "c", "cycle", "B")], set(), set("ab"), "tie"),
}


def ancestors(node, seen=frozenset()):
    if node in seen or node not in PARENTS:
        raise ValueError("Unresolved required input")
    result = {node}
    for p in PARENTS[node]:
        result.update(ancestors(p, seen | {node}))
    return result


def resolve(events, denied, scope, current):
    latest = {}
    for _, version, key, _, _ in events:
        latest[key] = max(version, latest.get(key, 0))
    heads = {key: set() for key in latest}
    for row in events:
        if row[1] == latest[row[2]]:
            heads[row[2]].add(row)
    accepted = set()
    for event, version, key, node, choice in events:
        if choice is None or current and (version != latest[key] or len(heads[key]) != 1):
            continue
        if scope == "direct" and node in denied:
            continue
        if scope in ("lineage", "branch"):
            try:
                deps = ancestors(node)
                if deps & denied or (scope == "branch" and any(deps & ancestors(d) for d in denied)):
                    continue
            except ValueError:
                continue
        accepted.add(event)
    return accepted


def evaluate(events, accepted):
    votes = [
        {**QUERY, "deal": key, "content": key, "choice": choice, "source": "human"}
        for event, _, key, _, choice in events
        if event in accepted
    ]
    return compare(votes, **QUERY)["choice"]


if __name__ == "__main__":
    for scope in ("none", "direct", "branch", "lineage"):
        for current in (False, True):
            exact = decisions = excess = lost = 0
            for events, denied, expected, choice in CASES.values():
                ids = resolve(events, denied, scope, current)
                exact += ids == expected
                decisions += evaluate(events, ids) == choice
                excess += len(ids - expected)
                lost += len(expected - ids)
            print(scope, current, exact, decisions, excess, lost)
