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
