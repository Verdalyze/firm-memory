"""AUTO-repertoire: combo, horizontal bars and scatter panels (render, check, exactness) and their opt-in redraws."""
import copy
import re

import pytest

from firm_memory import compose as cp
from firm_memory import render_charts as rc
from firm_memory.deck import form_of
from firm_memory.render_pptx import render
from test_render_pptx import _slide, _v2

COMBO = {"kind": "combo", "title": "Revenue and margin", "categories": ["2025E", "2026E", "2027E", "2028E"],
         "bars": {"name": "Adj. EBITDA", "values": ["113", "275", "358", "n.a."]},
         "line": {"name": "% margin", "values": ["15.4%", "17.8%", "(1.1%)", "21.5%"]}}
HBARS = {"kind": "hbars", "title": "AV / EBITDA", "categories": ["Costco", "Planet Fitness", "Hilton", "Vail Resorts"],
         "values": ["33.4x", "19.8x", "16.3x", "9.6x"], "lines": [{"label": "Median", "value": "12.9x"}], "key": [3]}
SCATTER = {"kind": "scatter", "title": "AV / EBITDA vs. growth", "labels": ["Vail", "Costco", "Life Time", "Planet", "Soho"],
           "x": {"name": "Revenue CAGR", "values": ["2.8%", "7.7%", "12.3%", "10.3%", "13.3%"]},
           "y": {"name": "AV / EBITDA", "values": ["9.6x", "33.4x", "9.5x", "19.8x", "n.a."]}}
TEXT = re.compile(r"<a:t>([^<]*)</a:t>")


def _deck(*panels):
    return _v2({"layout": "tables", "title": "Charts", "panels": list(panels), "footnotes": [], "source": "Facts"})


def _drawn(xml, skip_ticks=False):
    out = []
    for sp in re.findall(r"<p:sp>.*?</p:sp>", xml, re.S):
        if skip_ticks and 'name="Tick ' in sp:
            continue
        out += TEXT.findall(sp)
    return out


@pytest.mark.parametrize("panel", [COMBO, HBARS, SCATTER], ids=lambda p: p["kind"])
@pytest.mark.parametrize("style", [None, "goldman-sachs"])
def test_new_kinds_draw_one_group_and_print_only_their_cells(tmp_path, panel, style):
    out = tmp_path / "c.pptx"
    render(_deck(panel), out, style=style)
    xml = _slide(out, 1)
    grp = re.search(r'<p:grpSp><p:nvGrpSpPr><p:cNvPr id="\d+" name="' + panel["kind"].title() + r': [^"]*"/>(.*?)</p:grpSp>',
                    xml, re.S)
    assert grp and grp.group(1).count("<p:sp>") >= 6
    cells = set(re.findall(r"[\d.,]+", repr(panel)))
    for t in _drawn(grp.group(1), skip_ticks=True):  # every number drawn (but scale ticks) is a cell of the spec
        assert set(re.findall(r"\d+(?:[.,]\d+)*", t)) <= cells, t


def test_combo_skips_na_and_breaks_nothing_else(tmp_path):
    out = tmp_path / "c.pptx"
    render(_deck(COMBO), out)
    xml = _slide(out, 1)
    assert 'name="Combo bar: 2028E"' not in xml and 'name="Combo point: 2028E"' in xml
    assert "n.a." not in "".join(_drawn(xml))


def test_scatter_ticks_are_named_ticks_and_na_points_are_left_out(tmp_path):
    out = tmp_path / "s.pptx"
    render(_deck(SCATTER), out)
    xml = _slide(out, 1)
    assert 'name="Scatter point: Soho"' not in xml and 'name="Scatter label: Vail"' in xml
    assert re.search(r'name="Tick y [^"]*x"', xml) and re.search(r'name="Tick x [^"]*%"', xml)


def test_check_rules_for_new_kinds():
    assert rc.check(COMBO) == [] and rc.check(HBARS) == [] and rc.check(SCATTER) == []
    bad = copy.deepcopy(COMBO)
    bad["bars"]["values"][0] = "(5)"
    assert rc.check(bad)
    bad = copy.deepcopy(HBARS)
    bad["values"][0] = "13.4x (1)"                        # a footnote marker is not a number to draw
    assert rc.check(bad)
    bad = copy.deepcopy(SCATTER)
    bad["y"]["values"][:2] = ["n.a.", "n.a."]
    assert rc.check(bad)
    assert rc.number("13.4x (1)") is None and rc.number("(36.8%)") == -36.8


