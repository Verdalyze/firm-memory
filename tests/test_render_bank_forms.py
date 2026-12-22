"""Swarm D: bank page forms the anatomy found missing (docs/research/2026-12-23-swarm-d-renderer.md).
Every feature is opt-in: a spec v2 field or a house-style field."""
import copy
import re

import pytest

from firm_memory.render_pptx import render
from test_render_pptx import EXAMPLE, STYLE, _frame, _shape, _slide, _v2

BUILD = {"title": "Build", "kind": "table", "columns": ["$ in millions", "2026E", "2027E"], "row": 1,
         "rows": [{"cells": ["Total Revenue", "$5,722", "$6,007"], "style": "highlight"},
                  {"cells": ["% Growth", "", "5.0%"]},
                  {"cells": ["(-) Stock-Based Compensation", "(21)", "(23)"]},
                  {"cells": ["(+) Distributions", "55", "58"]},
                  {"cells": ["% Margin", "9.3%", "9.9%"], "style": "subtotal"}]}


def _tables(*panels, **extra):
    return _v2({"layout": "tables", "title": "DCF", "panels": list(panels), "footnotes": [], "source": "P", **extra})


def _cell(xml, text):
    return re.search(rf'<a:tc>(?:(?!</a:tc>).)*?>{re.escape(text)}</a:t>.*?</a:tc>', xml, re.S).group(0)


def test_ratio_rows_are_italic_and_indented_and_an_explicit_style_wins(tmp_path):
    out = tmp_path / "r.pptx"
    render(_tables(BUILD), out)
    xml = _slide(out, 1)
    growth = _cell(xml, "% Growth")
    assert 'i="1"' in growth and re.search(r'<a:pPr algn="l" marL="\d+"', growth)
    assert 'i="1"' in _cell(xml, "5.0%")
    assert 'i="0"' in _cell(xml, "% Margin")                  # "subtotal" given: no auto ratio
    assert 'i="0"' in _cell(xml, "Total Revenue")


def test_ratio_rows_stay_plain_in_a_v1_spec(tmp_path):
    spec = copy.deepcopy(EXAMPLE)
    spec["slides"][1]["panels"][0]["rows"].insert(1, {"cells": ["% Growth", "", "1%", "2%"]})
    out = tmp_path / "v1.pptx"
    render(spec, out)
    assert 'i="1"' not in _cell(_slide(out, 2), "% Growth") and 'algn="l" marL' not in _slide(out, 2)


def test_key_rows_take_the_profile_colour_and_fill(tmp_path):
    style = copy.deepcopy(STYLE)
    style["table"].update(key_color="2058E0", key_fill=None)
    out = tmp_path / "k.pptx"
    render(_tables(BUILD), out, style=style)
    rev = _cell(_slide(out, 1), "Total Revenue")
    assert 'b="1"' in rev and 'val="2058E0"' in rev and "<a:noFill/></a:tcPr>" in rev
    plain = tmp_path / "p.pptx"
    render(_tables(BUILD), plain, style=STYLE)                # key_fill absent: the tint as before
    assert "<a:noFill/></a:tcPr>" not in _cell(_slide(plain, 1), "Total Revenue")


def test_number_spacing_and_hanging_parentheses(tmp_path):
    style = copy.deepcopy(STYLE)
    style["numbers"] = {"space": True, "hang_parens": True}
    out = tmp_path / "n.pptx"
    render(_tables(BUILD), out, style=style)
    xml = _slide(out, 1)
    assert ">$ 5,722<" in xml and ">5.0 %<" in xml and ">(21)<" in xml
    assert re.search(r'algn="r" marR="\d+"', _cell(xml, "55"))       # positive beside a (negative): hangs
    assert 'algn="r" marR' not in _cell(xml, "(21)")
    assert ">$ in millions<" in xml                                   # labels and headers untouched


