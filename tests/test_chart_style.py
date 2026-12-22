import copy
import re
import zipfile

import pytest

from firm_memory import chart_style as cs
from firm_memory import render_pptx as rp


@pytest.mark.parametrize("label,value,out", [
    ("Offer: $ 16.50", "16.50", "Offer"),
    ("Transaction Share Price $14.25", "14.25", "Transaction Share Price"),
    ("Rehab Median: 8.9 x", "8.9", "Rehab Median"),
    ("Median: 40%", "40", "Median"),
    ("Current (13-Feb-26): $8.29", "8.29", "Current (13-Feb-26)"),
    ("30-Jan-26\u00b9: $7.99", "7.99", "30-Jan-26\u00b9"),
    ("Broker A", "17.00", "Broker A"),                       # no value in the label: unchanged
    ("Offer price: $8.50", "9.00", "Offer price: $8.50"),    # a different number stays
    ("Exit at 17.6%", "17.6", "Exit at 17.6%"),               # the number must close the label after a separator
])
def test_strip_value(label, value, out):
    assert cs.strip_value(label, value) == out


def test_number_format_from_data_and_grammar():
    assert cs.number_format(["3.28", "17.00"], "$", False) == "$0.00"
    assert cs.number_format(["15", "20"], "$", True) == "$0"
    assert cs.number_format(["8.9", "11.2"], "", False, suffix="x") == "0.0x"


def _ff():
    return {"layout": "football_field", "title": "T", "axis": {"min": "5", "max": "35", "step": "5"},
            "lines": [{"label": "Offer: $ 16.50", "value": "16.50", "emphasis": True}],
            "groups": [{"name": "M", "rows": [{"label": "DCF", "low": "15.04", "high": "25.33",
                                               "markers": [{"label": "Mid: $20.00", "value": "20.00"}]}]}]}


def test_restyle_football_field_sets_currency_format_and_strips_labels():
    sl = _ff()
    out = cs.restyle(sl, cs.GRAMMARS["gs"])
    assert out["axis"]["format"] == "$0.00"
    assert out["lines"][0]["label"] == "Offer" and out["groups"][0]["rows"][0]["markers"][0]["label"] == "Mid"
    assert sl == _ff()                                     # input untouched
    assert cs.numbers(out) == cs.numbers(sl)               # no number added or lost


def test_restyle_bars_single_colour_moves_one_bar_groups_to_a_category_row():
    sl = {"layout": "bars", "title": "T", "format": "0%", "bars": [{"value": "50", "group": "2023"}, {"value": "29", "group": "2024"}],
          "lines": [{"label": "Median: 40%", "value": "40", "from": 0, "to": 1}],
          "rows": [{"label": "Count", "cells": ["67", "78"]}]}
    out = cs.restyle(sl, cs.GRAMMARS["citi"])
    assert all("group" not in b for b in out["bars"])
    assert out["rows"][0] == {"label": "", "cells": ["2023", "2024"]}
    assert out["lines"][0]["label"] == "Median" and out["lines"][0]["emphasis"] is True
    assert cs.numbers(out) == cs.numbers(sl)


def test_restyle_bars_by_group_colours_group_medians():
    sl = {"layout": "bars", "title": "T", "format": "0.0x",
          "bars": [{"value": "11.2", "group": "R"}, {"value": "9.8", "group": "R"}, {"value": "8.2", "group": "L"}],
          "lines": [{"label": "R Median: 10.5 x", "value": "10.5", "from": 0, "to": 1},
                    {"label": "All: 9.8 x", "value": "9.8", "from": 0, "to": 2}], "rows": []}
    out = cs.restyle(sl, cs.GRAMMARS["gs"])
    assert out["bars"] == sl["bars"]                        # groups kept: they hold several bars each
    assert out["lines"][0]["group"] == "R" and out["lines"][1]["emphasis"] is True


def test_no_grammar_is_identity():
    sl = _ff()
    assert cs.restyle(sl, None) == sl
    prof = {"body": {"size": 0.01}}
    assert cs.profile(prof, None) == prof


def test_grammar_for_page_names_only_training_pages():
    for g in cs.GRAMMARS.values():
        assert g["trained_on"] and not set(g["trained_on"]) & set(cs.TEST_PAGES)


def _render(tmp_path, slide):
    spec = {"spec": 2, "deck": {"firm": "Kestrel Lane Advisory"}, "slides": [slide], "receipts": []}
    out = tmp_path / "x.pptx"
    rp.render(spec, out)
    return out


def _xml(p):
    with zipfile.ZipFile(p) as z:
        return z.read("ppt/slides/slide1.xml").decode()


