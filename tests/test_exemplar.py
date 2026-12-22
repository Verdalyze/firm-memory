import json

from test_style_extract import H, W, _bmp, _rect

from firm_memory import compose as cp
from firm_memory import exemplar as ex
from firm_memory import render_pptx as rp
from firm_memory import style_extract as se

SIZE = (1056, 816)


def _table(px, x0, y0, rows, cols=4, pitch=16, band=None):
    if band:
        _rect(px, x0, y0 - 22, x0 + 110 * cols, y0 - 4, band)
    for k in range(rows):
        for c in range(cols):
            for i in range(5):
                _rect(px, x0 + c * 110 + i * 9, y0 + k * pitch, x0 + c * 110 + i * 9 + 3, y0 + k * pitch + 8, (0, 0, 0))


def _two_panels(px):
    for i in range(30):                                   # title stems
        _rect(px, 200 + i * 14, 60, 206 + i * 14, 84, (0, 40, 120))
    _table(px, 60, 200, 10, band=(13, 62, 102))           # a table with a navy header band, 4 columns 60 px apart
    _table(px, 60, 480, 8)                                # a second table 130 px lower: its own panel


def test_layout_cuts_panels_at_wide_bands_and_keeps_table_columns_together(tmp_path):
    lay = se.measure_layout(_bmp(tmp_path / "a.bmp", _two_panels))
    assert len(lay["boxes"]) == 2
    top, low = lay["boxes"]
    assert abs(top["x"] - 0.06) < 0.01 and abs(top["w"] - 0.44) < 0.02     # the band and four columns, one box
    assert top["kind"] == "table" and len(top["columns"]) == 4 and top["lines"] == 10
    assert abs(top["pitch"] - 16 / H) < 0.002
    assert top["header"] and top["header"]["fill"] == "0D3E66"
    assert low["header"] is None and low["y"] > top["y"] + top["h"]


def test_frame_takes_the_header_band_and_pitch_from_the_page(tmp_path):
    fr = ex.frame(_bmp(tmp_path / "a.bmp", _two_panels))
    assert fr["profile"]["table"]["header_fill"] == "0D3E66" and fr["profile"]["table"]["header_color"] == "FFFFFF"
    assert len(fr["boxes"]) == 2 and fr["body"][1] <= fr["boxes"][0]["y"]
    assert fr["profile"]["notes"]["size"] <= 0.85 * fr["profile"]["body"]["size"] + 1e-9
    assert "font" not in fr["profile"] or isinstance(fr["profile"]["font"], str)   # typeface fields are not set


def test_retrieve_prefers_kin_roles_then_nearest_page():
    cands = [("b/p05.jpg", {"slide_type": "ownership summary", "chart_types": ["ownership table"]}),
             ("b/p20.jpg", {"slide_type": "trading comps", "chart_types": ["comps table"]}),
             ("b/p29.jpg", {"slide_type": "trading comps", "chart_types": ["comps table"]}),
             ("b/p12.jpg", {"slide_type": "valuation summary", "chart_types": ["valuation summary table"]})]
    got = ex.retrieve("precedent transactions", cands, "b/p22.jpg")
    assert got[:3] == ["b/p20.jpg", "b/p29.jpg", "b/p12.jpg"]
    assert ex.retrieve("football field", cands, "b/p22.jpg")[0] == "b/p12.jpg"


def _slide(rows=6, panels=1):
    tab = lambda t, n: {"kind": "table", "title": t, "columns": ["Company", "EV", "Multiple"],
                        "rows": [{"cells": [f"Peer {i}", f"{100 + i}", f"{8 + i}.0x"]} for i in range(n)]}
    return {"layout": "tables", "title": "Selected Companies", "subtitle": "", "source": "Company filings.",
            "footnotes": [], "panels": [tab(f"Panel {k}", rows) for k in range(panels)]}