def test_new_kinds_are_charts_for_form_of():
    assert form_of({"layout": "tables", "panels": [HBARS]}) == "chart"
    assert form_of({"layout": "tables", "panels": [SCATTER, {"kind": "table", "columns": ["a"], "rows": []}]}) == "mixed"


PROJ = {"kind": "table", "title": "Projections", "columns": ["", "2025E", "2026E", "2027E", "Terminal"],
        "rows": [{"cells": ["Revenue", "$737", "$1,545", "$1,742", "n.a."]},
                 {"cells": ["Adj. EBITDA", "113", "275", "358", "n.a."]},
                 {"cells": ["% margin", "15.4%", "17.8%", "20.6%", "n.a."]},
                 {"cells": ["(-) Capex", "(46)", "(101)", "(108)", "n.a."]}]}
COMPS = {"kind": "table", "title": "Peers", "columns": ["Company", "Revenue CAGR", "AV / EBITDA"],
         "rows": [{"cells": ["Vail", "2.8%", "9.6x"]}, {"cells": ["Costco", "7.7%", "33.4x"]},
                  {"cells": ["Life Time", "12.3%", "9.5x"]}, {"cells": ["Planet", "10.3%", "19.8x"]},
                  {"cells": ["Median", "9.0%", "14.7x"], "style": "subtotal"},
                  {"cells": ["Soho", "13.3%", "n.a."], "style": "highlight"}]}


def test_combo_redraw_takes_the_pct_row_and_the_amount_above_it():
    ch, rest = cp.as_combo(PROJ)
    assert ch["bars"]["name"] == "Adj. EBITDA" and ch["line"]["values"] == ["15.4%", "17.8%", "20.6%"]
    assert ch["categories"] == ["2025E", "2026E", "2027E"]
    assert [r["cells"][0] for r in rest["rows"]] == ["Revenue", "(-) Capex"]
    lossy = copy.deepcopy(PROJ)
    lossy["rows"][2]["cells"][4] = "17.5%"               # a terminal value the chart cannot show: table stays whole
    ch, table = cp.as_combo(lossy)
    assert len(table["rows"]) == 4


def test_hbars_redraw_sorts_peers_and_keeps_median_line_and_table():
    table, ch = cp.as_hbars(COMPS)
    assert table == COMPS and ch["values"] == ["33.4x", "19.8x", "9.6x", "9.5x"]
    assert ch["lines"] == [{"label": "Median", "value": "14.7x"}]


def test_scatter_redraw_pairs_multiple_with_growth():
    table, ch = cp.as_scatter(COMPS)
    assert ch["x"]["name"] == "Revenue CAGR" and ch["y"]["name"] == "AV / EBITDA"
    assert ch["labels"] == ["Vail", "Costco", "Life Time", "Planet", "Soho"] and ch["key"] == [4]


def test_repertoire_is_opt_in():
    sl = {"layout": "tables", "title": "Peers", "panels": [COMPS]}
    plain = [t for t, _ in cp.redrawn(sl, wide=True)]
    more = [t for t, _ in cp.redrawn(sl, wide=True, repertoire=True)]
    assert not {"hbars", "scatter"} & set(plain) and {"hbars", "scatter"} <= set(more)
    assert plain == more[:len(plain)]


def test_combo_keeps_the_source_title_and_its_unit_when_the_table_title_is_blanked():
    p = dict(copy.deepcopy(PROJ), title="Projections Build ($ in millions)")
    ch, rest = cp.as_combo(p)
    assert ch["title"] == "Projections Build ($ in millions)" and rest["title"] == ""
    p["rows"][2]["cells"][4] = "17.5%"                    # lossy: the whole table keeps the title, the chart names its series
    ch, table = cp.as_combo(p)
    assert table["title"] == "Projections Build ($ in millions)" and ch["title"] == "Adj. EBITDA and % margin"