def test_slide_badge_sits_left_of_the_title_in_its_family_colour(tmp_path):
    slide = {"layout": "tables", "title": "Precedents", "badge": "C", "panels": [BUILD], "footnotes": [],
             "source": "P"}
    style = copy.deepcopy(STYLE)
    style["families"] = [["111111", "000000"], ["222222", "000000"], ["A80000", "600000"]]
    style["badge"] = {"x": 0.03, "title_x": 0.08}
    out = tmp_path / "b.pptx"
    render(_v2(slide), out, style=style)
    xml = _slide(out, 1)
    bx, by, bw, bh = _shape(xml, "Badge: C")
    tx, ty, _, _ = _shape(xml, "Title")
    assert bx == round(0.03 * 12192000) and tx == round(0.08 * 12192000) and bx + bw < tx
    assert 'prst="ellipse"' in re.search(r'name="Badge: C".*?</p:sp>', xml, re.S).group(0)
    assert 'val="A80000"' in re.search(r'name="Badge: C".*?</p:sp>', xml, re.S).group(0)
    v1 = tmp_path / "v1.pptx"
    render({**_v2(slide), "spec": 1}, v1, style=style)
    assert "Badge" not in _slide(v1, 1)


def test_football_field_row_badges_and_callout(tmp_path):
    slide = copy.deepcopy(EXAMPLE["slides"][0])
    for i, r in enumerate(slide["groups"][0]["rows"], 1):
        r["badge"] = str(i)
    slide["groups"][0]["rows"][3]["callout"] = "Each 100 bps of margin moves the value by about $0.67"
    out = tmp_path / "f.pptx"
    render(_v2(slide), out)
    xml = _slide(out, 1)
    bx, by, bw, bh = _shape(xml, "Badge: 4")
    lx, ly, lw, lh = _shape(xml, "Label: Discounted cash flow")
    assert bx + bw < lx and by < ly + lh and ly < by + bh          # beside the label, same row
    call = re.search(r'name="Callout: Discounted cash flow".*?</p:sp>', xml, re.S).group(0)
    assert 'prst="wedgeRectCallout"' in call and "100 bps" in call
    cx, cy, cw, ch = _shape(xml, "Callout: Discounted cash flow")
    _, bary, _, _ = _shape(xml, "Bar: Discounted cash flow")
    assert cy + ch < bary                                           # above the bar it points at


def test_cross_reference_marks_circle_cells_and_explain_them(tmp_path):
    panel = {"title": "Implied", "kind": "table", "columns": ["", "Low", "High"], "row": 1,
             "rows": [{"cells": ["Unaffected", "$6.38", "$7.86"]}, {"cells": ["Adjusted", "$6.71", "$8.26"]}],
             "marks": [[0, 1], [0, 2]], "mark_note": "High / Low shown on p. 9"}
    out = tmp_path / "m.pptx"
    render(_tables(panel), out)
    xml = _slide(out, 1)
    tx, ty, cols, _ = _frame(xml, "Table: Implied")
    mx, my, mw, mh = _shape(xml, "Mark 0,2")
    assert tx + cols[0] + cols[1] < mx + mw / 2 < tx + sum(cols)
    assert 'prst="ellipse"' in re.search(r'name="Mark 0,2".*?</p:sp>', xml, re.S).group(0)
    assert "High / Low shown on p. 9" in xml


def test_bullets_sub_points_and_divider(tmp_path):
    panel = {"title": "", "kind": "bullets", "row": 1, "divider": True,
             "rows": [{"cells": ["Premiums of 40% (median)."]}, {"cells": ["Of note, control deals."], "level": 2}]}
    table = dict(BUILD, row=1)
    out = tmp_path / "bl.pptx"
    render(_tables(panel, table), out)
    xml = _slide(out, 1)
    assert ">\u2013<" in xml                                        # en-dash sub-bullet mark
    x1, _, _, _ = _shape(xml, "Bullet 0")
    x2, _, _, _ = _shape(xml, "Bullet 1")
    assert x2 > x1
    dx, dy, dw, dh = _shape(xml, "Divider")
    tx, _, _, _ = _frame(xml, "Table: Build")
    assert x1 < dx < tx and dh > 0