def test_post_separates_bottom_line_labels_and_knocks_out_values(tmp_path):
    sl = {"layout": "football_field", "title": "T", "axis": {"min": "6", "max": "16", "step": "2"},
          "columns": {"method": "Methodology", "chart": "Value", "comments": "Notes"},
          "lines": [{"label": "Current Share Price", "value": "7.21"},
                    {"label": "Transaction Share Price", "value": "8.25", "emphasis": True}],
          "groups": [{"name": "M", "rows": [{"label": "DCF", "low": "7.00", "high": "14.80", "comments": ["a"]}]}]}
    p = _render(tmp_path, sl)
    cs.post(p, cs.GRAMMARS["citi"])
    xml = _xml(p)
    boxes = {}
    for sp in re.findall(r"<p:sp>.*?</p:sp>", xml, re.S):
        name = re.search(r'name="([^"]*)"', sp).group(1)
        if name.startswith("Line label"):
            x, = map(int, re.search(r'<a:off x="(-?\d+)"', sp).groups())
            w, = map(int, re.search(r'<a:ext cx="(\d+)"', sp).groups())
            boxes[name] = (x, x + w)
            assert "prstDash" in sp                                   # a dashed tag, as Citi draws them
    (a0, a1), (b0, b1) = sorted(boxes.values())
    assert a1 <= b0                                                   # side by side, not overlapping
    names = re.findall(r'name="([^"]*)"', xml)
    assert max(i for i, n in enumerate(names) if n.startswith("Line:")) < min(i for i, n in enumerate(names) if n.startswith("Value:"))
    from firm_memory import collide
    assert not [c for c in collide.collisions(xml) if "Line label" in c[1] and "Line label" in c[2]]


def test_post_without_grammar_leaves_file_alone(tmp_path):
    p = _render(tmp_path, _ff())
    before = p.read_bytes()
    cs.post(p, None)
    assert p.read_bytes() == before


def test_post_keeps_a_single_bottom_label_in_place(tmp_path):
    sl = {"layout": "football_field", "title": "T", "axis": {"min": "6", "max": "16", "step": "2"},
          "columns": {"method": "Methodology", "chart": "Value", "comments": "Notes"},
          "lines": [{"label": "Offer", "value": "8.25", "emphasis": True}],
          "groups": [{"name": "M", "rows": [{"label": "DCF", "low": "7.00", "high": "14.80", "comments": ["a"]}]}]}
    p = _render(tmp_path, sl)
    off = lambda: re.search(r'name="Line label: Offer".*?<a:off x="(\d+)"', _xml(p), re.S).group(1)
    x0 = off()
    cs.post(p, cs.GRAMMARS["gs"])
    assert off() == x0


# --- HOR-r2 vertical-ff -------------------------------------------------------------------------------------------
def _jpm():
    return {"layout": "football_field", "title": "T", "subtitle": "S", "axis": {"min": "0", "max": "18", "step": "2", "format": "$0.00"},
            "columns": {"method": "Methodology", "chart": "Value", "comments": "Comments"},
            "lines": [{"label": "Offer price", "value": "8.50", "emphasis": True}],
            "groups": [{"name": "($ per share)", "rows": [
                {"label": "52-week", "basis": "High / low", "low": "3.28", "high": "8.04",
                 "markers": [{"label": "Current", "value": "8.29"}],
                 "comments": ["FV / EBITDA: 4.2x \u2013 5.9x", "Metric ($mm): Low: $3.28; High: $8.04"]},
                {"label": "DCF", "basis": "Management", "low": "6.80", "high": "9.90",
                 "comments": ["FV / EBITDA: 5.5x \u2013 6.5x", "Metric ($mm): Discount rate: 10.00%"]}]}],
            "footnotes": ["1 Note"], "source": "Source: X"}


def test_select_takes_the_filing_first_then_the_prior():
    assert cs.select(cs.GRAMMARS["citi"])["ff"] == {"orient": "horizontal", "label_pos": "above", "source": "filing"}
    assert cs.select(cs.GRAMMARS["jpm"])["ff"] == {"orient": "horizontal", "label_pos": "above", "source": "prior"}
    o = cs.select(cs.GRAMMARS["jpm"], {"ff": {"orient": "vertical"}})
    assert o["ff"]["orient"] == "vertical" and o["ff"]["source"] == "oracle"
    assert "ff" not in cs.GRAMMARS["jpm"]                   # the stored grammar is not changed
    assert cs.PRIOR["orient"] == "horizontal" and cs.PRIOR["n"] == 61


