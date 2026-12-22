"""Synthetic review history only. No bank, model or private preference labels."""
from itertools import permutations

import pytest

from firm_memory.taste_evidence import compare


QUERY = dict(firm="firm-1", reviewer="r1", task="cim:maturity", deal="new",
             content="target", left="runoff", right="maturity-bars")


def vote(i, **fields):
    return {**QUERY, "source": "human", "deal": f"d{i}", "content": f"c{i}",
            "choice": "A", **fields}


def result(votes, **changes):
    return compare(votes, **{**QUERY, **changes})


def test_choice_tracks_the_treatment_not_its_position():
    swap = dict(left=QUERY["right"], right=QUERY["left"])
    votes = [vote(1), vote(1, **swap, choice="B"), vote(2, **swap, choice="B"), vote(3)]
    assert result(votes)["choice"] == "A"
    assert result(votes)["wins_A"] == 3
    assert result(votes, **swap)["choice"] == "B"
    assert result(votes, **swap)["wins_B"] == 3
    assert result(votes, left="third")["choice"] == "tie"


@pytest.mark.parametrize("field,value", [
    ("firm", "firm-2"), ("reviewer", "r2"), ("task", "credit:maturity"),
    ("source", "model"), ("source", None), ("source", "inferred"),
])
def test_other_scope_never_even_changes_counts(field, value):
    history = [vote(1), vote(2)]
    assert result(history + [vote(3, **{field: value})]) == result(history)
    assert result(history)["choice"] == "tie"


def test_revisions_and_aliases_form_one_group_even_across_treatments():
    votes = [vote(1), vote(2, content="c1", left="other"), vote(2), vote(3)]
    for order in permutations(votes):
        assert result(order)["wins_A"] == 2
        assert result(order, content="c2")["wins_A"] == 1
        assert result(order, deal="d1")["excluded"] == 1


def test_inconsistent_repeats_and_ties_do_not_become_wins():
    votes = [vote(1)] * 100 + [vote(1, choice="B"), vote(2), vote(3), vote(4)]
    assert result(votes)["abstentions"] == 1
    assert result(votes)["wins_A"] == 3
    assert result(votes)["choice"] == "A"
    assert result(votes + [vote(5, choice="tie")])["choice"] == "tie"
    assert result(votes + [vote(5, choice="B")])["choice"] == "tie"
    assert result([vote(1), vote(1, choice="tie")])["wins_A"] == 0
    assert result([])["choice"] == "tie"


@pytest.mark.parametrize("changes", [dict(content=""), dict(deal=None), dict(choice="yes"),
                                     dict(right=QUERY["left"])])
def test_malformed_human_feedback_fails_closed(changes):
    with pytest.raises(ValueError):
        result([vote(1, **changes)])


def test_missing_query_scope_cannot_pool_history():
    with pytest.raises(ValueError):
        result([], firm="../wrong")
    with pytest.raises(ValueError):
        result([], reviewer="")


def test_all_five_group_histories_keep_orientation_and_replication_invariant():
    from itertools import product

    for decisions in product(("A", "B", "tie", "conflict"), repeat=5):
        rows = []
        for i, decision in enumerate(decisions):
            if decision == "conflict":
                rows.extend([vote(i), vote(i, choice="B")])
            else:
                rows.append(vote(i, choice=decision))
        original = result(rows)
        assert original == result(reversed(rows * 2))
        reverse = result(rows, left=QUERY["right"], right=QUERY["left"])
        assert reverse["choice"] == {"A": "B", "B": "A", "tie": "tie"}[original["choice"]]
        # With exactly five groups the threshold requires four or five wins.
        expected = "tie"
        if decisions.count("A") >= 4 and "B" not in decisions:
            expected = "A"
        if decisions.count("B") >= 4 and "A" not in decisions:
            expected = "B"
        assert original["choice"] == expected