BARS = {"layout": "bars", "title": "Precedent transactions", "subtitle": "LTM EV / EBITDA", "format": "0.0x",
        "bars": [{"value": v, "group": g} for v, g in (("11.2", "Rehab"), ("9.8", "Rehab"), ("7.9", "Rehab"),
                                                         ("8.2", "LTAC"), ("6.7", "LTAC"))],
        "lines": [{"label": "Rehab Median", "value": "9.8", "from": 0, "to": 2, "group": "Rehab"},
                  {"label": "Combined Median", "value": "8.2", "from": 0, "to": 4, "emphasis": True}],
        "rows": [{"label": "Acquirer", "cells": ["Kindred", "HealthSouth", "Genesis", "Humana", "Select"]},
                 {"label": "Enterprise Value", "cells": ["$195", "$940", "$240", "$4,100", "$210"]}],
        "footnotes": [], "source": "Company filings"}


def test_bars_layout_draws_columns_by_value_with_lines_legend_and_rows(tmp_path):
    out = tmp_path / "bars.pptx"
    render(_v2(BARS), out)
    xml = _slide(out, 1)
    h = [_shape(xml, f"Column {i}")[3] for i in range(5)]
    assert h[0] / h[4] == pytest.approx(11.2 / 6.7, rel=0.02)
    assert ">11.2x<" in xml and ">Rehab Median: 9.8x<" in xml
    lx, ly, lw, lh = _shape(xml, "Bars line: Rehab Median")
    c0, c2 = _shape(xml, "Column 0"), _shape(xml, "Column 2")
    assert lx <= c0[0] and lx + lw >= c2[0] + c2[2] and lx + lw < _shape(xml, "Column 3")[0]
    assert "Legend: LTAC" in xml
    cx, cy, cw, ch = _shape(xml, "Bars cell: Enterprise Value 3")
    col = _shape(xml, "Column 3")
    assert abs((cx + cw / 2) - (col[0] + col[2] / 2)) < 2000 and cy > col[1] + col[3]


def test_bars_layout_needs_spec_v2(tmp_path):
    with pytest.raises(ValueError, match="layout"):
        render({**_v2(BARS), "spec": 1}, tmp_path / "x.pptx")


def test_three_column_football_field_has_header_pills_comments_and_bottom_line_label(tmp_path):
    slide = copy.deepcopy(EXAMPLE["slides"][0])
    slide["columns"] = {"method": "Methodology", "chart": "Equity Value per Share", "comments": "Comments"}
    for r in slide["groups"][0]["rows"]:
        r["comments"] = ["10-Year DCF discounted to 31-Dec-2025", "10.0% – 12.0% WACC"]
    out = tmp_path / "ff3.pptx"
    render(_v2(slide), out)
    xml = _slide(out, 1)
    pills = [_shape(xml, f"Column header: {n}") for n in ("Methodology", "Equity Value per Share", "Comments")]
    assert pills[0][0] < pills[1][0] < pills[2][0]
    bar = _shape(xml, "Bar: Comparable companies")
    assert pills[1][0] <= bar[0] and bar[0] + bar[2] <= pills[1][0] + pills[1][2]
    com = _shape(xml, "Comments: Comparable companies")
    assert com[0] >= pills[2][0] and "10-Year DCF" in xml
    assert "Gridline" not in xml and "Tick" not in xml
    lab = _shape(xml, "Line label: Offer price")
    assert lab[1] > max(_shape(xml, f"Bar: {r['label']}")[1] for g in slide["groups"] for r in g["rows"])


def test_justify_lets_panel_rows_use_spare_height_within_the_cap(tmp_path):
    grid = {"title": "g", "kind": "grid", "row_header": "WACC", "col_header": "g", "columns": ["1%", "2%"],
            "rows": [{"label": "9%", "cells": ["1", "2"]}, {"label": "10%", "cells": ["3", "4"]}], "row": 2}
    spec = _tables(BUILD, grid)
    loose = copy.deepcopy(STYLE)
    loose["body"] = dict(STYLE["body"], justify=0.6)
    tight_out, loose_out = tmp_path / "t.pptx", tmp_path / "l.pptx"
    render(spec, tight_out, style=STYLE)
    render(spec, loose_out, style=loose)
    rows = lambda p: [int(v) for v in re.findall(r'<a:tr h="(\d+)"', _frame(_slide(p, 1), "Table: Build")[3])]
    t, lo = rows(tight_out), rows(loose_out)
    body_pt = STYLE["body"]["size"] * 540
    assert lo[1] > t[1] and lo[1] - t[1] <= 0.6 * body_pt * 12700 + 2


