from scripts.design_history import recall, similarity


def event(issue, role="capital", family="fixed", cells=(1, 2), face="Arial"):
    return {
        "issue": issue,
        "series": family,
        "role": role,
        "cells": cells,
        "heading": (face, 20, "010203"),
        "body": (face, 9),
        "source": str(issue) + role,
    }


def test_history_excludes_future_other_series_and_wrong_role():
    old = event(1)
    memory = [old, event(2, "debt"), event(3, family="other"), event(4)]
    assert recall(memory, "fixed", "capital", 4, True, True) == old
    assert recall(memory, "fixed", "missing", 4, True, True) is None
    assert recall(memory, "fixed", "capital", 1, True, True) is None


def test_replay_can_restore_previous_state_and_deduplicate():
    old = event(1)
    new = event(2, cells=(4, 5))
    assert recall([old] * 20 + [new], "fixed", "capital", 3, True, True) == new
    assert recall([old, new], "fixed", "capital", 2, True, True) == old
    assert recall([old] * 20 + [new], "fixed", "capital", 3, True, False) == new
    assert similarity(old, new) == 0


def test_agent_brief_preserves_conflict_and_attribution_without_leaking_text():
    from scripts.design_history import brief

    old = dict(event(1), page=3, origin=[12, 30], canvas=[720, 540])
    new = dict(old, source="second", issue=2, heading=("Light", 20, "FFFFFF"), text="private")
    packet = brief([old, new, new], "fixed", "capital", 3)
    assert packet["current"]["source"] == "second"
    assert packet["previous"]["source"] == old["source"]
    assert packet["changed"] == ["heading"]
    assert "private" not in str(packet)
    assert brief([old, new], "fixed", "missing", 3) is None
