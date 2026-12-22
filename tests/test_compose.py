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


from firm_memory import compose as cp

MS19_LIKE = {"layout": "tables", "title": "Precedent transactions", "footnotes": ["Note"], "source": "Filings",
             "panels": [dict(BULLETS),
                        {"title": "Premiums paid in precedent transactions", "kind": "table",
                         "columns": ["Announcement date", "Target", "Acquiror", "Aggregate value ($m)",
                                     "1-day prior premium", "Unaffected premium"],
                         "rows": [{"cells": [f"1{i}-Mar-2{i}", f"Hospitality Target Holdings {i}",
                                             f"Global Leisure Acquiror Partners {i}", f"{1000 + 37 * i:,}",
                                             f"{30 + i}%", f"{40 + i}%"]} for i in range(16)]},
                        {"title": "Take-privates", "kind": "table", "columns": ["", "1-day prior", "Unaffected"],
                         "rows": [{"cells": [s, f"{20 + i}%", f"{30 + i}%"]}
                                  for i, s in enumerate(["Bottom quartile", "Average", "Median", "Top quartile"])]},
                        {"title": "Implied share price", "kind": "table",
                         "columns": ["", "Share price", "Low premium", "High premium", "Low", "High"],
                         "rows": [{"cells": ["Unaffected share price", "$4.91", "30%", "60%", "$6.38", "$7.86"]},
                                  {"cells": ["Adjusted unaffected price", "$5.16", "30%", "60%", "$6.71", "$8.26"]}]}]}


def _texts(sl):
    return sorted(t for t in cp_strings(sl) if t)


def cp_strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for k, v in node.items():
            if k not in ("row", "width", "at", "height", "layout", "kind"):
                yield from cp_strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from cp_strings(v)


def test_candidates_keep_every_piece_of_content():
    base = _texts(MS19_LIKE)
    cands = cp.candidates(MS19_LIKE)
    assert len(cands) > 5
    for fam, c in cands:
        assert _texts(c) == base, fam


def test_compose_returns_diverse_valid_layouts_best_first():
    assert len(cp.compose(MS19_LIKE, style="morgan-stanley", k=4)["picked"]) >= 1
    res = cp.compose(MS19_LIKE, style="morgan-stanley", k=4, limits=cp.RELAXED)
    picked = res["picked"]
    assert 2 <= len(picked) <= 4
    assert picked[0]["score"] == max(p["score"] for p in picked)
    for i, a in enumerate(picked):
        for b in picked[i + 1:]:
            assert cp.distance(a["desc"], b["desc"]) >= 0.12
    for p in picked:
        assert set(cp.WEIGHTS) <= set(p["terms"])


def test_hard_constraints_reject_type_below_the_floor():
    m = cp.measure(cp.candidates(MS19_LIKE)[0][1], style="morgan-stanley")
    total, why = cp.score(m, "morgan-stanley", min_pt=7.0, **cp.RELAXED)
    assert total is not None, why
    total, why = cp.score(m, "morgan-stanley", min_pt=40, **cp.RELAXED)
    assert total is None and "below" in why


