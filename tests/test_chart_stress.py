"""Stress chart labels inside native groups with identity child transforms."""

import pytest

from firm_memory.collide import collisions
from firm_memory.render_pptx import render
from test_render_charts import _deck
from test_render_pptx import _slide


def _history(count):
    return {
        "kind": "line", "title": "Share price",
        "x": [f"September {i + 1}, 2025" for i in range(count)],
        "series": [{"name": "Stock", "values": [str(20 + i % 3) for i in range(count)]}],
    }


def _chart_xml(tmp_path, panel):
    out = tmp_path / "stress.pptx"
    render(_deck(panel), out)
    return _slide(out, 1)


@pytest.mark.parametrize("count", [8, 9, 15, 16, 17, 22])
def test_dates_keep_both_endpoints_without_overlapping(tmp_path, count):
    panel = _history(count)
    xml = _chart_xml(tmp_path, panel)
    for date in (panel["x"][0], panel["x"][-1]):
        assert f'name="Line x: {date}"' in xml
    assert not collisions(xml)


def test_adjacent_events_keep_both_keys(tmp_path):
    panel = _history(12)
    panel["events"] = [{"at": 4, "label": "Offer revised"}, {"at": 5, "label": "Board met"}]
    xml = _chart_xml(tmp_path, panel)
    assert "Offer revised" in xml and "Board met" in xml
    assert not collisions(xml)


def test_thin_stack_rejects_interior_label(tmp_path):
    panel = {"kind": "columns", "title": "Sales", "categories": ["Q1", "Q2"], "stacked": True,
             "series": [{"name": "Domestic", "values": ["100", "101"]},
                        {"name": "Other", "values": ["1", "1"]}]}
    with pytest.raises(ValueError, match="too small for its label"):
        _chart_xml(tmp_path, panel)


def test_cluster_labels_clear_the_taller_neighbour(tmp_path):
    panel = {"kind": "columns", "title": "Consensus", "format": "$0",
             "categories": ["Year 1", "Year 2", "Year 3"], "row": 1,
             "series": [{"name": "Original", "values": ["1250", "1350", "1450"]},
                        {"name": "Revised", "values": ["1000", "1100", "1200"]}]}
    out = tmp_path / "cluster.pptx"
    from firm_memory.render_pptx import load_style
    style = load_style("morgan-stanley")
    style["body"]["size"] = 0.0204
    style["margin"] = 0.0671
    style["families"] = [["2B63DD", "1942AA"], ["229561", "145E40"]]
    render(_deck(panel, panel, panel), out, size=(820, 615), style=style)
    xml = _slide(out, 1)
    assert xml.count("Column value:") == 18
    assert not collisions(xml)


def test_endpoint_comparison_binds_series_names_to_values(tmp_path):
    p = {"kind": "line", "x": ["First", "Latest"], "format": "$0", "direct": True,
         "series": [{"name": "Alpha", "values": ["230", "194"]},
                    {"name": "Beta", "values": ["155", "139"]}]}
    xml = _chart_xml(tmp_path, p)
    assert "Alpha  $230" in xml and "Beta  $155" in xml
    assert "$194" in xml and "$139" in xml and "Legend" not in xml
    assert not collisions(xml)
    p["series"][0]["values"][0] = "155"
    with pytest.raises(ValueError, match="collide"):
        _chart_xml(tmp_path, p)


def test_endpoint_mode_cannot_hide_intermediate_periods(tmp_path):
    from firm_memory.render_charts import check
    p = dict(_history(3), direct=True)
    assert any("two" in error for error in check(p))
    with pytest.raises(ValueError, match="two"):
        _chart_xml(tmp_path, p)


@pytest.mark.parametrize("title", ["Outlook", "A review of changes in sales and earnings expectations by forecast period"])
def test_divider_tracks_the_last_title_line(tmp_path, title):
    from firm_memory.render_pptx import load_style
    from test_render_pptx import _shape
    style = load_style("morgan-stanley")
    style["rules"] = []
    style["subtitle"].update(rule=["001122", 1], gap=0)
    deck = _deck(_history(5))
    deck["slides"][0].update(title=title, subtitle="Forecasts are rounded")
    out = tmp_path / "heading.pptx"
    render(deck, out, size=(820, 615), style=style)
    xml = _slide(out, 1)
    _, y, _, h = _shape(xml, "Title")
    assert y + h < _shape(xml, "Subtitle rule")[1] < _shape(xml, "Subtitle")[1]
    assert not collisions(xml)


def test_direct_labels_preserve_price_precision_and_names(tmp_path):
    from firm_memory.render_charts import check
    p = {"kind": "line", "x": ["First", "Latest"], "direct": True, "format": "$0",
         "axis": {"min": 21, "max": 21.5, "step": .1},
         "series": [{"name": 'Fund "A"', "values": ["21.01", "21.49"]},
                    {"name": "Fund B", "values": ["21.49", "21.01"]}]}
    assert any("precision" in problem for problem in check(p))
    with pytest.raises(ValueError, match="precision"):
        _chart_xml(tmp_path, p)
    p["format"] = "$0.00"
    assert not check(p)
    xml = _chart_xml(tmp_path, p)
    assert not collisions(xml)
    assert 'Fund B  $21.49' in xml and '$21.01  Fund B' in xml
    for invalid in (' Fund  "A" ', ' '):
        p["series"][1]["name"] = invalid
        assert check(p)
        with pytest.raises(ValueError, match="names"):
            _chart_xml(tmp_path, p)


def test_direct_default_scale_separates_nearby_forecasts(tmp_path):
    p = {"kind": "line", "x": ["First", "Latest"], "direct": True, "format": "$0",
         "series": [{"name": name, "values": [str(a), str(a - 3)]}
                    for name, a in [("A", 998), ("B", 999), ("C", 1000)]]}
    xml = _chart_xml(tmp_path, p)
    assert xml.count("Line value:") == 6 and not collisions(xml)


def test_pale_series_uses_darker_family_for_direct_labels(tmp_path):
    from firm_memory.render_pptx import load_style
    style = load_style("morgan-stanley")
    style["families"] = [["9EBEFF", "23427A"]]
    p = {"kind": "line", "x": ["First", "Latest"], "direct": True,
         "series": [{"name": "Plan", "values": ["50", "40"]}]}
    out = tmp_path / "contrast.pptx"
    render(_deck(p), out, style=style)
    xml = _slide(out, 1)
    for name in ("Line value: Plan 0", "Line value: Plan 1"):
        assert "23427A" in xml.split(f'name="{name}"')[1].split("</p:sp>")[0]
