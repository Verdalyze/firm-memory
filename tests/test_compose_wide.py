"""Wave 4 V: wider redraws in compose.distinct (opt-in), each showing exactly the panel's own numbers.
Protocol: docs/research/protocols/V-forms.md."""
import copy
import re
import zipfile

import pytest

from firm_memory import compose as cp
from firm_memory import render_charts as rc
from firm_memory import render_pptx as rp

COMPS = {"title": "Comparable Companies", "kind": "table",
         "columns": ["Company", "Revenue", "EBITDA Margin", "EV / EBITDA"],
         "spanners": [{"label": "2025E", "from": 1, "to": 3}],
         "rows": [{"cells": ["Hotels", "", "", ""]},
                  {"cells": ["Alpha Inns", "$2,991", "29%", "9.6x"]}, {"cells": ["Beta Resorts", "2,976", "27%", "9.5x"]},
                  {"cells": ["Gamma Clubs", "1,306", "41%", "19.8x"]}, {"cells": ["Delta Hotels", "26,204", "20%", "16.3x"]},
                  {"cells": ["Epsilon Stays", "795", "26%", "7.7x"]},
                  {"cells": ["Mean", "", "24.6%", "12.6x"], "style": "subtotal"},
                  {"cells": ["Median", "", "26.5%", "9.6x"], "style": "subtotal"},
                  {"cells": ["Target Co", "$1,350", "15.3%", "n.a."], "style": "highlight"}]}
DEALS = {"title": "Selected Transactions", "kind": "table", "columns": ["Announced", "Target", "Acquiror", "Unaffected"],
         "rows": [{"cells": [d, f"T{i}", f"A{i}", v]} for i, (d, v) in enumerate(
             [("Feb 2025", "40%"), ("Mar 2021", "21%"), ("Jul 2019", "116%"), ("Jun 2019", "51%"), ("Dec 2018", "124%"),
              ("Oct 2017", "23%")])]}
SUMMARY = {"title": "Summary Premiums", "kind": "table", "columns": ["Statistic", "Selected (6): 1-Day", "Selected (6): Unaffected"],
           "rows": [{"cells": ["Average", "26%", "54%"]}, {"cells": ["Median", "22%", "45%"]}]}
PREMIA = {"title": "Implied Offer Premiums", "kind": "table", "columns": ["Reference point", "Price", "Premium"],
          "rows": [{"cells": ["Unaffected price", "$4.91", "83%"]}, {"cells": ["1-month VWAP", "n.a.", "83%"]},
                   {"cells": ["3-month VWAP", "n.a.", "75%"]}, {"cells": ["52-week high", "$6.33", "42%"]}]}
TERMS = {"title": "Key Terms", "kind": "labelled",
         "rows": [{"cells": ["Offer", "$9.00 per share in cash"], "style": "highlight"},
                  {"cells": ["Shares", "198.2 million fully diluted"]}, {"cells": ["Premium", "83% to unaffected"]}]}
FIELD = {"layout": "football_field", "title": "Valuation Summary", "subtitle": "$ per share",
         "axis": {"min": "3", "max": "11", "step": "1"},
         "lines": [{"label": "Unaffected", "value": "4.91"}, {"label": "Offer", "value": "9.00", "emphasis": True}],
         "groups": [{"name": "Trading", "rows": [{"label": "Comps", "basis": "10.25x-11.25x EBITDA", "low": "6.19",
                                                  "high": "7.23", "alt": {"label": "Street", "low": "4.27", "high": "5.12"}}]},
                    {"name": "Intrinsic", "rows": [{"label": "DCF", "basis": "12.2% WACC", "low": "8.64", "high": "10.30",
                                                    "comments": ["Terminal 2.5%"], "markers": [{"label": "Mid", "value": "9.40"}]}]}],
         "strip": {"header": "Price", "values": ["4.91", "9.00"], "rows": [{"label": "Premium", "cells": ["-", "83%"]}]},
         "footnotes": [], "source": "Proxy"}


def strings(node):
    if isinstance(node, str):
        return [node]
    if isinstance(node, dict):
        return [s for v in node.values() for s in strings(v)]
    if isinstance(node, list):
        return [s for v in node for s in strings(v)]
    return []


def numbers(node):
    """Every numeric string in a spec node, as written."""
    return {s.strip() for s in strings(node) if re.search(r"\d", s)}


