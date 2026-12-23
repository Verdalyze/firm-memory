import json

import pytest

from scripts.design_requirements import check, qualifies, screen


GROUPS = {"scope": [["north america", "us"]],
          "measure": [["orders"], ["annual change", "year on year"]],
          "period": [["@quarter"], ["@year"]],
          "basis": [["reported"]], "label": [["@percent"]]}

EXAMPLE = "Private name. Q2 2026, North America\nORDERS. Annual change, reported: 39%"


def test_all_constraints_are_necessary_on_one_page():
    result = check(EXAMPLE, GROUPS)
    assert qualifies(result)
    assert "private" not in json.dumps(result).casefold()
    for word in ("America", "ORDERS", "change", "reported", "Q2", "2026", "%"):
        assert not qualifies(check(EXAMPLE.replace(word, ""), GROUPS))
    assert not qualifies(check(EXAMPLE.replace("ORDERS", "reorders"), GROUPS))
    assert not qualifies(check(EXAMPLE.replace("North America", "campus"), GROUPS))
    changed = EXAMPLE.replace("North America", "US").replace("%", " percent")
    assert qualifies(check(changed.replace("Annual change", "Year-on-Year"), GROUPS))
    assert qualifies(check(EXAMPLE.replace("Annual", "Ａｎｎｕａｌ"), GROUPS))


def test_quarter_hint_can_be_stricter_than_a_period_word():
    assert qualifies(check(EXAMPLE, GROUPS, issue="2026Q2"))
    assert not qualifies(check(EXAMPLE, GROUPS, issue="2026Q1"))
    assert qualifies(check(EXAMPLE.replace("Q2 2026", "2Q26 FY26"), GROUPS, issue="2026Q2"))
    assert not qualifies(check(EXAMPLE.replace("Q2 2026", "Q2/25 FY26"), GROUPS, issue="2026Q2"))
    assert qualifies(check(EXAMPLE.replace("Q2 2026", "Q2/25 FY26"), GROUPS))
    assert qualifies(check(EXAMPLE.replace("Q2", ""), GROUPS | {"period": []}))


def test_do_not_combine_pages_promote_second_choice_or_claim_proof():
    partial = EXAMPLE.replace("orders".upper(), "billings")
    pages = {2: check(partial, GROUPS), 3: check(EXAMPLE, GROUPS)}
    assert screen(pages, {"pages": [2, 3], "tie": False}) is None
    assert screen(pages, {"pages": [3, 2], "tie": True}) is None
    assert screen(pages, {"pages": [3, 2], "tie": False}) == 3
    assert screen(pages, {"pages": [], "tie": False}) is None
    assert screen(pages) == 3
    assert screen({**pages, 4: check(EXAMPLE, GROUPS)}) is None
    assert screen({2: pages[2], 3: check("ORDERS", GROUPS)}) is None
    # Stale evidence can pass all lexical checks in unrelated text.
    assert qualifies(check(partial + " / Appendix. Other division's orders.", GROUPS))


@pytest.mark.parametrize("groups", [{}, dict.fromkeys(GROUPS, []), GROUPS | {"scope": [["@typo"]]},
                                     GROUPS | {"measure": [[]]}, GROUPS | {"basis": [["–"]]}])
def test_bad_requirements_fail_closed(groups):
    with pytest.raises(ValueError):
        check(EXAMPLE, groups)