def _frame(boxes):
    prof = se.renderable({"slug": "t", "schema": 1, "notes": {"x1": 0.8}}, base="neutral")   # clear of the page number
    return {"profile": prof, "boxes": boxes, "body": ex._union(boxes), "size": SIZE, "exemplar": "x"}


def test_assign_merges_spare_boxes_and_keeps_panel_order():
    boxes = [{"x": 0.05, "y": 0.2, "w": 0.9, "h": 0.3}, {"x": 0.05, "y": 0.55, "w": 0.4, "h": 0.3},
             {"x": 0.55, "y": 0.55, "w": 0.4, "h": 0.3}]
    one = ex.assign(_slide(panels=1), _frame(boxes))["frame"]
    assert len(one["boxes"]) == 1 and one["boxes"][0]["panels"] == [0]
    assert abs(one["boxes"][0]["h"] - 0.65) < 1e-6                         # the three boxes merged into their union
    four = ex.assign(_slide(panels=4), _frame(boxes))["frame"]
    assert [b["panels"] for b in four["boxes"]] in ([[0, 1], [2], [3]], [[0], [1], [2, 3]], [[0], [1, 2], [3]])
    assert sorted(i for b in four["boxes"] for i in b["panels"]) == [0, 1, 2, 3]


def test_frame_draws_each_panel_inside_its_box(tmp_path):
    fr = _frame([{"x": 0.1, "y": 0.3, "w": 0.35, "h": 0.4}, {"x": 0.55, "y": 0.3, "w": 0.35, "h": 0.4}])
    sl = ex.assign(_slide(panels=2), fr)
    out = tmp_path / "f.pptx"
    rp.render({"spec": 2, "deck": {"firm": ex.FIRM}, "slides": [sl]}, out, SIZE, style=fr["profile"])
    m = cp.read(out)
    tabs = sorted((e for e in m["body"] if e[0] == "graphicFrame"), key=lambda e: e[2])
    assert len(tabs) == 2
    for e, b in zip(tabs, fr["boxes"]):
        assert b["x"] - 0.005 <= e[2] / m["W"] and (e[2] + e[4]) / m["W"] <= b["x"] + b["w"] + 0.005
        assert b["y"] - 0.005 <= e[3] / m["H"] and (e[3] + e[5]) / m["H"] <= b["y"] + b["h"] + 0.005


def test_frame_key_is_ignored_by_spec_v1_and_absent_by_default(tmp_path):
    sl = _slide()
    a, b = tmp_path / "a.pptx", tmp_path / "b.pptx"
    v1 = {"spec": 1, "deck": {}, "slides": [sl]}
    rp.render(v1, a, SIZE)
    rp.render({**v1, "slides": [dict(sl, frame={"body": [0.3, 0.5, 0.3, 0.2]})]}, b, SIZE)
    assert cp.read(a)["xml"] == cp.read(b)["xml"]


def test_pour_sends_rows_a_box_cannot_hold_to_a_continuation_page():
    fr = _frame([{"x": 0.05, "y": 0.2, "w": 0.9, "h": 0.25}])
    res = ex.pour(_slide(rows=30), fr)
    assert res["ok"] and len(res["pages"]) >= 2 and "continuation" in res["log"]
    rows = [r["cells"][0] for p in res["pages"] for q in p["panels"] for r in q["rows"]]
    assert rows == [f"Peer {i}" for i in range(30)]                        # every row once, in order
    assert res["pages"][1]["title"].endswith("(cont'd)")
    assert res["pages"][1]["panels"][0]["columns"] == ["Company", "EV", "Multiple"]   # header repeated


def test_pour_drops_rows_with_a_note_only_when_no_further_page_is_allowed():
    fr = _frame([{"x": 0.05, "y": 0.2, "w": 0.9, "h": 0.25}])
    sl = _slide(rows=30)
    sl["panels"][0]["rows"].append({"cells": ["Median", "115", "22.0x"], "style": "subtotal"})
    res = ex.pour(sl, fr, max_pages=1)
    assert res["ok"] and len(res["pages"]) == 1
    page = res["pages"][0]
    assert page["panels"][0]["rows"][-1]["cells"][0] == "Median"           # the summary row survives
    kept = len(page["panels"][0]["rows"]) - 1
    assert any(f"{30 - kept} further rows" in n for n in page["footnotes"])


