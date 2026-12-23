import math
from collections import Counter

import pytest

from scripts.design_roles import anchors, bm25, propose, ranks, words


def test_lexical_match_respects_term_boundaries_length_and_fiscal_mask():
    assert words("2026 3Q €9 7.0 Net Margin Margin / ÄnderUNG") == Counter(net=1, margin=2, änderung=1)
    corpus = {2: words("margin margin net"), 3: words("profit and loss")}
    result = bm25(words("margin margin margin"), corpus)
    assert math.isclose(result[2], math.log(2)*2*2.2/(2+1.2))
    assert result[3] == 0
    assert ranks({2: 4, 3: 2, 4: 2, 5: 0}) == {2: 1, 3: 2.5, 4: 2.5, 5: 4}
    assert ranks({3: 0, 4: 0}) == {}


def test_answer_keys_cannot_enter_trusted_example_file():
    rows = [dict(sha256=q, publisher="P", series="D", issue=q) for q in ["2024Q4", "2025Q3", "2026Q1"]]
    assert anchors(rows, {"2025Q3": 7, "2024Q4": 2}) == {("P", "D"): ("2025Q3", 7)}
    for bad in ({"2026Q1": 2}, {"2024Q4": 0}, {"other": 8}, {"2024Q4": True}, {"2024Q4": 1}):
        with pytest.raises(ValueError):
            anchors(rows, bad)


def test_shifted_exhibit_and_distractor_cannot_be_inferred_from_page_position():
    text = {2: words("Operating earnings margin bridge"), 3: words("Cash flow"),
            4: words("net debt earnings"), 5: words("Reported earnings domestic")}
    layout = {2: {"b": 1}, 3: {"d": 1}, 4: {"c": 1}, 5: {"a": 1}}
    old = (2, words("reported domestic earnings"), {"a": 1})
    result = propose(words("domestic profit"), text, layout, old)
    assert result["position"]["pages"] == [2]
    for arm in ("trusted", "edge", "two", "three", "review"):
        assert result[arm]["pages"][0] == 5
    swapped = dict(layout)
    swapped[2], swapped[5] = swapped[5], swapped[2]
    conflict = propose(words("domestic profit"), text, swapped, old)
    assert not conflict["review"]["pages"]


def test_missing_history_no_automatic_promotion_and_exact_ties_are_visible():
    text = {4: words("income"), 3: words("income"), 2: words("debt")}
    result = propose(words("income"), text, {}, None)
    assert result["task"] == {"pages": [3, 4, 2], "tie": True}
    assert all(not result[arm]["pages"] for arm in result if arm != "task")
    sparse = propose(words("unmatched"), text, {}, (9, words("alien"), {}))
    assert all(not a["pages"] for a in sparse.values())