def test_a_side_column_can_start_below_the_first_rows(tmp_path):
    """Citi p14: the build runs full width; the bridge sits right of the 2x2 grids under it."""
    side = {"at": "right", "width": 0.3, "from": 2, "divider": True, "panels": [dict(TABLE, title="Bridge")]}
    panels = [dict(TABLE, row=1)] + [dict(GRID, row=2 + i // 2, title=f"Grid {i}") for i in range(4)]
    render(_v2({"layout": "tables", "title": "P", "panels": panels, "side": side, "footnotes": [], "source": "P"}),
           tmp_path / "f.pptx")
    xml = _slide(tmp_path / "f.pptx", 1)
    tx, ty, tcols, trs = _frame(xml, "Table: Build")
    trows = [int(v) for v in re.findall(r'<a:tr h="(\d+)"', trs)]
    bx, by, bcols, _ = _frame(xml, "Table: Bridge")
    gx, gy, gcols, _ = _frame(xml, "Grid: Grid 1")
    assert sum(tcols) > 0.9 * rp.CW                                  # the build is not squeezed by the side column
    assert by > ty + sum(trows) and bx > gx + sum(gcols)              # the bridge: under the build, right of the grids
    dx, dy, _, _ = _shape(xml, "Side divider")
    assert gx + sum(gcols) < dx < bx and dy > ty + sum(trows)


def test_a_football_field_that_only_fits_in_horizontal_bands_is_measured_in_them(monkeypatch):
    real = rp.render

    def picky(spec, out, size, style=None, **opts):
        if not opts.get("horizontal_bands"):
            raise ValueError("text does not fit: rotated group label")
        return real(spec, out, size, style=style, **opts)

    monkeypatch.setattr(cp.rp, "render", picky)
    sl = {"layout": "football_field", "title": "Valuation summary", "axis": {"min": "10", "max": "30", "step": "5"},
          "lines": [], "footnotes": [], "source": "",
          "groups": [{"name": "Methods", "rows": [{"label": "DCF", "basis": "", "low": "12", "high": "20"}]}]}
    m = cp.measure(sl, style="morgan-stanley")
    assert "error" not in m and m["opts"] == {"horizontal_bands": True}


# --- wave 3 K: clearly different variants -------------------------------------------------------------------------

EV_BRIDGE = {"title": "Firm value adjustments", "kind": "labelled",
             "rows": [{"cells": ["Firm value", "$1,618"]}, {"cells": ["(-) Debt", "(537)"]},
                      {"cells": ["(+) Cash", "46"]}, {"cells": ["Less: NOLs written off", "13"]},
                      {"cells": ["Equity value", "$1,114"]}, {"cells": ["Implied value per share", "$12.41"]}]}
PROJ = {"title": "Projections ($m)", "kind": "table", "columns": ["", "2026E", "2027E", "2028E"],
        "rows": [{"cells": ["Revenue", "$1,545", "1,742", "1,971"]}, {"cells": ["EBITDA", "275", "358", "423"]},
                 {"cells": ["% margin", "17.8%", "20.6%", "21.5%"]}, {"cells": ["(-) Capex", "(101)", "(108)", "(118)"]}]}


def _nums(node):
    return sorted(re.sub(r"[$(),]", "", t) for t in cp_strings(node) if re.search(r"\d", t))


def test_a_split_change_is_the_same_layout_and_a_new_arrangement_is_not():
    cands = dict(cp.candidates(MS19_LIKE))
    sig = lambda sl: cp.signature(cp.measure(sl, style="morgan-stanley"))
    wide = copy.deepcopy(cands["rows112"])
    narrow = copy.deepcopy(wide)
    for p in narrow["panels"]:
        if p.get("row") == 3:
            p["width"] = 0.4 if p["title"] == "Take-privates" else 0.6
    same, _ = cp.difference(sig(wide), sig(narrow))
    rail = next(c for f, c in cp.candidates(MS19_LIKE) if f.endswith("notes-left")
                and "error" not in cp.measure(c, style="morgan-stanley"))
    other, terms = cp.difference(sig(wide), sig(rail))
    assert same < cp.DISTINCT <= other and terms["family"] == 1.0


def test_a_bridge_redraw_keeps_every_number_and_adds_up():
    from firm_memory import render_charts as rc
    got = cp.as_bridge(EV_BRIDGE)
    bridge, rest = got
    assert bridge["kind"] == "bridge" and not rc.check(bridge)
    assert [s["value"] for s in bridge["steps"]] == ["$1,618", "(537)", "46", "(13)", "$1,114"]  # "Less" drawn as a fall
    assert [r["cells"] for r in rest["rows"]] == [["Implied value per share", "$12.41"]]
    assert sorted(n for n in _nums(got) if n != "0") == _nums(EV_BRIDGE)  # "0" is the label format
    assert cp.as_bridge(dict(EV_BRIDGE, rows=EV_BRIDGE["rows"][:2])) is None          # one item is not a bridge
    shares = {"title": "Shares", "kind": "labelled", "rows": [{"cells": ["Basic", "26.2"]}, {"cells": ["Plus: RSUs", "1.3"]},
                                                              {"cells": ["Plus: PSUs", "1.1"]}, {"cells": ["Total", "28.6"]}]}
    assert cp.as_bridge(shares)[0]["format"] == "0.0"                                 # labels keep one decimal
    tiny = copy.deepcopy(shares)
    tiny["rows"][1]["cells"][1], tiny["rows"][2]["cells"][1], tiny["rows"][3]["cells"][1] = "0.3", "0.1", "26.6"
    assert cp.as_bridge(tiny) is None                                     # items moving the total by 5% draw no bridge


def test_a_projections_redraw_charts_the_headline_rows_and_keeps_the_rest():
    chart, rest = cp.as_columns(PROJ)
    assert chart["kind"] == "columns" and [s["name"] for s in chart["series"]] == ["Revenue", "EBITDA"]
    assert chart["categories"] == ["2026E", "2027E", "2028E"]
    assert [r["cells"][0] for r in rest["rows"]] == ["% margin", "(-) Capex"] and rest["columns"] == PROJ["columns"]
    assert set(_nums([chart, rest])) - {"0"} == set(_nums(PROJ))  # "0" is the label format
    assert cp.as_columns(dict(PROJ, columns=["", "Low", "Mid", "High"])) is None       # not periods


def test_a_slides_own_side_column_is_never_replaced():
    sl = dict(MS19_LIKE, side={"at": "right", "width": 0.3, "panels": [dict(TABLE, row=1)]})
    for fam, c in cp.candidates(sl):
        assert c["side"]["panels"][0]["title"] == "Build", fam


def test_distinct_picks_are_strict_valid_and_clearly_different():
    sl = {"layout": "tables", "title": "DCF", "footnotes": [], "source": "Model",
          "panels": [dict(PROJ), dict(EV_BRIDGE), dict(BULLETS, title="Commentary")]}
    res = cp.distinct(sl, style="morgan-stanley", size=(1056, 816), k=4)
    picked = res["picked"]
    assert len(picked) >= 2
    for i, a in enumerate(picked):
        for b in picked[i + 1:]:
            assert cp.difference(a["sig"], b["sig"])[0] >= cp.DISTINCT
    for p in picked:
        total, why = cp.score(cp.measure(p["slide"], "morgan-stanley"), "morgan-stanley", 7.0, p["slide"], **cp.STRICT)
        assert total is not None, why
        assert set(_nums(cp._all_panels(p["slide"]))) - {"0"} == set(_nums(sl["panels"]))  # the same numbers
    assert {p["form"] for p in picked} - {"as written"}  # a redrawn form of the same numbers is among them


def test_a_text_collision_is_a_hard_rule(monkeypatch):
    m = cp.measure(cp.candidates(MS19_LIKE)[0][1], style="morgan-stanley")
    assert cp.score(m, "morgan-stanley", **cp.RELAXED)[0] is not None
    monkeypatch.setattr(cp.collide, "collisions", lambda xml: [("line", "Value: 12", "Axis")])
    total, why = cp.score(m, "morgan-stanley", **cp.RELAXED)
    assert total is None and why.startswith("collision")


def test_compose_with_min_diff_returns_no_near_duplicates():
    picked = cp.compose(MS19_LIKE, style="morgan-stanley", k=4, limits=cp.RELAXED, min_diff=cp.DISTINCT)["picked"]
    for i, a in enumerate(picked):
        for b in picked[i + 1:]:
            assert cp.difference(a["sig"], b["sig"])[0] >= cp.DISTINCT


def test_strict_y1_is_opt_in_and_counts_text_inside_a_table(monkeypatch):
    m = cp.measure(cp.candidates(MS19_LIKE)[0][1], style="morgan-stanley")
    assert cp.score(m, "morgan-stanley", **cp.RELAXED) == cp.score(m, "morgan-stanley", **cp.RELAXED, tables=False)
    real = cp.collide.collisions
    monkeypatch.setattr(cp.collide, "collisions", lambda xml, tables=False: [("table", "Notes", "Table: x")] if tables else real(xml))
    assert cp.score(m, "morgan-stanley", **cp.RELAXED)[0] is not None
    total, why = cp.score(m, "morgan-stanley", **dict(cp.RELAXED, tables=True))
    assert total is None and why.startswith("collision: table")
    assert cp.CALIBRATIONS["strict"] is cp.STRICT and cp.STRICT_Y1["tables"]


def _two_blocks(gap_top, gap_bottom, last_bottom, floor, H=1200):
    """A measured page with two tables: rows 0..gap_top and gap_bottom..last_bottom, notes at `floor`."""
    t = lambda name, y, h: ("graphicFrame", f"Table: {name}", 0, y, 1000, h, [9.0])
    return {"W": 1000, "H": H, "xml": "", "floor": floor,
            "body": [t("A", 0, gap_top), t("B", gap_bottom, last_bottom - gap_bottom)]}


def test_band_positions_tell_a_gap_between_exhibits_from_space_above_the_notes(monkeypatch):
    monkeypatch.setattr(cp.collide, "collisions", lambda xml, tables=False: [])
    mid = cp.rule_values(_two_blocks(300, 600, 1000, 1100))
    assert [b[0] for b in mid["bands"]] == ["mid"] and 0.24 < mid["bands"][0][2] < 0.31
    tail = cp.rule_values(_two_blocks(300, 330, 650, 1100))
    assert [b[0] for b in tail["bands"]] == ["tail"] and tail["bands"][0][2] > 0.3
    # gap: a mid band over max_mid fails; the same height above the notes passes; STRICT fails both
    assert cp.score(_two_blocks(300, 600, 1000, 1100), **cp.GAP)[1].startswith("orphan band (mid)")
    assert cp.score(_two_blocks(300, 330, 830, 1100), **cp.GAP)[0] is not None
    assert cp.score(_two_blocks(300, 330, 830, 1100), **cp.STRICT)[0] is None
    assert cp.CALIBRATIONS["gap"] is cp.GAP


def test_convention_advice_is_opt_in_and_never_rejects():
    plain = cp.compose(MS19_LIKE, style="morgan-stanley", k=2, limits=cp.RELAXED)
    advised = cp.compose(MS19_LIKE, style="morgan-stanley", k=2, limits=cp.RELAXED, conventions=True)
    assert [p["slide"] for p in plain["picked"]] == [p["slide"] for p in advised["picked"]]
    assert "advice" not in plain["picked"][0]
    assert set(advised["picked"][0]["advice"]) == {"formats", "source_units", "palette", "alignment"}


# --- wave 5 AD: give free vertical space out instead of rejecting it ------------------------------------------------

SHORT = {"layout": "tables", "title": "Discounted cash flow", "source": "Filings", "panels": [dict(PROJ, row=1)]}


def test_a_content_top_shows_space_pushed_under_the_heading_as_a_lead_band(monkeypatch):
    monkeypatch.setattr(cp.collide, "collisions", lambda xml, tables=False: [])
    m = _two_blocks(300, 330, 830, 1100)
    m["body"] = [(t, n, x, y + 250, w, h, s) for t, n, x, y, w, h, s in m["body"]]
    assert [b[0] for b in cp.rule_values(m)["bands"]] == []
    assert [b[0] for b in cp.rule_values(m, top=0)["bands"]] == ["lead"]


def test_distribute_gives_a_short_pages_space_out_without_breaking_a_rule():
    for style in ("citi", None):
        first = cp.rule_values(cp.measure(SHORT, style), SHORT, None, True)
        b = cp.distribute(SHORT, style)
        after = cp.rule_values(b["m"], b["slide"], None, True, b["top"])
        assert b["step"] != "as drawn" and b["excess"] < cp._excess(first["bands"], cp.BALANCE)
        assert not after["hits"] and after["min_pt"] >= first["min_pt"]
        house = cp._house_pt(rp.load_style(style) if style else None, (1056, 816))
        assert max(x for e in after["soft"]["frames"] for x in e[6]) <= house
        assert {p for p, _, _ in after["bands"]} <= {"lead", "tail"}  # centred: space split above and below


def test_distribute_leaves_a_page_within_the_limits_as_drawn():
    tall = dict(PROJ, rows=PROJ["rows"] * 7, row=1)
    sl = {"layout": "tables", "title": "Projections", "panels": [tall]}
    b = cp.distribute(sl, "morgan-stanley")
    assert b["step"] == "as drawn" and b["slide"] is sl and b["style"] == "morgan-stanley" and b["excess"] == 0


def test_balance_is_opt_in_and_a_pick_carries_the_style_it_is_drawn_in():
    lim = dict(cp.RELAXED, max_stretch=9)
    plain = cp.compose(SHORT, style="citi", k=1, limits=lim)
    bal = cp.compose(SHORT, style="citi", k=1, limits=lim, balance=True)
    assert not plain["picked"] and plain["rejected"] == {"orphan": 1}  # 3/4 of the page empty under the table
    p = bal["picked"][0]
    assert isinstance(p["style"], dict) and p["slide"]["frame"]
    assert "style" not in cp.compose(SHORT, style="citi", k=1, limits=dict(lim, max_band=0.9))["picked"][0]


def test_balance_stretch_never_centres():
    b = cp.distribute(SHORT, "citi", tighten=())
    assert not b["step"].startswith("tighten") and not b["slide"].get("frame")
    lim = dict(cp.RELAXED, max_stretch=9)
    picks = cp.compose(SHORT, style="citi", k=1, limits=dict(lim, max_band=0.9), balance="stretch")["picked"]
    assert picks and not picks[0]["slide"].get("frame")


# --- HOR-r3 dense compose (opt-in): a commentary column beside a strip or reference group; side over first row ---
def _ff_with_side():
    from test_render_pptx import STRIP
    sl = copy.deepcopy(EXAMPLE["slides"][0])
    sl["strip"] = copy.deepcopy(STRIP)
    sl["side"] = {"at": "right", "width": 0.28, "panels": [dict(BULLETS, title="Methodology", row=1)]}
    return sl


def test_dense_candidates_keep_a_football_fields_own_side_beside_its_strip_and_reference_group():
    from collections import Counter
    sl = _ff_with_side()
    own = Counter(_texts({"p": sl["side"]["panels"]}))
    plain, dense = cp.candidates(sl), cp.candidates(sl, dense=True)
    assert [f for f, _ in plain] == [f for f, _ in dense]  # the same arrangements
    assert any(own - Counter(_texts(c)) for _, c in plain)  # today the own column can be replaced
    for (fam, c0), (_, c) in zip(plain, dense):
        assert not Counter(_texts(c0)) - Counter(_texts(c)), fam  # nothing the plain candidate shows is lost
        assert not own - Counter(_texts(c)), fam  # and the own column is always there, on top
        assert c["side"]["panels"][0]["title"] == "Methodology", fam
        assert [p.get("row") for p in c["side"]["panels"]] == list(range(1, len(c["side"]["panels"]) + 1)), fam


def test_dense_candidates_without_an_own_side_are_unchanged():
    sl = copy.deepcopy(EXAMPLE["slides"][0])
    assert cp.candidates(sl, dense=True) == cp.candidates(sl)
    assert cp.candidates(MS19_LIKE, dense=True) == cp.candidates(MS19_LIKE)


def test_dense_ranges_table_keeps_the_side_column():
    sl = _ff_with_side()
    (tag, plain), = cp.redrawn(sl, wide=True)
    assert "side" not in plain
    (tag, dense), = cp.redrawn(sl, wide=True, dense=True)
    assert dense["side"] == sl["side"] and dense["layout"] == "tables"


def test_a_lone_first_row_of_short_bullets_is_a_notes_row():
    rows = lambda n: [dict(copy.deepcopy(BULLETS), row=1), dict(TABLE, row=2)][:n]
    assert cp.notes_row({"layout": "tables", "panels": rows(2)})
    assert not cp.notes_row({"layout": "tables", "panels": rows(1)})  # nothing under it
    beside = [dict(BULLETS, row=1), dict(TABLE, row=1), dict(GRID, row=2)]
    assert not cp.notes_row({"layout": "tables", "panels": beside})  # shares its row
    long = dict(BULLETS, row=1, rows=[{"cells": ["x" * 200]}])
    assert not cp.notes_row({"layout": "tables", "panels": [long, dict(TABLE, row=2)]})  # wraps: not short


def test_prefer_side_drops_notes_rows_only_when_another_layout_is_valid():
    a = {"slide": {"layout": "tables", "panels": [dict(BULLETS, row=1), dict(TABLE, row=2)]}, "score": 0.9}
    b = {"slide": {"layout": "tables", "panels": [dict(TABLE, row=1)],
                   "side": {"at": "left", "width": 0.3, "panels": [dict(BULLETS, row=1)]}}, "score": 0.5}
    assert cp._prefer_side([a, b]) == [b]
    assert cp._prefer_side([a]) == [a]
