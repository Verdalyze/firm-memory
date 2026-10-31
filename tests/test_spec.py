import json

import pytest

from firm_memory.spec import check, evaluate, make_spec, numbers_in

FACTS = "The Per Share Price of $9.00 is a premium of 83% to the unaffected price. 198,189,010 fully diluted shares. DCF range $8.64 to $10.30; WACC 12.2% to 13.5%; 16 transactions since 2004."


def _spec(**over):
    s = {"spec": 1, "deck": {"company": "Acme", "firm": "Kestrel Lane Advisory", "date": "August 2025"},
         "slides": [{"layout": "football_field", "title": "Summary of valuation analyses", "subtitle": "Per share ($)",
                     "axis": {"min": 3, "max": 11, "step": 1},
                     "lines": [{"label": "Offer price", "value": "9.00", "emphasis": True}],
                     "groups": [{"name": "Methodologies", "rows": [
                         {"label": "Discounted cash flow", "basis": "12.2%–13.5% WACC", "low": "8.64", "high": "10.30"}]}],
                     "footnotes": ["Since 2004, 16 transactions."], "source": "Proxy statement."}],
         "receipts": []}
    s.update(over)
    return s


def test_numbers_in_ignores_plain_small_integers_and_years_but_keeps_money_percent_multiples():
    assert numbers_in("Since 2004, 16 deals; $9.00, 83%, 10.25x, 1,784 and (0.8x)") == [9.0, 83.0, 10.25, 1784.0, 0.8]


def test_a_spec_built_only_from_the_facts_passes():
    assert check(_spec(), FACTS) == []


def test_an_invented_number_is_rejected():
    s = _spec()
    s["slides"][0]["groups"][0]["rows"][0]["high"] = "10.90"
    assert any("10.90" in p for p in check(s, FACTS))


def test_a_derived_number_needs_a_receipt_that_recomputes_it_from_facts():
    s = _spec()
    s["slides"][0]["footnotes"].append("Equity value of $1,784 million.")
    assert any("1,784" in p for p in check(s, FACTS))
    s["receipts"] = [{"value": "1,784", "formula": "9.00 * 198.18901", "note": "equity value, $m"}]
    assert any("198.18901" in p for p in check(s, FACTS))  # formula inputs must come from the facts too
    s["receipts"] = [{"value": "1,784", "formula": "9.00 * 198189010 / 1000000", "note": "equity value, $m"}]
    assert check(s, FACTS) == []
    s["receipts"] = [{"value": "1,784", "formula": "9.00 * 198189010 / 100000", "note": "wrong scale"}]
    assert any("does not match" in p for p in check(s, FACTS))


def test_formulas_are_arithmetic_only():
    assert evaluate("(8.64 + 10.30) / 2") == pytest.approx(9.47)
    for bad in ("__import__('os')", "2 ** 10", "abs(-1)", "x + 1"):
        with pytest.raises(ValueError):
            evaluate(bad)


def test_bans_and_layout_rules():
    s = _spec()
    s["slides"][0]["title"] = "Key takeaways: " + "x" * 100
    s["slides"].append({"layout": "tables", "title": "T 🚀", "panels": [{"kind": "table", "title": "p", "columns": ["a"], "rows": []}] * 4})
    s["slides"].append({"layout": "pie", "title": "P"})
    probs = " | ".join(check(s, FACTS))
    for needle in ("90 characters", "takeaway", "emoji", "panels", "layout 'pie'"):
        assert needle in probs


def test_make_spec_repairs_once_then_gives_up():
    replies = iter([json.dumps(_spec(receipts=[{"value": "5", "formula": "nope"}])), json.dumps(_spec())])
    asked = []
    spec, problems = make_spec({"company": "Acme", "slide_type": "football field", "audience": "board", "facts": FACTS},
                               None, lambda p, cwd=None: asked.append(p) or next(replies))
    assert problems == [] and len(asked) == 2 and "nope" in asked[1]
    bad = json.dumps(_spec(receipts=[{"value": "5", "formula": "nope"}]))
    spec, problems = make_spec({"company": "Acme", "slide_type": "x", "audience": "board", "facts": FACTS}, None,
                               lambda p, cwd=None: bad)
    assert problems
