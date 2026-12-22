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