def test_vertical_ff_turns_a_football_field_into_range_columns_over_a_metrics_table():
    sl = _jpm()
    out = cs.vertical_ff(sl)
    assert out["layout"] == "tables" and out["title"] == "T" and out["source"] == "Source: X"
    ch, tb = out["panels"]
    assert ch["kind"] == "columns" and ch["range"] and ch["categories"] == ["52-week", "DCF"]
    assert ch["series"][0]["values"] == ["3.28", "6.80"] and ch["series"][1]["values"] == ["8.04", "9.90"]
    assert ch["markers"] == [[{"label": "Current", "value": "8.29"}], []] and ch["lines"] == sl["lines"]
    assert tb["kind"] == "table" and tb["row"] == 2
    assert tb["rows"][0]["cells"] == ["FV / EBITDA", "4.2x \u2013 5.9x", "5.5x \u2013 6.5x"]
    assert tb["rows"][1]["cells"] == ["Metric ($mm)", "Low: $3.28; High: $8.04", "Discount rate: 10.00%"]
    assert cs.numbers(out) == cs.numbers(sl)               # nothing added, dropped or changed
    from firm_memory.render_charts import check
    assert check(ch) == []


def test_vertical_ff_keeps_ragged_comments_whole():
    sl = _jpm()
    sl["groups"][0]["rows"][1]["comments"] = ["Only one note"]
    tb = cs.vertical_ff(sl)["panels"][1]
    assert [r["cells"][2] for r in tb["rows"]] == ["Only one note", ""]
    assert cs.numbers(cs.vertical_ff(sl)) == cs.numbers(sl)


def test_restyle_draws_vertical_only_when_selected(tmp_path):
    g = cs.select(cs.GRAMMARS["jpm"])
    assert cs.restyle(_jpm(), g)["layout"] == "football_field"
    v = cs.restyle(_jpm(), cs.select(cs.GRAMMARS["jpm"], {"ff": {"orient": "vertical"}}))
    assert v["layout"] == "tables" and v["panels"][0]["format"] == "$0.00"
    out = _render(tmp_path, v)
    assert "Range column: DCF" in _xml(out)


def test_post_puts_bottom_labels_above_the_plot(tmp_path):
    sl = {"layout": "football_field", "title": "T", "axis": {"min": "6", "max": "16", "step": "2"},
          "columns": {"method": "Methodology", "chart": "Value", "comments": "Notes"},
          "lines": [{"label": "Current Share Price", "value": "7.21"},
                    {"label": "Transaction Share Price", "value": "8.25", "emphasis": True}],
          "groups": [{"name": "M", "rows": [{"label": "DCF", "low": "7.00", "high": "14.80", "comments": ["a"]}]}]}
    p = _render(tmp_path, sl)
    cs.post(p, cs.select(cs.GRAMMARS["citi"]))
    xml = _xml(p)
    from test_render_pptx import _shape
    bar = _shape(xml, "Bar: DCF")
    for n in ("Current Share Price", "Transaction Share Price"):
        lab, ln = _shape(xml, f"Line label: {n}"), _shape(xml, f"Line: {n}")
        assert lab[1] + lab[3] <= bar[1] and ln[1] >= lab[1] + lab[3]   # over the bars; the line starts under it
    from firm_memory import collide
    assert not collide.collisions(xml)


def test_post_narrows_columns_and_dashes_the_median_in_black(tmp_path):
    sl = {"layout": "bars", "title": "T", "format": "0%", "bars": [{"value": "50"}, {"value": "29"}],
          "lines": [{"label": "Median", "value": "40", "from": 0, "to": 1}], "rows": [{"label": "", "cells": ["a", "b"]}]}
    p = _render(tmp_path, sl)
    from test_render_pptx import _shape
    w0 = _shape(_xml(p), "Column 0")
    g = cs.select(cs.GRAMMARS["citi"], {"columns": {"width": 0.44, "dash": "dash", "lines": "black"}})
    cs.post(p, g)
    xml = _xml(p)
    w1 = _shape(xml, "Column 0")
    assert abs(w1[2] / w0[2] - 0.44 / 0.65) < 0.01 and abs((w1[0] + w1[2] / 2) - (w0[0] + w0[2] / 2)) < 2
    ln = re.search(r'name="Bars line: Median".*?</p:cxnSp>', xml, re.S).group(0)
    assert 'prstDash val="dash"' in ln and 'val="000000"' in ln
    lab = re.search(r'name="Bars line label: Median".*?</p:sp>', xml, re.S).group(0)
    assert 'val="000000"' in lab


def test_r1_grammars_leave_column_charts_alone(tmp_path):
    sl = {"layout": "bars", "title": "T", "format": "0%", "bars": [{"value": "50"}, {"value": "29"}],
          "lines": [{"label": "Median", "value": "40", "from": 0, "to": 1}], "rows": []}
    from test_render_pptx import _shape
    p = _render(tmp_path, sl)
    w0 = _shape(_xml(p), "Column 0")
    cs.post(p, cs.select(cs.GRAMMARS["gs"]))
    assert _shape(_xml(p), "Column 0") == w0 and "prstDash" not in re.search(r'name="Bars line: Median".*?</p:cxnSp>', _xml(p), re.S).group(0)