def test_spec_check_allows_bars_and_badges_in_v2_only():
    from firm_memory.spec import check
    facts = "11.2 9.8 7.9 8.2 6.7 195 940 240 4,100 210"
    v2 = _v2(dict(BARS, badge="3"))
    assert not [p for p in check(v2, facts) if "layout" in p or "'3'" in p]
    assert any("layout" in p for p in check({**v2, "spec": 1}, facts))


def test_grid_base_case_can_stay_plain(tmp_path):
    style = copy.deepcopy(STYLE)
    style["grid"] = {"base_fill": None, "base_bold": False}
    grid = {"title": "g", "kind": "grid", "row_header": "WACC", "col_header": "g", "columns": ["1%", "2%", "3%"],
            "rows": [{"label": f"{w}%", "cells": [f"{w}.{c}" for c in range(3)]} for w in (9, 10, 11)], "row": 1}
    out = tmp_path / "g.pptx"
    render(_tables(grid), out, style=style)
    assert 'b="0"' in _cell(_slide(out, 1), "10.1")


def test_long_notes_move_above_a_footer_rule_they_would_cross(tmp_path):
    style = copy.deepcopy(STYLE)
    style["notes"].update(bottom=0.97, max_h=0.2, run_on=False, x0=0.03, x1=0.97)
    style["footer"] = dict(style["footer"], rule={"y": 0.93, "color": "484848", "pt": 1}, band=None)
    slide = dict(EXAMPLE["slides"][1], footnotes=["A long note that runs on. " * 30] * 2)
    out = tmp_path / "n.pptx"
    render(_v2(slide), out, style=style)
    x, y, w, h = _shape(_slide(out, 1), "Notes")
    assert y + h <= 0.93 * 6858000


@pytest.mark.parametrize("change", [
    lambda s: s["bars"].__setitem__(slice(None), [{"value": "0", "group": "g"}] * 3) or s.update(lines=[], rows=[]),
    lambda s: s["bars"][0].update(group="Rehabilitation-and-long-term-acute-care-and-skilled-nursing-combined"),
])
def test_bad_bars_raise_value_error(tmp_path, change):
    slide = copy.deepcopy(BARS)
    change(slide)
    with pytest.raises(ValueError):
        render(_v2(slide), tmp_path / "x.pptx")


def test_marks_outside_the_table_raise(tmp_path):
    panel = {"title": "T", "kind": "table", "columns": ["", "Low"], "rows": [{"cells": ["a", "1"]}], "marks": [[0, -1]]}
    with pytest.raises(ValueError, match="mark"):
        render(_tables(panel), tmp_path / "m.pptx")


def test_three_column_open_range_keeps_its_known_end(tmp_path):
    slide = copy.deepcopy(EXAMPLE["slides"][0])
    slide["columns"] = {"method": "Methodology", "chart": "Value", "comments": "Comments"}
    slide["groups"][0]["rows"][0]["high"] = "n.a."
    out = tmp_path / "o.pptx"
    render(_v2(slide), out)
    xml = _slide(out, 1)
    assert ">$6.19<" in xml and "High: n.a." in xml


def test_a_long_spanner_label_shrinks_to_one_line_above_its_rule(tmp_path):
    panel = {"title": "Deals", "kind": "table", "row": 1, "columns": ["Target", "Value", "1-Day", "Unaffected"],
             "rows": [{"cells": ["Belmond", "3,176", "42%", "124%"]}],
             "spanners": [{"label": "Premium Paid to Unaffected and One-Day Prior Prices", "from": 2, "to": 3}]}
    out = tmp_path / "s.pptx"
    render(_tables(panel, dict(BUILD, row=1)), out)
    xml = _slide(out, 1)
    sp = re.search(r'name="Spanner: Premium.*?</p:sp>', xml, re.S).group(0)
    x, y, w, h = _shape(xml, "Spanner: Premium Paid to Unaffected and One-Day Prior Prices")
    size = int(re.search(r'sz="(\d+)"', sp).group(1)) / 100
    from firm_memory.render_pptx import text_w
    assert sp.count("<a:p>") == 1 and text_w("Premium Paid to Unaffected and One-Day Prior Prices", size, True) <= w


