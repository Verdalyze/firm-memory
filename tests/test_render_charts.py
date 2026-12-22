"""Wave 2 I: chart panels (bridge, line, columns, ring, timeline) as grouped native shapes, and their spec.check rules."""
import copy
import re

import pytest

from firm_memory.render_pptx import render
from firm_memory.spec import check
from scripts.wave2_i import ORACLES
from test_render_pptx import EXAMPLE, _shape, _slide, _v2

BRIDGE = {"kind": "bridge", "title": "EV to equity", "steps": [
    {"label": "Enterprise value", "value": "1,000", "total": True}, {"label": "Cash", "value": "200"},
    {"label": "Debt", "value": "(300)"}, {"label": "Equity value", "value": "900", "total": True, "emphasis": True}],
    "brackets": [{"label": "Adjustments", "from": 1, "to": 2}]}
LINE = {"kind": "line", "title": "Share price", "x": [f"M{i}" for i in range(12)],
        "series": [{"name": "Price", "values": ["5.00", "5.50", "6.00", "5.80", "6.20", "7.00", "6.50", "6.00",
                                                "6.40", "7.20", "7.50", "7.29"], "area": True}],
        "lines": [{"label": "Offer", "value": "9.00", "emphasis": True}, {"label": "Unaffected", "value": "4.91"}],
        "events": [{"at": 2, "label": "Proposal"}, {"at": 9, "label": "Announcement"}]}
COLUMNS = {"kind": "columns", "title": "Revenue mix", "stacked": True, "categories": ["2024A", "2025E", "2026E"],
           "series": [{"name": "Product", "values": ["400", "450", "500"]},
                      {"name": "Services", "values": ["300", "320", "350"]}], "totals": ["700", "770", "850"]}
RING = {"kind": "ring", "title": "Ownership", "center": {"value": "100%", "label": "Shares"},
        "slices": [{"label": "Founders", "value": "45%", "emphasis": True}, {"label": "Sponsor", "value": "35%"},
                   {"label": "Public", "value": "20%"}]}
TIMELINE = {"kind": "timeline", "title": "Background", "events": [
    {"date": "Jan-25", "title": "First approach", "text": ["Unsolicited letter"]},
    {"date": "Mar-25", "title": "Special Committee formed"},
    {"date": "Jun-25", "title": "Proposal at $9.00", "text": ["Revised twice"], "emphasis": True},
    {"date": "Aug-25", "title": "Merger agreement signed"}]}
FACTS = "1,000 200 300 900 5.00 5.50 6.00 5.80 6.20 7.00 6.50 6.40 7.20 7.50 7.29 9.00 4.91 400 450 500 320 350 700 770 850 45% 35% 20% 100%"


def _deck(*panels):
    return _v2({"layout": "tables", "title": "Charts", "panels": list(panels), "footnotes": [], "source": "Facts"})


@pytest.mark.parametrize("panel", [BRIDGE, LINE, COLUMNS, RING, TIMELINE], ids=lambda p: p["kind"])
@pytest.mark.parametrize("style", [None, "morgan-stanley", "goldman-sachs"])
def test_each_chart_is_one_group_of_native_shapes_in_two_house_styles(tmp_path, panel, style):
    out = tmp_path / "c.pptx"
    render(_deck(panel), out, style=style)
    xml = _slide(out, 1)
    grp = re.search(r'<p:grpSp><p:nvGrpSpPr><p:cNvPr id="\d+" name="' + panel["kind"].title() + r': [^"]*"/>(.*?)</p:grpSp>',
                    xml, re.S)
    assert grp and grp.group(1).count("<p:sp>") >= 4
    assert "<p:pic>" not in xml and "blip" not in xml
    ids = re.findall(r'<p:cNvPr id="(\d+)"', xml)
    assert len(ids) == len(set(ids))                       # shape ids stay unique across the group


def test_charts_are_spec_v2_only(tmp_path):
    spec = copy.deepcopy(EXAMPLE)
    spec["slides"][1]["panels"] = [BRIDGE]
    with pytest.raises(ValueError, match="unknown panel kind"):
        render(spec, tmp_path / "v1.pptx")


def test_bridge_steps_float_from_the_running_total_and_connect(tmp_path):
    out = tmp_path / "b.pptx"
    render(_deck(BRIDGE), out)
    xml = _slide(out, 1)
    ev, cash, debt, eq = (_shape(xml, f"Bridge bar: {n}") for n in ("Enterprise value", "Cash", "Debt", "Equity value"))
    assert cash[1] + cash[3] == pytest.approx(ev[1], abs=2)            # cash rises from EV's top
    assert debt[1] == pytest.approx(cash[1], abs=2)                     # debt falls from the new top
    assert eq[1] == pytest.approx(debt[1] + debt[3], abs=2)             # equity total lands where debt ends
    con = _shape(xml, "Bridge connector 0")
    assert con[1] == pytest.approx(ev[1], abs=2) and con[0] == pytest.approx(ev[0] + ev[2], abs=2)
    assert "(300)" in xml and 'prst="ellipse"' in xml and 'prst="roundRect"' in xml


