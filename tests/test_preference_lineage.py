from scripts.preference_lineage import CASES, evaluate, resolve


def test_upstream_loss_keeps_clean_siblings():
    events, denied, expected, choice = CASES["shared"]
    assert resolve(events, denied, "lineage", True) == expected
    assert evaluate(events, expected) == choice == "A"


def test_replacement_must_not_resurrect_old_vote():
    events, denied, expected, choice = CASES["blocked_replacement"]
    assert resolve(events[::-1], denied, "lineage", True) == expected
    assert evaluate(events, expected) == choice == "tie"


def test_a_missing_or_cyclic_parent_is_unknown():
    for ref in ("missing", "cycle"):
        assert resolve([("v", 1, "a", ref, "A")], set(), "lineage", True) == set()


def test_all_intended_views_and_decisions():
    for events, denied, expected, choice in CASES.values():
        assert resolve(events, denied, "lineage", True) == expected
        assert evaluate(events, expected) == choice


def test_same_revision_approval_and_withdrawal_never_break_tie_by_input_order():
    events, denied, _, _ = CASES["intact"]
    disputed = events + [("a-alt", 1, "a", "base", None)]
    for history in [disputed, disputed[::-1]]:
        assert resolve(history, denied, "lineage", True) == set("bc")
    assert resolve(events * 2, denied, "lineage", True) == set("abc")
