import copy
import re
import zipfile

from firm_memory import render_pptx as rp
from firm_memory.render_pptx import render
from test_render_pptx import EXAMPLE, GRID, _frame, _shape, _slide, _v2

TABLE = {"title": "Build", "kind": "table", "columns": ["$m", "2026E", "2027E"],
         "rows": [{"cells": ["Revenue", "5,722", "6,007"]}, {"cells": ["EBITDA", "1,203", "1,310"]}]}
BULLETS = {"title": "", "kind": "bullets", "rows": [{"cells": ["Control premiums of 40% (median)."]},
                                                    {"cells": ["Take-privates show lower premiums."]}]}


def test_panel_widths_set_the_share_of_a_row(tmp_path):
    panels = [dict(TABLE, row=1, width=0.7), dict(GRID, row=1, width=0.3)]
    render(_v2({"layout": "tables", "title": "DCF", "panels": panels, "footnotes": [], "source": "P"}), tmp_path / "w.pptx")
    xml = _slide(tmp_path / "w.pptx", 1)
    gx, _, _, _ = _frame(xml, "Grid: Implied equity value per share")
    tx, _, _, _ = _frame(xml, "Table: Build")
    avail = rp.CW - 0.3 * rp.EMU_IN
    off = (gx - tx) - (0.7 * avail + 0.3 * rp.EMU_IN)   # the grid's slot starts after the table's 70%
    assert 0 <= off < 0.35 * rp.EMU_IN                    # (its frame sits right of its rotated WACC band)


def test_side_column_spans_every_row_of_a_tables_slide(tmp_path):
    side = {"at": "left", "width": 0.3, "panels": [dict(BULLETS)]}
    panels = [dict(TABLE, row=1), dict(GRID, row=2)]
    render(_v2({"layout": "tables", "title": "P", "panels": panels, "side": side, "footnotes": [], "source": "P"}),
           tmp_path / "s.pptx")
    xml = _slide(tmp_path / "s.pptx", 1)
    bx, by, bw, _ = _shape(xml, "Bullet 0")
    tx, ty, _, _ = _frame(xml, "Table: Build")
    gx, gy, _, _ = _frame(xml, "Grid: Implied equity value per share")
    assert bx + bw < tx and bx + bw < gx and gy > ty


def test_football_field_side_and_below_panels(tmp_path):
    sl = copy.deepcopy(EXAMPLE["slides"][0])
    sl["side"] = {"at": "right", "width": 0.28, "panels": [dict(BULLETS)]}
    render(_v2(sl), tmp_path / "f.pptx")
    xml = _slide(tmp_path / "f.pptx", 1)
    ax, _, aw, _ = _shape(xml, "Axis")
    bx, _, _, _ = _shape(xml, "Bullet 0")
    assert ax + aw < bx
    sl.pop("side")
    sl["below"] = {"height": 0.65, "panels": [dict(TABLE)]}
    render(_v2(sl), tmp_path / "b.pptx")
    xml = _slide(tmp_path / "b.pptx", 1)
    _, ay, _, _ = _shape(xml, "Axis")
    _, ty, _, _ = _frame(xml, "Table: Build")
    assert ty > ay


def test_layout_keys_are_inert_in_v1(tmp_path):
    render(EXAMPLE, tmp_path / "a.pptx")
    spec = copy.deepcopy(EXAMPLE)
    spec["slides"][0]["side"] = {"at": "right", "width": 0.3, "panels": [dict(BULLETS)]}
    spec["slides"][0]["below"] = {"height": 0.6, "panels": [dict(TABLE)]}
    render(spec, tmp_path / "b.pptx")
    assert _slide(tmp_path / "a.pptx", 1) == _slide(tmp_path / "b.pptx", 1)