def test_notes_push_the_body_up_and_overlong_notes_move_to_a_notes_page():
    fr = _frame([{"x": 0.05, "y": 0.2, "w": 0.9, "h": 0.72}])
    sl = dict(_slide(rows=5), footnotes=[f"({i}) " + "A long qualification about the basis of the figures shown. " * 3
                                         for i in range(1, 5)])
    res = ex.pour(sl, fr)
    box = res["pages"][0]["frame"]["boxes"][0]
    assert res["ok"] and box["y"] + box["h"] < 0.92                        # clipped above the notes block
    many = dict(sl, footnotes=sl["footnotes"] * 6)
    res = ex.pour(many, fr)
    assert res["ok"] and any("notes moved" in x for x in res["log"])
    moved = [r["cells"][0] for r in res["pages"][-1]["panels"][0]["rows"]]
    assert res["pages"][0]["footnotes"] + moved == many["footnotes"]       # nothing lost


def test_heading_that_does_not_fit_is_split_at_its_dash():
    sl = dict(_slide(), title="Implied Value per Share of Class A Common Stock – Discounted Cash Flow Analysis")
    got = ex._heading(sl, "text does not fit 9.28in x 0.35in: 'Implied Value per Share of Class A Common St")
    assert got["title"] == "Implied Value per Share of Class A Common Stock"
    assert got["subtitle"] == "Discounted Cash Flow Analysis"
    assert ex._heading(sl, "table 'x' does not fit its panel") is None


def test_paginate_reports_pages_that_pass_the_strict_rules():
    res = ex.paginate(_slide(rows=14), None, SIZE)
    assert set(res) == {"pages", "log", "ok"} and len(res["pages"]) >= 1
    assert res["ok"] == all(ex.valid(p, None, SIZE)[0] for p in res["pages"])


def test_describe_states_each_box_as_limits():
    fr = _frame([{"x": 0.05, "y": 0.2, "w": 0.9, "h": 0.3}, {"x": 0.05, "y": 0.55, "w": 0.4, "h": 0.3}])
    text = ex.describe(fr)
    assert "Box 1 (full width" in text and "Box 2 (left 40%" in text and "continuation page" in text
    assert json.dumps(ex.capacity(fr["boxes"][0], fr["profile"], SIZE))


def test_framed_body_never_starts_above_the_heading(tmp_path):
    fr = _frame([{"x": 0.05, "y": 0.02, "w": 0.9, "h": 0.6}])           # a box measured above where the title ends
    sl = ex.assign(_slide(), fr)
    out = tmp_path / "f.pptx"
    rp.render({"spec": 2, "deck": {"firm": ex.FIRM}, "slides": [sl]}, out, SIZE, style=fr["profile"])
    els = {e[1]: e for e in cp.elements(cp.read(out)["xml"])}
    title = els["Title"]
    assert min(e[3] for n, e in els.items() if n.startswith(("Panel title", "Table"))) >= title[3] + title[5]


def test_a_long_title_is_split_before_the_notes_floor_is_measured():
    fr = _frame([{"x": 0.05, "y": 0.25, "w": 0.9, "h": 0.68}])
    long = "Selected Public Companies Analysis of Enterprise Value Multiples – " + "Peer Set Reviewed by the Committee " * 4
    sl = dict(_slide(rows=4), title=long, footnotes=["(1) " + "A qualification about the basis shown. " * 6] * 3)
    res = ex.pour(sl, fr)
    box = res["pages"][0]["frame"]["boxes"][0]
    assert res["ok"] and res["pages"][0]["title"] == "Selected Public Companies Analysis of Enterprise Value Multiples"
    assert box["y"] + box["h"] < 0.9                                     # still clipped above the notes