def test_line_reference_labels_sit_right_of_the_plot_and_events_get_numbered_badges(tmp_path):
    out = tmp_path / "l.pptx"
    render(_deck(LINE), out)
    xml = _slide(out, 1)
    axis = _shape(xml, "Line axis")
    off = _shape(xml, "Reference label: Offer")
    assert off[0] >= axis[0] + axis[2]
    assert "<a:custGeom>" in xml and xml.count('name="Line area: Price"') == 1
    assert _shape(xml, "Badge: 1") and _shape(xml, "Badge: 2") and "Event key 2" in xml


def test_stacked_segments_too_small_for_their_label_raise_unless_labels_are_off(tmp_path):
    tiny = copy.deepcopy(COLUMNS)
    tiny.pop("totals")
    tiny["series"][1]["values"] = ["1", "2", "1"]
    with pytest.raises(ValueError, match="too small for its label"):
        render(_deck(tiny), tmp_path / "t.pptx")
    tiny["series"][1]["labels"] = False
    render(_deck(tiny), tmp_path / "t.pptx")


def test_clustered_labels_that_would_collide_raise(tmp_path):
    crowded = {"kind": "columns", "title": "Peers", "categories": [str(i) for i in range(10)],
               "series": [{"name": f"S{j}", "values": ["$12,345.67"] * 10} for j in range(4)]}
    with pytest.raises(ValueError, match="collide|wider|does not fit"):
        render(_deck(crowded), tmp_path / "x.pptx")


def test_timeline_boxes_alternate_and_point_at_the_band(tmp_path):
    out = tmp_path / "t.pptx"
    render(_deck(TIMELINE), out)
    xml = _slide(out, 1)
    band = _shape(xml, "Timeline band")
    first, second = _shape(xml, "Timeline box: First approach"), _shape(xml, "Timeline box: Special Committee formed")
    assert first[1] + first[3] < band[1] < second[1]
    assert 'prst="homePlate"' in xml and 'tailEnd type="triangle"' in xml and 'headEnd type="triangle"' in xml


def test_check_accepts_the_charts_and_holds_their_numbers_to_receipts():
    spec = _deck(dict(BRIDGE, row=1), dict(LINE, row=2), dict(COLUMNS, row=3), dict(RING, row=3), dict(TIMELINE, row=4))
    assert check(spec, FACTS) == []
    bad = copy.deepcopy(spec)
    bad["slides"][0]["panels"][0]["steps"][1]["value"] = "250"
    probs = check(bad, FACTS)
    assert any("'250'" in p and "no receipt" in p for p in probs)
    assert any("add up to 950" in p for p in probs)


@pytest.mark.parametrize("edit, want", [
    (lambda p: p["steps"][2].update(value="(1,300)"), "falls below zero"),
    (lambda p: p["steps"][1].update(value=200), "number as a string"),
    (lambda p: p["brackets"][0].update(to=9), "outside the steps"),
])
def test_check_bridge_rules(edit, want):
    p = copy.deepcopy(BRIDGE)
    edit(p)
    assert any(want in x for x in check(_deck(p), FACTS + " 1,300"))


def test_check_ring_line_columns_and_rows():
    ring = copy.deepcopy(RING)
    ring["slices"][2]["value"] = "30%"
    assert any("add up to 110%" in x for x in check(_deck(ring), FACTS + " 30%"))
    line = copy.deepcopy(LINE)
    line["events"] = [{"at": 3, "label": "a"}, {"at": 3, "label": "b"}]
    assert any("closer than" in x for x in check(_deck(line), FACTS))
    line["events"] = [{"at": 12, "label": "a"}]
    assert any("`at` index" in x for x in check(_deck(line), FACTS))
    cols = copy.deepcopy(COLUMNS)
    cols["totals"][0] = "710"
    assert any("not the sum" in x for x in check(_deck(cols), FACTS + " 710"))
    assert any("needs a row" in x for x in check(_deck(BRIDGE, RING), FACTS))


@pytest.mark.parametrize("name", sorted(ORACLES))
def test_oracles_pass_check(name):
    o = ORACLES[name]
    assert check({"spec": 2, "deck": {}, "slides": [o["slide"]]}, o["facts"]) == []


@pytest.mark.parametrize("name", sorted(ORACLES))
def test_oracles_render_in_both_house_styles(tmp_path, name):
    o = ORACLES[name]
    for style in o["styles"]:
        render({"spec": 2, "deck": {}, "slides": [o["slide"]]}, tmp_path / f"{style}.pptx", size=o["size"], style=style)