def tokens(node):
    """Every number token in a spec node ("$2,991", "9.6x", "(6%)"), as written."""
    return {t for x in strings(node) for t in re.findall(r"\(?\$?\d[\d,.]*[%x]?\)?", x)}


def drawn(panel, size=(1600, 900), style=None, tmp=None):
    """Texts drawn inside the panel's own shape group on a rendered slide."""
    sl = {"layout": "tables", "title": "T", "panels": [dict(panel, row=1)], "footnotes": [], "source": "S"}
    rp.render({"spec": 2, "deck": {"firm": "Kestrel Lane Advisory"}, "slides": [sl]}, tmp, size, style=style)
    xml = zipfile.ZipFile(tmp).read("ppt/slides/slide1.xml").decode()
    grp = re.search(r"<p:grpSp>.*</p:grpSp>", xml, re.S).group(0)
    return [rp.unescape(t) for t in re.findall(r"<a:t>([^<]*)</a:t>", grp)]


def assert_exact(texts, source):
    """Every drawn text holding a digit is a source string as written, or "label: value" of two source strings."""
    src = {s.strip() for s in strings(source)}
    for t in texts:
        if not re.search(r"\d", t):
            continue
        a, _, b = t.partition(": ")
        assert t.strip() in src or (b and a in src and b in src), t


def test_peer_columns_chart_each_peer_with_the_tables_own_median_and_mean(tmp_path):
    table, ch = cp.as_peer_columns(COMPS)
    assert table == COMPS and not rc.check(ch) and ch["verbatim"]
    assert ch["categories"] == ["Alpha Inns", "Beta Resorts", "Gamma Clubs", "Delta Hotels", "Epsilon Stays"]
    assert ch["series"][0]["values"] == ["9.6x", "9.5x", "19.8x", "16.3x", "7.7x"]
    assert ch["title"] == "2025E \u2013 EV / EBITDA"
    assert ch["lines"] == [{"label": "Mean", "value": "12.6x"}, {"label": "Median", "value": "9.6x"}]
    assert_exact(drawn(ch, tmp=tmp_path / "c.pptx"), COMPS)
    peers, ch2, stats = cp.as_peer_columns(COMPS, strip=True)
    assert [r["cells"][0] for r in stats["rows"]] == ["2025E \u2013 EBITDA Margin", "2025E \u2013 EV / EBITDA"]
    assert stats["columns"] == ["", "Mean", "Median"] and len(peers["rows"]) == len(COMPS["rows"]) - 2
    assert tokens([peers, stats]) == tokens(COMPS)
    neg = copy.deepcopy(COMPS)
    neg["rows"][1]["cells"][3] = "(0.8x)"
    assert cp.as_peer_columns(neg) is None                                             # columns refuse negatives


def test_precedents_by_date_take_the_median_from_the_summary_table_that_counts_these_deals(tmp_path):
    table, ch = cp.as_date_columns(DEALS, [DEALS, SUMMARY])
    assert table == DEALS and ch["categories"][:2] == ["Feb 2025", "Mar 2021"]
    assert ch["series"][0]["values"] == [r["cells"][3] for r in DEALS["rows"]]
    assert ch["lines"] == [{"label": "Median", "value": "45%"}]
    assert_exact(drawn(ch, tmp=tmp_path / "d.pptx"), [DEALS, SUMMARY])
    assert cp.as_date_columns(dict(DEALS, rows=DEALS["rows"][:4])) is None            # too few deals
    other = copy.deepcopy(SUMMARY)
    other["columns"][2] = "Selected (9): Unaffected"
    assert cp.as_date_columns(DEALS, [DEALS, other])[1].get("lines") is None          # not these deals: no line


def test_premia_columns_both_ways_and_the_other_columns_stay(tmp_path):
    ch, rest = cp.as_premia(PREMIA)
    assert ch["categories"] == [r["cells"][0] for r in PREMIA["rows"]] and ch["series"][0]["name"] == "Premium"
    assert rest["columns"] == ["Reference point", "Price"]
    assert numbers([ch, rest]) == numbers(PREMIA)
    (by_period,) = cp.as_premia(SUMMARY)
    assert by_period["categories"] == SUMMARY["columns"][1:] and [s["name"] for s in by_period["series"]] == ["Average", "Median"]
    assert_exact(drawn(by_period, tmp=tmp_path / "p.pptx"), SUMMARY)
    neg = copy.deepcopy(PREMIA)
    neg["rows"][0]["cells"][2] = "(6%)"
    assert cp.as_premia(neg) is None                                                    # columns refuse negatives
    assert cp.as_premia(dict(PREMIA, title="Margins", columns=["Segment", "Revenue", "Margin"],
                             rows=[{"cells": ["A", "1", "5%"]}, {"cells": ["B", "2", "6%"]}])) is None  # not premia


