import pytest

from firm_memory import render_charts
from firm_memory.render_pptx import render
from firm_memory.spec import check
from test_render_charts import _deck
from test_render_pptx import _shape, _slide


def panel():
    return dict(kind="columns", title="Revenue", categories=["North", "West", "East"],
                series=[dict(name="Actual", values=["30", "20", "10"])],
                aligned_rows=[dict(label="Growth", values={"East":"n.a.", "North":"8.2%", "West":"(1.2%)"})])


@pytest.mark.parametrize("style", [None, "morgan-stanley", "goldman-sachs"])
def test_aligned_values_use_category_not_insertion_order(tmp_path, style):
    item = panel()
    item["lines"] = [{"label":"Median", "value":"20"}]
    path = tmp_path / "aligned.pptx"
    render(_deck(item), path, style=style)
    xml = _slide(path, 1)
    for category, value in item["aligned_rows"][0]["values"].items():
        name = f"Column detail: Growth / {category}"
        x, y, w, _ = _shape(xml, name)
        cx, cy, cw, ch = _shape(xml, "Column category: " + category)
        assert y >= cy + ch and abs((2*x+w)-(2*cx+cw)) <= 2
        assert f">{value}<" in xml.split(f'name="{name}"')[1].split("</p:sp>")[0]


@pytest.mark.parametrize("bad", [None, [], ["bad"], [{"label":"A","values":{}}],
                                 [{"label":"A","values":{"East":"1","West":"2","North":3}}]])
def test_bad_rows_blocked_at_validation_and_export(tmp_path, bad):
    item = dict(panel(), aligned_rows=bad)
    assert render_charts.check(item)
    with pytest.raises(ValueError):
        render(_deck(item), tmp_path / "bad.pptx")


def test_duplicate_categories_and_misplaced_rows_rejected():
    assert render_charts.check(dict(panel(),categories=["North","East","East"]))
    assert render_charts.check(dict(panel(),range=True))
    assert render_charts.check(dict(panel(),kind="line",x=["1","2","3"]))


def test_detail_values_require_evidence_and_fit(tmp_path):
    assert any("8.2%" in msg for msg in check(_deck(panel()), "10 20 30 1.2%"))
    p = panel()
    p["aligned_rows"][0]["label"] = "Too long " * 100
    with pytest.raises(ValueError):
        render(_deck(p), tmp_path / "wide.pptx")


def test_above_rows_leave_plot_below_and_unknown_placement_is_rejected(tmp_path):
    item = dict(panel(), row_position="above")
    out = tmp_path / "above.pptx"
    render(_deck(item), out)
    xml = _slide(out, 1)
    _, y, _, h = _shape(xml, "Column detail: Growth / North")
    assert y + h < _shape(xml, "Column: Actual North")[1]
    assert render_charts.check(dict(item, row_position="over"))
    assert render_charts.check(dict(item, row_position="below", aligned_rows=[item["aligned_rows"][0]] * 2))


def test_reference_line_excludes_target(tmp_path):
    item = panel()
    ref = dict(label="Peers", value="15", from_category="West")
    item["lines"] = [ref]
    out = tmp_path / "peers.pptx"
    render(_deck(item), out)
    xml = _slide(out, 1)
    x, _, w, _ = _shape(xml, "Columns line: Peers")
    axis, _, width, _ = _shape(xml, "Columns axis")
    assert abs(x - axis - width / 3) < 2
    assert abs(x + w - axis - width) < 2
    ref["from_category"] = "Missing"
    assert render_charts.check(item)
    with pytest.raises(ValueError):
        render(_deck(item), out)