def test_goldman_five_line_notes_never_overlap_the_footer(tmp_path):
    slide = dict(EXAMPLE["slides"][1], footnotes=[f"Note {i}: cash flows are discounted to 31-Dec-2025 using the "
                                                  f"mid-year convention and figures are rounded." for i in range(5)])
    out = tmp_path / "gs.pptx"
    render(_v2(slide), out, (1100, 849), style="goldman-sachs")
    xml, h = _slide(out, 1), round(12192000 * 849 / 1100)
    _, ny, _, nh = _shape(xml, "Notes")
    _, ry, _, _ = _shape(xml, "Footer rule")
    _, py, _, _ = _shape(xml, "Page number")
    assert ny + nh <= ry and ny + nh <= py


def test_notes_that_would_cover_the_page_number_fail_loudly(tmp_path):
    style = copy.deepcopy(STYLE)
    style["notes"].update(bottom=0.99, max_h=0.3, run_on=False, x1=0.97)
    style["footer"] = dict(style["footer"], band=None, rule=None, y=0.96)
    slide = dict(EXAMPLE["slides"][1], footnotes=["A long note that runs on. " * 30] * 2)
    with pytest.raises(ValueError, match="notes do not fit"):
        render(_v2(slide), tmp_path / "n.pptx", style=style)


# --- wave 2 H ---------------------------------------------------------------------------------------------------

LONG_TITLE = "Select Inpatient Rehabilitation and Long-Term Acute Care Precedent Transactions"


def _gs_header(tmp_path, title, style="goldman-sachs"):
    slide = {"layout": "tables", "title": title, "subtitle": "($ in millions) | LTM EV / EBITDA", "panels": [BUILD],
             "footnotes": [], "source": "P"}
    out = tmp_path / "h.pptx"
    render(_v2(slide), out, (1100, 849), style=style)
    xml = _slide(out, 1)
    return xml, _shape(xml, "Title"), _shape(xml, "Subtitle"), _shape(xml, "Header rule 0")


def _sz(xml, name):
    return int(re.search(rf'name="{re.escape(name)}".*?sz="(\d+)"', xml, re.S).group(1))


def test_a_two_line_title_never_pushes_the_subtitle_onto_the_header_rule(tmp_path):
    xml, (_, ty, _, th), (_, sy, _, sh), (_, ry, _, _) = _gs_header(tmp_path, LONG_TITLE)
    assert sy + sh < ry                                     # subtitle clear of the rule
    one, *_ = _gs_header(tmp_path, "Discounted Cash Flow Analysis")
    assert 0 < _sz(one, "Title") - _sz(xml, "Title") <= 400  # shrinks, within the style's 4 pt floor


def test_a_header_that_cannot_shrink_enough_moves_the_rule_down(tmp_path):
    import json
    from firm_memory.render_pptx import STYLES
    style = json.loads((STYLES / "goldman-sachs.json").read_text())
    style["rules"][0]["y"] = 0.15                           # no title size fits above this rule
    xml, _, (_, sy, _, sh), (_, ry, _, _) = _gs_header(tmp_path, LONG_TITLE, style)
    assert sy + sh < ry and ry > 0.15 * 9_427_000
    assert _frame(xml, "Table: Build")[1] > ry


def test_a_narrow_table_keeps_its_natural_width_and_aligns_per_style(tmp_path):
    from firm_memory.render_pptx import W, _natural
    narrow = {"title": "", "kind": "table", "columns": ["", "Low", "High"],
              "rows": [{"cells": ["EBITDA", "169", "206"]}, {"cells": ["Equity Value", "845", "1,433"]}]}
    style = copy.deepcopy(STYLE)
    out = tmp_path / "w.pptx"
    render(_tables(narrow), out, style=style)
    full = _frame(_slide(out, 1), "Table: ")
    assert sum(full[2]) > 0.9 * W * (1 - 2 * style["margin"])            # default: stretched to the slot
    for align in ("left", "center"):
        style["table"] = dict(STYLE["table"], max_stretch=1.2, align=align)
        render(_tables(narrow), out, style=style)
        x, _, cols, _ = _frame(_slide(out, 1), "Table: ")
        assert sum(cols) < 0.5 * sum(full[2])
        slot_mid = full[0] + sum(full[2]) / 2
        assert (x == full[0]) if align == "left" else abs(x + sum(cols) / 2 - slot_mid) < 2000