def test_cards_hold_every_term_as_written(tmp_path):
    (cards,) = cp.as_cards(TERMS)
    assert not rc.check(cards) and [r["cells"] for r in cards["rows"]] == [r["cells"] for r in TERMS["rows"]]
    texts = drawn(cards, size=(1056, 816), style="citi", tmp=tmp_path / "k.pptx")
    assert_exact(texts, TERMS)
    assert "$9.00 per share in cash" in " ".join(texts)
    assert cp.as_cards(dict(TERMS, rows=TERMS["rows"][:2])) is None
    assert rc.check({"kind": "cards", "rows": [{"cells": ["a", ""]}, {"cells": ["b", "c"]}]})


def test_a_football_field_as_a_table_of_its_ranges_keeps_every_number():
    sl = cp.as_ranges_table(FIELD)
    assert sl["layout"] == "tables" and cp.page_form(sl) == "table"
    assert tokens(sl["panels"]) == tokens({k: FIELD[k] for k in ("lines", "groups", "strip")})
    assert {p["kind"] for p in sl["panels"]} == {"table", "cards"}


def test_moving_references_off_the_chart_preserves_their_comparison_and_notes():
    sl = copy.deepcopy(FIELD)
    second = sl["groups"][1]
    second.update(reference=True, name="Targets (6)")
    r = second["rows"][0]
    r.update(callout="Spot at 10/09/26", alt={"label": "Street", "low": "7.91", "high": "8.52"})
    moved = []
    for name, candidate in cp.candidates(sl):
        if "+reftable" not in name:
            continue
        panel = next(p for area in ["side", "below"] for p in candidate.get(area, {}).get("panels", [])
                     if "Low" in p.get("columns", []))
        moved.append(panel)
        assert panel["title"] == "Targets (6)"
        assert panel["columns"] == ["Reference", "Basis", "Low", "High", "Point"]
        assert [r["cells"] for r in panel["rows"]] == [
            ["DCF", "12.2% WACC; Terminal 2.5%; Spot at 10/09/26", "8.64", "10.30", ""],
            ["– Street", "", "7.91", "8.52", ""],
            ["– Mid", "", "", "", "9.40"],
        ]
    assert moved


def test_separate_reference_groups_keep_their_scope_without_empty_columns():
    sl = copy.deepcopy(FIELD)
    for group in ["Spot", "30-day"]:
        sl["groups"].append({"name": group, "reference": True, "rows": [
            {"label": "Premium", "low": "5.00", "high": "7.00"}]})
    panel = cp._ref_table(sl["groups"][-2:])
    assert panel["columns"] == ["Reference", "Low", "High"]
    assert [r["cells"][0] for r in panel["rows"]] == ["Spot", "Premium", "30-day", "Premium"]


def test_reference_rows_keep_the_identifier_used_in_a_note():
    sl = copy.deepcopy(FIELD)
    sl["groups"][1]["rows"][0]["badge"] = "C"
    for panel in [cp.as_ranges_table(sl)["panels"][0], cp._ref_table(sl["groups"][1:])]:
        assert any(r["cells"][0] == "C  DCF" for r in panel["rows"])


