from firm_memory import space


def _frame(title, sub, panels, notes, source="Source: X."):
    return {"layout": "tables", "title": title, "subtitle": sub, "panels": panels, "footnotes": notes, "source": source}


def _table(title, rows):
    return {"title": title, "kind": "table", "columns": ["Metric", "Low"], "rows": [{"cells": r} for r in rows]}


def test_penalty_is_zero_inside_the_target_and_grows_with_shortfall():
    t = {"fill": 0.8, "cover": 0.5, "band": 0.08}
    assert space.penalty({"fill": 0.9, "cover": 0.6, "band": 0.02, "mid_gaps": 0}, t) == 0
    p = space.penalty({"fill": 0.6, "cover": 0.4, "band": 0.18, "mid_gaps": 2}, t)
    assert abs(p - (0.2 + 0.1 + 0.1 + 0.1)) < 1e-9


def test_relabel_markers_leaves_negative_numbers_alone():
    assert space.relabel("The Company (1)") == "The Company (a)"
    assert space.relabel("(2) Perpetuity growth (5.0%)") == "(b) Perpetuity growth (5.0%)"
    assert space.relabel("(2)") == "(2)"  # a bare negative cell
    assert space.relabel("(5.0%)") == "(5.0%)"


def test_pair_merges_two_short_panel_frames():
    a = _frame("Discounted Cash Flow Analysis", "Series B", [_table("PV", [["Rate (1)", "9.0%"]])],
               ["(1) Mid-year."])
    b = _frame("Precedent Transactions", "Series B", [_table("Deals", [["Deal (1)", "7.5x"], ["Median", "(2)"]])],
               ["(1) LTM.", "Note: n.a."], source="Source: Y.")
    m = space.pair(a, b)
    assert m["title"] == "Discounted Cash Flow Analysis and Precedent Transactions"
    assert m["subtitle"] == "Series B"
    assert [p["title"] for p in m["panels"]] == ["PV", "Deals"]
    assert m["panels"][1]["rows"][0]["cells"][0] == "Deal (a)"
    assert m["panels"][1]["rows"][1]["cells"][1] == "(2)"
    assert m["footnotes"] == ["(1) Mid-year.", "(a) LTM.", "Note: n.a."]
    assert m["source"] == "Source: X.; Y."
    assert a["panels"][0]["rows"][0]["cells"][0] == "Rate (1)"  # inputs untouched


def test_pair_refuses_unpairable_frames():
    a = _frame("A" * 40, "s", [_table("t", [["x", "1"]])], [])
    b = _frame("B" * 40, "s", [_table("u", [["y", "2"]])], [])
    assert space.pair(a, b) is None  # merged title too long
    ff = {"layout": "football_field", "title": "Summary", "subtitle": "s", "groups": []}
    assert space.pair(ff, _frame("B", "s", [], [])) is None
    side = dict(_frame("A", "s", [_table("t", [["x", "1"]])], []), side={"panels": []})
    assert space.pair(side, _frame("B", "s", [_table("u", [["y", "2"]])], [])) is None
    long_sub = _frame("A", "x" * 70, [_table("t", [["x", "1"]])], [])
    assert space.pair(long_sub, _frame("B", "y" * 70, [_table("u", [["y", "2"]])], [])) is None
    many = lambda t: _frame(t, "s", [_table(str(i), [["x", "1"]]) for i in range(3)], [])
    assert space.pair(many("A"), many("B")) is None  # more than MAX_PANELS panels


def test_pair_joins_different_subtitles_and_keeps_equal_sources():
    a = _frame("A", "One", [_table("t", [["x", "1"]])], [])
    b = _frame("B", "Two", [_table("u", [["y", "2"]])], [])
    m = space.pair(a, b)
    assert m["subtitle"] == "One; Two" and m["source"] == "Source: X."


def test_greedy_pairs_left_to_right_and_retries_the_next_slot():
    short = [True, True, True, False, True, True]
    assert space.greedy_pairs(6, lambda i: short[i] and short[i + 1]) == [(0, 1), (4, 5)]
    assert space.greedy_pairs(3, lambda i: i == 1) == [(1, 2)]  # (0, 1) refused, (1, 2) tried next
    assert space.greedy_pairs(1, lambda i: True) == []