def test_spanner_corner_and_header_styling_come_from_the_profile(tmp_path):
    panel = dict(BUILD, spanners=[{"label": "Management Projections", "from": 1, "to": 2}])
    style = copy.deepcopy(STYLE)
    style["table"] = dict(STYLE["table"], header_bold=False, corner={"italic": True, "underline": True},
                          spanner={"color": "2D50A8", "bold": False, "rule_color": "7F90BC", "dash": "sysDot"})
    out = tmp_path / "s.pptx"
    render(_tables(panel), out, style=style)
    xml = _slide(out, 1)
    sp = re.search(r'name="Spanner: Management Projections".*?</p:sp>', xml, re.S).group(0)
    assert 'b="0"' in sp and 'val="2D50A8"' in sp
    rule = re.search(r'name="Spanner rule: Management Projections".*?</p:cxnSp>', xml, re.S).group(0)
    assert 'val="7F90BC"' in rule and 'prstDash val="sysDot"' in rule
    assert re.search(r'i="1" u="sng"[^>]*>(?:(?!</a:r>).)*>\$ in millions<', _cell(xml, "$ in millions"), re.S)
    assert 'b="0"' in _cell(xml, "2026E")
    plain = tmp_path / "p.pptx"
    render(_tables(panel), plain, style=STYLE)                  # no fields: as before
    assert ' u="sng"' not in _slide(plain, 1) and 'b="1"' in _cell(_slide(plain, 1), "2026E")


def test_panel_title_can_centre_over_a_rule_and_split_off_its_units(tmp_path):
    grid = {"title": "Implied Equity Value per Share ($ per share)", "kind": "grid", "row": 2, "row_header": "WACC",
            "col_header": "Perpetuity Growth Rate", "columns": ["1.5%", "2.0%"],
            "rows": [{"label": "10.0%", "cells": ["$22.60", "$23.88"]}, {"label": "11.0%", "cells": ["$18.42", "$19.36"]}]}
    style = copy.deepcopy(STYLE)
    style["panel_title"] = dict(STYLE["panel_title"], align="center", rule=["384359", 0.75],
                                sub={"size": 0.012, "bold": False, "color": "000000"})
    out = tmp_path / "t.pptx"
    render(_tables(BUILD, grid), out, style=style)
    xml = _slide(out, 1)
    assert ">Implied Equity Value per Share<" in xml and ">$ per share<" in xml
    title = re.search(r'name="Panel title: Implied Equity Value per Share".*?</p:sp>', xml, re.S).group(0)
    assert 'algn="ctr"' in title
    tx, ty, tw, th = _shape(xml, "Panel title: Implied Equity Value per Share")
    rx, ry, rw, _ = _shape(xml, "Panel rule: Implied Equity Value per Share")
    assert ry >= ty + th and abs(rx - tx) < 2 and abs(rw - tw) < 2
    assert _shape(xml, "Grid header: Perpetuity Growth Rate")[1] > ry


def test_strip_rules_follow_the_profile_table_rules(tmp_path):
    from test_render_pptx import STRIP
    slide = dict(copy.deepcopy(EXAMPLE["slides"][0]), strip=STRIP)
    style = copy.deepcopy(STYLE)
    style["table"] = dict(STYLE["table"], row_rule=["404040", 0.5], header_rule=["000000", 0.75])
    out = tmp_path / "s.pptx"
    render(_v2(slide), out, style=style)
    xml = _slide(out, 1)
    rule = lambda i: re.search(rf'name="Strip rule {i}".*?</p:cxnSp>', xml, re.S).group(0)
    assert 'val="000000"' in rule(0) and 'val="404040"' in rule(1)
    render(_v2(slide), out)                                    # default house: as before
    assert 'val="C8C8C8"' in re.search(r'name="Strip rule 1".*?</p:cxnSp>', _slide(out, 1), re.S).group(0)