@pytest.mark.parametrize("name,value,expected", [
    ("Close $4.91 (10/09/26)", "4.91", ["Close (10/09/26)", "$4.91"]),
    ("Current: $4.91 (close, 10/9/26)", "4.91", ["Current (close, 10/9/26)", "$4.91"]),
    ("52-week high: £5.88", "5.88", ["52-week high", "£5.88"]),
    ("Offer A$6.05 cash", "6.05", ["Offer", "A$6.05 cash"]),
    ("Bid € 1,050.20", "1050.20", ["Bid", "€ 1,050.20"]),
    ("Close (10/9/26)", "10", None),
    ("Closing price $4.91 (10/09/26)", "4.90", None),
    ("Discount ($4.91)", "4.91", None),
    ("$4.91", "4.91", None),
    ("Bid $4.91 / $5.00", "4.91", None),
    ("High $4.915", "4.91", None),
    ("Proceeds $4.91m", "4.91", None),
    ("Proceeds $4,91", "491", None),
    ("Proceeds $491", "4,91", None),
    ("Decrease -$4.91", "4.91", None),
    ("Closing $4.91 (vs $4.50)", "4.91", None),
])
def test_reference_price_card_preserves_the_dated_basis_and_currency(name, value, expected):
    line = {"label": name, "value": value, "emphasis": True}
    out = cp.as_ranges_table(dict(FIELD, lines=[line, FIELD["lines"][0]]))
    row = next(p for p in out["panels"] if p["kind"] == "cards")["rows"][0]
    assert row == {"cells": expected or [name, value], "style": "highlight"}
    assert line == {"label": name, "value": value, "emphasis": True}


def test_continuation_keeps_every_panel_once_across_two_pages():
    sl = {"layout": "tables", "title": "Precedents", "panels": [DEALS, SUMMARY, PREMIA], "footnotes": ["(1) x"], "source": "S"}
    got = cp.continuation(sl)
    assert [t for t, _, _ in got] == ["split1", "split2"]
    for _, a, b in got:
        assert [p["title"] for p in a["panels"] + b["panels"]] == [p["title"] for p in sl["panels"]]
        assert b["title"] == "Precedents (cont'd)" and a["footnotes"] == b["footnotes"] == ["(1) x"]
    assert cp.continuation(dict(sl, side={"at": "right", "panels": [TERMS]})) == []


def test_columns_reference_lines_are_checked_and_drawn_right_of_the_plot(tmp_path):
    ch = cp._columns_panel("EV / EBITDA", ["A", "B", "C"], [{"name": "x", "values": ["9.6x", "9.5x", "19.8x"]}],
                           [{"label": "Median", "value": "9.6x"}])
    assert ch and rc.check(dict(ch, lines=[{"label": "Median", "value": "(1.0x)"}]))
    texts = drawn(ch, tmp=tmp_path / "l.pptx")
    assert "Median: 9.6x" in texts and "19.8x" in texts


@pytest.mark.parametrize("sid", ["comps", "overview"])
def test_wide_distinct_picks_are_strict_valid_and_show_the_same_numbers(sid):
    panels = {"comps": [COMPS], "overview": [TERMS, PREMIA]}[sid]
    sl = {"layout": "tables", "title": sid, "panels": copy.deepcopy(panels), "footnotes": [], "source": "S"}
    res = cp.distinct(sl, style=None, size=(1600, 900), k=4, wide=True, limits=cp.RELAXED)  # small fixtures
    assert {p["form"] for p in res["picked"]} - {"as written"}  # a redrawn form is among the picks
    for p in res["picked"]:
        total, why = cp.score(cp.measure(p["slide"], None, (1600, 900)), None, 7.0, p["slide"], **cp.RELAXED)
        assert total is not None, why
        assert tokens(cp._all_panels(p["slide"])) == tokens(panels)


def test_amendment_v1_rests_are_not_redrawn_again_and_spanners_follow_their_columns():
    from test_compose import PROJ
    chart, rest = cp.as_columns(PROJ)
    assert rest["rest"] and cp.redrawn({"layout": "tables", "title": "x", "panels": [rest], "footnotes": [], "source": "s"},
                                       wide=True) == []
    t = dict(PREMIA, columns=["Reference point", "Price", "Premium"], spanners=[{"label": "As of", "from": 1, "to": 2}])
    _, rest = cp.as_premia(t)
    assert "spanners" not in rest  # the spanner's columns are not all kept


def test_amendment_v1_cards_do_not_stretch_to_fill_a_tall_slot(tmp_path):
    (cards,) = cp.as_cards(TERMS)
    sl = {"layout": "tables", "title": "T", "panels": [dict(cards, row=1)], "footnotes": [], "source": "S"}
    rp.render({"spec": 2, "deck": {"firm": "Kestrel Lane Advisory"}, "slides": [sl]}, tmp_path / "s.pptx", (1600, 900))
    m = cp.read(tmp_path / "s.pptx")
    card = [e for e in m["body"] if e[1].startswith("Card: ")]
    assert max(e[5] for e in card) < 0.25 * m["H"]  # three short terms stay short cards
