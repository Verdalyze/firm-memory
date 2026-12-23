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


def _tables(n, version):
    panel = {"title": "", "kind": "table", "columns": ["A", "B"], "rows": [{"cells": ["DCF", "$9.00"]}]}
    return {"spec": version, "slides": [{"layout": "tables", "title": "T", "panels": [dict(panel) for _ in range(n)]}],
            "receipts": []}


def test_v1_still_rejects_a_fourth_panel_and_v2_allows_up_to_six():
    assert any("more than 3 panels" in p for p in check(_tables(4, 1), FACTS))
    rowed = lambda n: {**_tables(n, 2), "slides": [{"layout": "tables", "title": "T", "panels": [
        dict(p, row=1 + i // 3) for i, p in enumerate(_tables(n, 2)["slides"][0]["panels"])]}]}
    assert check(rowed(4), FACTS) == []
    assert check(rowed(6), FACTS) == []
    assert any("more than 6 panels" in p for p in check(_tables(7, 2), FACTS))


def test_v2_grid_and_strip_numbers_need_receipts_like_any_other():
    s = _spec(spec=2)
    s["slides"][0]["strip"] = {"header": "Share price", "values": ["9"], "rows": [{"label": "Premium", "cells": ["84%"]}]}
    assert any("84%" in p for p in check(s, FACTS))
    s["slides"][0]["strip"]["rows"][0]["cells"] = ["83%"]
    assert check(s, FACTS) == []


def _grid(cells, cols=("12.2%", "13.5%"), **kw):
    return {"kind": "grid", "title": "Value per share", "row_header": "WACC", "col_header": "g", "columns": list(cols),
            "rows": [{"label": "12.2%", "cells": c} for c in cells], **kw}


def test_v2_check_rejects_shapes_the_renderer_cannot_draw_and_empty_grids():
    s = _tables(1, 2)
    s["slides"][0]["panels"] = [
        _grid([["$8.64", "$9.00"], ["$9.00"]]),
        _grid([["n.a.", "n.a."], ["n.a.", "$9.00"]]),
        _grid([["$8.64", "$9.00"]], base=[3, 0]),
        {"kind": "table", "title": "t", "columns": ["A", "B"], "spanners": [{"label": "S", "from": 1, "to": 2}],
         "rows": [{"cells": ["DCF", "$9.00"]}]},
        {"kind": "chart", "title": "c"}]
    probs = " | ".join(check(s, FACTS))
    for needle in ("has 1 cells for 2 columns", "most cells are n.a.", "base [3, 0]", "spanner 'S'", "kind 'chart'"):
        assert needle in probs
    s["slides"][0]["panels"] = [_grid([["$8.64", "$9.00"], ["$10.30", "n.a."]], row=2)]
    assert check(s, FACTS) == []


def test_v2_strip_values_must_be_on_the_axis():
    s = _spec(spec=2)
    s["slides"][0]["strip"] = {"header": "Share price", "values": ["9", "12"], "rows": [{"label": "P", "cells": ["83%", "83%"]}]}
    assert any("on the axis" in p for p in check(s, FACTS))


def test_v1_prompt_is_unchanged_and_v2_is_opt_in_with_projections_and_anatomy():
    from firm_memory.spec import SCHEMA, spec_prompt
    task = {"company": "Acme", "slide_type": "DCF", "audience": "board", "facts": FACTS}
    v1 = spec_prompt(task, None)
    assert v1.endswith(SCHEMA) and "spec v2" not in v1 and "projections build" not in v1
    asked = []
    proxy = "Certain Financial Projections\n($mm)\n2026E\n2027E\n2028E\nRevenue\n2,636\t\n2,858\t\n3,109\t\nEBITDA\n414\t\n445\t\n515\t\nOpinion of X"
    make_spec(task, None, lambda p: asked.append(p) or json.dumps(_spec(spec=2)), version=2, proxy_text=proxy)
    assert "slide spec v2" in asked[0] and "projections build table" in asked[0] and "Revenue | 2,636 | 2,858" in asked[0]
    asked.clear()
    make_spec(task, None, lambda p: asked.append(p) or json.dumps(_spec()))
    assert asked[0] == v1


def test_v2_request_rejects_a_v1_reply_and_unlabelled_or_unrowed_panels():
    task = {"company": "Acme", "slide_type": "DCF", "audience": "board", "facts": FACTS}
    _, probs = make_spec(task, None, lambda p: json.dumps(_spec()), version=2)
    assert any('"spec": 2' in p for p in probs)
    s = _tables(4, 2)
    assert any("explicit rows" in p for p in check(s, FACTS))
    s["slides"][0]["panels"] = [_grid([["$8.64", "$9.00"]], row=1), {"kind": "labelled", "title": "l", "rows": [{"cells": ["x"]}]}]
    s["slides"][0]["panels"][0]["rows"][0]["label"] = ""
    probs = " | ".join(check(s, FACTS))
    assert "needs a label" in probs and "two cells" in probs


def test_role_warnings_flag_a_right_number_with_the_wrong_role():
    from firm_memory.spec import role_warnings
    facts = "The unaffected share price was $4.91. The merger consideration is $9.00 per share."
    s = _spec()
    s["slides"][0]["lines"] = [{"label": "Offer price", "value": "4.91"}, {"label": "Unaffected price", "value": "4.91"},
                               {"label": "Offer price", "value": "9.00"}, {"label": "Street median", "value": "9.00"}]
    w = role_warnings(s, facts)
    assert len(w) == 1 and "'Offer price' shows '4.91'" in w[0] and "unaffected" in w[0]


def test_role_warnings_take_the_specific_role_of_a_mixed_label():
    from firm_memory.spec import role_warnings
    facts = "applied such range to the closing share price on October 9, 2026, of $2.54. Consideration of $25.00 per share."
    s = _spec()
    s["slides"][0]["lines"] = [{"label": "Unaffected close", "value": "2.54"}, {"label": "Offer", "value": "25.00"}]
    w = role_warnings(s, facts)
    assert len(w) == 1 and "Unaffected close" in w[0]


def test_make_spec_feeds_probe_problems_into_the_repair_round():
    asked = []
    task = {"company": "Acme", "slide_type": "football field", "audience": "board", "facts": FACTS}
    probe = lambda spec: [] if len(asked) > 1 else ["render: text does not fit 9.28in x 0.25in: 'subtitle'"]
    spec, probs = make_spec(task, None, lambda p: asked.append(p) or json.dumps(_spec()), probe=probe)
    assert probs == [] and len(asked) == 2 and "does not fit" in asked[1]


def test_v2_strip_keeps_close_prices_for_the_renderer_to_fit():
    s = _spec(spec=2)
    s["slides"][0]["strip"] = {"header": "Share price", "values": ["8.64", "9.00"], "rows": [{"label": "P", "cells": ["83%", "83%"]}]}
    assert check(s, FACTS) == []
    s["slides"][0]["strip"]["values"] = ["9", "9.00"]
    assert any("increasing" in p for p in check(s, FACTS))


def test_copy_rules_are_opt_in_and_turn_copy_tells_into_problems():
    from firm_memory.spec import SCHEMA_V2, spec_prompt_v2
    task = {"company": "Acme", "slide_type": "DCF", "audience": "board", "facts": FACTS}
    plain, clean = spec_prompt_v2(task, None), spec_prompt_v2(task, None, copy=True)
    assert plain.endswith(SCHEMA_V2) and 'Use "n.a." for a single missing' in plain
    assert '"n.a."' not in clean.split("Facts to use")[1].replace('never print "n.a."', "")
    assert "Kestrel Lane Advisory" in clean and "not stated" in clean
    tell = _spec(spec=2)
    tell["slides"][0]["footnotes"] = ["Note: the offer price is not stated in the source."]
    asked = []
    spec, probs = make_spec(task, None, lambda p: asked.append(p) or json.dumps(tell), version=2, copy=True)
    assert any("copy" in p and "not stated" in p for p in probs) and len(asked) == 2
    spec, probs = make_spec(task, None, lambda p: json.dumps(tell), version=2)
    assert not any("copy" in p for p in probs)  # default: unchanged
