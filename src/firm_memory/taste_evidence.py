"""Advisory preferences for two named, already valid exhibit treatments."""

from collections import Counter, defaultdict

from .firm_store import validate_firm


def _ids(*values):
    if any(not isinstance(v, str) or not v or v.strip() != v or not v.isprintable() for v in values):
        raise ValueError("Expected nonempty canonical identifiers")


def compare(votes, *, firm, reviewer, task, deal, content, left, right):
    """Return A (left), B (right), or tie with independent evidence counts.

    Votes carry the query fields plus source='human' and choice=A/B/tie.
    The trusted caller supplies transaction family and near-duplicate content
    group IDs, including for the new exhibit. Do not use revision file names.
    """
    _ids(firm, reviewer, task, deal, content, left, right)
    validate_firm(firm)
    if left == right:
        raise ValueError("Use distinct treatment IDs")

    links = defaultdict(set)
    choices = defaultdict(set)
    for v in votes:
        if (v.get("firm"), v.get("reviewer"), v.get("task"), v.get("source")) != (
                firm, reviewer, task, "human"):
            continue
        d, c = v.get("deal"), v.get("content")
        a, b, choice = v.get("left"), v.get("right"), v.get("choice")
        _ids(d, c, a, b)
        if a == b or choice not in ("A", "B", "tie"):
            raise ValueError("Invalid pairwise feedback")

        # Even a different treatment pair can link revisions across aliases.
        links[("deal", d)].add(("content", c))
        links[("content", c)].add(("deal", d))
        if {a, b} == {left, right}:
            choices[d].add({"A": a, "B": b, "tie": None}[choice])

    counts = Counter()
    while links:
        pending = [next(iter(links))]
        decisions = set()
        held_out = False
        while pending:
            node = pending.pop()
            if node not in links:
                continue
            pending.extend(links.pop(node))
            held_out |= node in (("deal", deal), ("content", content))
            if node[0] == "deal":
                decisions.update(choices[node[1]])
        if not decisions:
            continue
        if held_out:
            counts["excluded"] += 1
        elif decisions == {left}:
            counts["wins_A"] += 1
        elif decisions == {right}:
            counts["wins_B"] += 1
        else:
            counts["abstentions"] += 1

    a, b, ties = counts["wins_A"], counts["wins_B"], counts["abstentions"]
    choice = "tie"
    if a and b:
        reason = "conflicting_groups"
    elif a + b < 3:
        reason = "insufficient_groups"
    elif a + b < 3 * ties:
        reason = "too_many_abstentions"
    else:
        choice = "A" if a else "B"
        reason = "repeated_preference"
    return dict(choice=choice, reason=reason, wins_A=a, wins_B=b,
                abstentions=ties, excluded=counts["excluded"])