PAYBACK = {"kind": "line", "title": "Cumulative net benefit ($m)", "format": "0.00", "x": ["2027", "2028", "2029", "2030", "2031"],
           "series": [{"name": "Net benefit", "values": ["(1.26)", "(1.22)", "(0.09)", "1.03", "2.16"], "labels": True}]}


def test_labelled_line_points_carry_values_and_a_zero_line_instead_of_an_axis(tmp_path):
    out = tmp_path / "p.pptx"
    render(_deck(PAYBACK), out, style="morgan-stanley")
    xml = _slide(out, 1)
    assert ">(1.26)<" in xml and ">2.16<" in xml and 'name="Line zero"' in xml and "Line tick" not in xml
    assert check(_deck(PAYBACK), "1.26 1.22 0.09 1.03 2.16") == []


def test_a_chart_panel_stacks_under_a_wide_table(tmp_path):
    """Side by side does not fit, so the panels stack; a chart panel has no rows and must not break the stack."""
    wide = {"kind": "table", "title": "Wide", "columns": ["Company"] + [f"FY{y}A revenue growth" for y in range(2015, 2025)],
            "rows": [{"cells": [f"Company {i}"] + ["1,234.5%"] * 10} for i in range(4)]}
    out = tmp_path / "stack.pptx"
    render(_deck(wide, COLUMNS), out)
    xml = _slide(out, 1)
    assert "Table: Wide" in xml and "Columns: " in xml


# --- HOR-r2 vertical-ff: floating range columns (opt-in `range` on a columns panel) ---------------------------
RANGE = {"kind": "columns", "range": True, "title": "", "format": "$0.00",
         "categories": ["52-week range", "Brokers", "DCF"], "basis": ["High / low", "Price per share", "Management"],
         "series": [{"name": "Low", "values": ["3.28", "6.00", "6.80"]}, {"name": "High", "values": ["8.04", "17.00", "9.90"]}],
         "markers": [[{"label": "Current", "value": "8.29"}, {"label": "30-Jan-26", "value": "7.99"}],
                     [{"label": "Broker A", "value": "17.00"}, {"label": "Broker B", "value": "10.00"},
                      {"label": "Broker C", "value": "9.00"}, {"label": "Broker D", "value": "8.50"}], []],
         "lines": [{"label": "Offer price", "value": "8.50", "emphasis": True}]}


def _texts(xml):
    return re.findall(r"<a:t>([^<]*)</a:t>", xml)


def test_range_columns_float_from_low_to_high_with_values_at_both_ends(tmp_path):
    out = tmp_path / "r.pptx"
    render(_deck(RANGE), out)
    xml = _slide(out, 1)
    cols = {n: _shape(xml, f"Range column: {n}") for n in RANGE["categories"]}
    x, y, w, h = cols["Brokers"]
    assert h > cols["DCF"][3] > 0                               # 6.00-17.00 is taller than 6.80-9.90
    assert y < cols["DCF"][1]                                   # and reaches higher
    lo, hi = _shape(xml, "Range low: Brokers"), _shape(xml, "Range high: Brokers")
    assert hi[1] + hi[3] <= y + 1 and lo[1] >= y + h - 1        # high over the column, low under it
    t = _texts(xml)
    assert "$17.00" in t and "$6.00" in t and "$3.28" in t
    assert not [n for n in t if n.strip() in ("$0.00", "$2.00", "$18.00")]   # no axis ticks
    assert "Gridline" not in xml


def test_range_columns_reference_line_is_horizontal_dashed_and_labelled_at_its_left_end(tmp_path):
    out = tmp_path / "r.pptx"
    render(_deck(RANGE), out)
    xml = _slide(out, 1)
    lx, ly, lw, lh = _shape(xml, "Range line: Offer price")
    assert lh == 0 and lw > 0 and 'prstDash val="dash"' in re.search(r'name="Range line: Offer price".*?</p:cxnSp>', xml, re.S).group(0)
    tx, ty, tw, th = _shape(xml, "Range line label: Offer price")
    assert tx + tw <= lx + 1 and ty <= ly <= ty + th             # left of the line, level with it
    assert "$8.50" in _texts(xml)


def test_range_columns_markers_are_diamonds_with_a_key_or_side_labels(tmp_path):
    out = tmp_path / "r.pptx"
    render(_deck(RANGE), out)
    xml = _slide(out, 1)
    assert xml.count('prst="diamond"') >= 6
    assert re.search(r'name="Range key: Current"', xml)          # three or fewer per column: a key
    assert re.search(r'name="Range marker label: Broker B"', xml)  # more: labelled beside the diamond
    from firm_memory import collide
    assert not collide.collisions(xml)


def test_range_columns_check():
    from firm_memory.render_charts import check as ccheck
    assert ccheck(RANGE) == []
    bad = copy.deepcopy(RANGE)
    bad["series"][0]["values"][0] = "9.00"                      # low above high
    assert ccheck(bad)
    bad = copy.deepcopy(RANGE)
    bad["series"] = bad["series"][:1]
    assert ccheck(bad)