def test_a_footnote_that_starts_with_source_joins_the_source_line(tmp_path):
    slide = dict(EXAMPLE["slides"][1], source="Company proxy statement.",
                 footnotes=["Source: Company filings. Present values as of 9/30/26.", "(1) Pro forma."])
    for style in (None, STYLE):
        out = tmp_path / "n.pptx"
        render(_v2(slide), out, style=style)
        xml = _slide(out, 1)
        assert xml.count(">Source: ") == 1 and "Present values as of 9/30/26." in xml and ">(1) Pro forma.<" in xml


def test_a_table_under_a_football_field_takes_the_chart_type_size(tmp_path):
    slide = copy.deepcopy(EXAMPLE["slides"][0])
    table = {"title": "Implied metrics", "kind": "table", "columns": ["Share price", "15.75", "17.60"],
             "rows": [{"cells": ["Premium to unaffected", "–", "12%"]}]}
    slide["below"] = {"height": 0.75, "panels": [table]}
    out = tmp_path / "b.pptx"
    big = dict(copy.deepcopy(STYLE), body=dict(STYLE["body"], size=0.03))  # a house body size far above the chart's
    render(_v2(slide), out, style=big)
    sizes = {int(v) for v in re.findall(r'sz="(\d+)"', re.search(r'name="Table: Implied metrics".*?</p:graphicFrame>',
                                                                  _slide(out, 1), re.S).group(0))}
    assert max(sizes) <= 800                                   # the chart's 8 pt values, not the house body size


def test_panels_on_one_page_share_one_body_size(tmp_path):
    rows = [{"cells": [f"Line item {i}", f"{i},234", f"{i},567"]} for i in range(26)]
    dense = {"title": "Dense", "kind": "table", "row": 1, "columns": ["$m", "2026E", "2027E"], "rows": rows}
    light = {"title": "Light", "kind": "table", "row": 1, "columns": ["", "Low"], "rows": [{"cells": ["WACC", "10%"]}]}
    out = tmp_path / "p.pptx"
    render(_tables(dense, light), out, (1600, 900))
    xml = _slide(out, 1)
    size = lambda name: {int(v) for v in re.findall(r'sz="(\d+)"', re.search(
        rf'name="Table: {name}".*?</p:graphicFrame>', xml, re.S).group(0))}
    assert size("Dense") == size("Light") and max(size("Dense")) < 900   # the dense table shrank; the light one follows


@pytest.mark.parametrize("role,changed,other", [
    ("header", "Grid header: Growth", "Grid band: WACC"),
    ("band", "Grid band: WACC", "Grid header: Growth"),
])
def test_grid_label_colours_are_independent(tmp_path, role, changed, other):
    from xml.etree import ElementTree

    grid = {"title": "g", "kind": "grid", "row_header": "WACC", "col_header": "Growth",
            "columns": ["1%", "2%"], "rows": [{"label": f"{w}%", "cells": ["1", "2"]} for w in (9, 10, 11)], "row": 1}

    def shapes(label, settings):
        output = tmp_path / f"{label}.pptx"
        render(_tables(grid), output, style={**STYLE, "grid": settings})
        root = ElementTree.fromstring(_slide(output, 1))
        return {s.find(".//{*}cNvPr").get("name"): s for s in root.findall(".//{*}sp")}

    original = shapes("before", {})
    revised = shapes("after", {role: {"fill": "E2E6F2", "text": "1E2746"}})
    assert [c.get("val") for c in revised[changed].iterfind(".//{*}srgbClr")] == ["E2E6F2", "1E2746"]
    assert ElementTree.tostring(original[other]) == ElementTree.tostring(revised[other])
    for bad in ({"fill": "ABCDEF"}, {"fill": "invalid", "text": "112233"}):
        with pytest.raises(ValueError, match="grid"):
            shapes("bad", {role: bad})
