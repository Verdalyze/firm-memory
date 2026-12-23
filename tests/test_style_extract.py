import pytest
import struct

from firm_memory import render_pptx as rp
from firm_memory import style_extract as se

W, H = 1000, 750


def _bmp(path, paint):
    """A 24-bit BMP page: white, then paint(px) sets pixels via px[(x, y)] = (r, g, b)."""
    px = {}
    paint(px)
    stride = (W * 3 + 3) & ~3
    rows = []
    for y in range(H - 1, -1, -1):
        row = bytearray(b"\xff" * stride)
        for x in range(W):
            c = px.get((x, y))
            if c:
                row[x * 3:x * 3 + 3] = bytes((c[2], c[1], c[0]))
        rows.append(bytes(row))
    data = b"".join(rows)
    head = b"BM" + struct.pack("<IHHI", 54 + len(data), 0, 0, 54) + struct.pack(
        "<IiiHHIIiiII", 40, W, H, 1, 24, 0, len(data), 2835, 2835, 0, 0)
    path.write_bytes(head + data)
    return path


def _rect(px, x0, y0, x1, y1, c):
    for y in range(y0, y1):
        for x in range(x0, x1):
            px[(x, y)] = c


def _page(px, title_top=80):
    # header rule, a "title" of glyph-like stems, a subtitle, body lines, a key-row fill, notes, a footer rule
    _rect(px, 50, 60, 950, 61, (168, 168, 168))
    for i in range(30):                                   # 30 bold-ish stems 6 px wide, cap 24 px
        _rect(px, 200 + i * 14, title_top, 206 + i * 14, title_top + 24, (0, 40, 120))
    for i in range(30):                                   # subtitle stems, cap 14 px, cyan
        _rect(px, 200 + i * 10, title_top + 40, 203 + i * 10, title_top + 54, (0, 160, 220))
    _rect(px, 50, 300, 950, 316, (255, 255, 153))         # key-row fill
    for k in range(12):                                   # body lines: cap 8 px, pitch 16 px
        y = 220 + k * 16
        for i in range(60):
            _rect(px, 50 + i * 12, y, 52 + i * 12, y + 8, (0, 0, 0))
    _rect(px, 50, 700, 950, 701, (72, 72, 72))            # footer rule


def test_page_measures_title_rules_body(tmp_path):
    p = se.measure_page(_bmp(tmp_path / "a.bmp", _page))
    assert abs(p["title"]["top"] - 80 / H) < 0.003
    assert abs(p["title"]["cap"] - 24 / H) < 0.003
    assert p["title"]["color"] == "002878"
    assert p["title"]["x"] < 0.21
    assert abs(p["subtitle"]["cap"] - 14 / H) < 0.003 and p["subtitle"]["color"] == "00A0DC"
    ys = sorted(round(r["y"], 3) for r in p["rules"])
    assert round(60 / H, 3) in ys and round(700 / H, 3) in ys
    assert abs(p["margin"] - 0.05) < 0.005
    assert abs(p["body"]["pitch"] - 16 / H) < 0.002
    assert p["key_fill"] == "FFFF99"


def test_extract_profile_has_schema_fields_and_confidence(tmp_path):
    pages = [_bmp(tmp_path / f"{i}.bmp", lambda px, t=t: _page(px, t)) for i, t in enumerate((80, 80, 81))]
    prof = se.extract(pages, slug="test")
    assert prof["schema"] == 1 and prof["slug"] == "test"
    assert abs(prof["title"]["top"] - 80 / H) < 0.003
    assert abs(prof["title"]["size"] - 24 / H / 0.716) < 0.004
    assert prof["title"]["color"] == "002878"
    assert prof["subtitle"]["color"] == "00A0DC"
    assert prof["palette"]["tint"] == "FFFF99"
    assert any(abs(r["y"] - 60 / H) < 0.003 for r in prof["rules"])
    assert prof["footer"]["rule"] and abs(prof["footer"]["rule"]["y"] - 700 / H) < 0.003
    assert prof["confidence"]["title.top"] == 1.0
    assert set(prof["confidence"]) >= {"title.top", "title.size", "title.color", "margin", "body.size"}


def test_pptx_profile_reads_theme_and_title_geometry(tmp_path):
    spec = {"spec": 1, "deck": {"company": "", "firm": "Kestrel Lane Advisory", "date": "", "status": ""},
            "slides": [{"layout": "tables", "title": "Illustrative valuation summary", "panels": [
                {"title": "Key terms", "kind": "labelled", "rows": [{"cells": ["Offer price", "$9.00 per share"]}]}],
                "footnotes": [], "source": "Filings."}]}
    out = tmp_path / "d.pptx"
    rp.render(spec, out, (1333, 749), style="jp-morgan")
    prof = se.extract_pptx(out)
    assert prof["font"] == {"title": "Arial", "body": "Arial"}   # runs carry a pitch family: the pair form
    assert prof["title"]["color"] == "2B2D33" and prof["title"]["bold"] is False
    assert abs(prof["title"]["size"] - 0.0447) < 0.002
    assert abs(prof["title"]["x"] - 0.047) < 0.003
    assert prof["palette"]["primary"] == "001A40"


def test_a_corner_shape_on_the_page_edge_is_not_the_title(tmp_path):
    def paint(px):
        _page(px)
        for y in range(40):                               # a solid triangle in the top-right corner (Kroll)
            _rect(px, 500 + 10 * y, y, W, y + 1, (20, 70, 126))
    p = se.measure_page(_bmp(tmp_path / "k.bmp", paint))
    assert abs(p["title"]["top"] - 80 / H) < 0.003 and p["title"]["color"] == "002878"



def test_prose_lines_are_read_as_line_height_not_cap_height():
    # prose rows include ascenders and descenders and sit at ~1.4x their height; digit rows at >=1.8x their cap
    prose = se._body_from_runs([27] * 18, [38] * 17)
    table = se._body_from_runs([16] * 18, [32] * 17)
    assert prose["kind"] == "prose" and abs(prose["cap"] - 27 / 1.35) < 0.5
    assert table["kind"] == "table" and table["cap"] == 16


def test_unevenly_spaced_label_rows_are_not_prose():
    # chart pages: label rows at irregular gaps keep the cap reading
    assert se._body_from_runs([27] * 10, [36, 38, 90, 37, 140, 60, 38, 75, 120])["kind"] == "table"


# ---------- wave 5 AC: native .pptx round trip ----------

_SUMMARY = {"layout": "tables", "title": "Northwind Holdings: summary financials", "subtitle": "$ in millions",
            "panels": [{"kind": "table", "title": "Summary financials",
                        "columns": ["$ in millions", "FY2024A", "FY2025E", "FY2026E"],
                        "rows": [{"cells": ["Revenue", "$1,310.2", "$1,402.8", "$1,511.0"]},
                                 {"cells": ["% Growth", "8.8%", "7.1%", "7.7%"]},
                                 {"cells": ["Restructuring", "-$8.1", "($3.0)", "$0.0"]},
                                 {"cells": ["Gross profit", "$566.0", "$611.9", "$664.8"]},
                                 {"cells": ["EBITDA", "$221.4", "$240.6", "$262.3"], "style": "subtotal"},
                                 {"cells": ["Net income", "-$4.2", "$101.5", "$112.9"]},
                                 {"cells": ["EV / EBITDA", "8.2x", "7.5x", "6.9x"], "style": "highlight"}]}],
            "footnotes": ["(1) Projections.", "(2) EBITDA excludes stock-based compensation."], "source": "Filings."}


def _deck(tmp_path, style, n=3):
    out = tmp_path / "rt.pptx"
    rp.render({"spec": 2, "deck": {"firm": "Kestrel Lane Advisory"}, "slides": [_SUMMARY] * n}, out, (1600, 900),
              style=style)
    return out


def test_round_trip_recovers_heading_notes_footer_and_rules(tmp_path):
    st = rp.load_style("goldman-sachs")
    prof = se.extract_pptx(_deck(tmp_path, st))
    for k in ("bold", "color", "x"):
        assert prof["title"][k] == st["title"][k]
    assert abs(prof["title"]["top"] - st["title"]["top"]) <= 0.002
    assert prof["subtitle"]["color"] == st["subtitle"]["color"]
    assert prof["notes"]["italic"] is True and prof["notes"]["color"] == st["notes"]["color"]
    assert prof["notes"]["run_on"] is False
    assert prof["footer"]["page_bar"] == "right" and prof["footer"]["rule"]["color"] == st["footer"]["rule"]["color"]
    assert abs(prof["rules"][0]["y"] - st["rules"][0]["y"]) <= 0.002
    assert prof["table"]["header_rule"] == st["table"]["header_rule"]
    assert prof["palette"]["tint"] == st["palette"]["tint"]


def test_round_trip_recovers_wave4_z_table_and_number_fields(tmp_path):
    st = rp.load_style("morgan-stanley")
    st = dict(st, table={**st["table"], "band_fill": "F2F2F2", "subtotal_bold": False, "ratio_italic": False,
                         "indent": 0.02, "header_rule": None}, numbers={**(st.get("numbers") or {}), "negative": "parens",
                                                                        "dollar": "first_total"})
    prof = se.extract_pptx(_deck(tmp_path, st))
    tb = prof["table"]
    assert tb["header_rule"] is None and tb["subtotal_bold"] is False and tb["ratio_italic"] is False
    assert abs(tb["indent"] - 0.02) < 0.001 and tb["band_fill"] == "F2F2F2"
    assert prof["numbers"]["negative"] == "parens" and prof["numbers"]["dollar"] == "first_total"


def test_shape_names_do_not_change_the_profile(tmp_path):
    import re
    import zipfile
    src = _deck(tmp_path, "citi")
    renamed = tmp_path / "renamed.pptx"
    with zipfile.ZipFile(src) as a, zipfile.ZipFile(renamed, "w") as b:
        for n in a.namelist():
            data = a.read(n)
            if n.startswith("ppt/slides/slide"):
                data = re.sub(rb'(<p:cNvPr id="\d+" name=")[^"]*"', rb'\1Shape"', data)
            b.writestr(n, data)
    one, two = se.extract_pptx(src), se.extract_pptx(renamed)
    for p in (one, two):
        p.pop("slug"), p.pop("measured_from")
    assert one == two


def test_one_off_header_text_is_not_taken_as_a_tag(tmp_path):
    st = rp.load_style("jp-morgan")   # has a CONFIDENTIAL tag on every page
    prof = se.extract_pptx(_deck(tmp_path, st))
    assert prof["tag"]["text"] == st["tag"]["text"]
    st = dict(st, tag=None)
    assert "tag" not in se.extract_pptx(_deck(tmp_path, st))


def test_round_trip_reads_the_fields_wave5_ac_overfit(tmp_path):
    """Wave 5 AF: a regular-weight panel title, a ratio indent of 0, bold subtotals in a key colour, $ kept on the
    first and key rows next to minus negatives, and a row pitch read apart from justify."""
    st = rp.load_style("jp-morgan")
    st = dict(st, panel_title={"size": 0.0185, "bold": False, "color": "4A6FA5", "align": "center"},
              table={**st["table"], "subtotal_bold": True, "key_color": "A52347", "key_fill": None, "indent": 0,
                     "ratio_italic": True},
              numbers={"negative": "minus", "dollar": "first_total"},
              body={**st["body"], "row_pitch": 1.45, "justify": 0.4})
    prof = se.extract_pptx(_deck(tmp_path, st))
    assert prof["panel_title"]["bold"] is False and prof["panel_title"]["color"] == "4A6FA5"
    assert prof["panel_title"]["align"] == "center"
    tb = prof["table"]
    assert tb["indent"] == 0 and tb["ratio_italic"] is True and tb["subtotal_bold"] is True
    assert prof["numbers"]["dollar"] == "first_total"
    assert abs(prof["body"]["row_pitch"] - 1.45) <= 0.05 * 1.45
    assert abs(prof["body"]["justify"] - 0.4) <= 0.05 * 0.4


def test_master_furniture_gives_rules_logo_and_tag(tmp_path):
    """Wave 5 AF: a rule drawn as a line shape, a picture and a confidentiality mark on the slide master are on every
    slide: they give a header rule, a logo block (place only; it carries the fictional firm name) and the tag."""
    import zipfile
    st = dict(rp.load_style("jp-morgan"), logo=None, tag=None)
    src, out = _deck(tmp_path, st, n=4), tmp_path / "master.pptx"
    furniture = (
        '<p:sp><p:nvSpPr><p:cNvPr id="90" name="Line"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm>'
        '<a:off x="0" y="823000"/><a:ext cx="12192000" cy="0"/></a:xfrm><a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
        '<a:ln w="38100"><a:solidFill><a:srgbClr val="6B2876"/></a:solidFill></a:ln></p:spPr></p:sp>'
        '<p:pic><p:nvPicPr><p:cNvPr id="91" name="Logo"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr><p:blipFill/><p:spPr>'
        '<a:xfrm><a:off x="600000" y="6300000"/><a:ext cx="1400000" cy="400000"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
        '<p:sp><p:nvSpPr><p:cNvPr id="92" name="Mark"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm>'
        '<a:off x="9000000" y="6400000"/><a:ext cx="2500000" cy="200000"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/>'
        '</a:prstGeom></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr sz="800"/><a:t>Strictly Confidential'
        '</a:t></a:r></a:p></p:txBody></p:sp>')
    with zipfile.ZipFile(src) as a, zipfile.ZipFile(out, "w") as b:
        for n in a.namelist():
            data = a.read(n)
            if n == "ppt/slideMasters/slideMaster1.xml":
                data = data.replace(b"<p:grpSpPr/></p:spTree>", b"<p:grpSpPr/>" + furniture.encode() + b"</p:spTree>")
            b.writestr(n, data)
    plain, prof = se.extract_pptx(src), se.extract_pptx(out)
    assert "logo" not in plain and "tag" not in plain
    assert any(abs(r["y"] - 0.12) < 0.002 and r["color"] == "6B2876" and r["pt"] == 3.0 for r in prof["rules"])
    assert prof["tag"]["text"] == "Strictly Confidential"
    assert prof["logo"]["text"] == "firm" and abs(prof["logo"]["y"] - 6300000 / 6858000) < 0.001


# ---------- HOR-r3: body size from the baseline, at the house's table type (opt-in) ----------

def _desc_page(px, cap=8, desc=4, gaps=(16, 30, 16, 44, 22, 16, 40, 28, 16, 36, 24)):
    """Body lines whose glyphs have sparse descender rows under a dense cap (letters such as p, g, y), unevenly
    spaced (paragraph gaps), plus the _page heading furniture."""
    _rect(px, 50, 60, 950, 61, (168, 168, 168))
    for i in range(30):
        _rect(px, 200 + i * 14, 80, 206 + i * 14, 104, (0, 40, 120))
    y = 220
    for g in (0,) + gaps:
        y += g
        for i in range(60):
            _rect(px, 50 + i * 12, y, 52 + i * 12, y + cap, (0, 0, 0))
            if i % 5 == 0:                                   # a descender every fifth glyph
                _rect(px, 50 + i * 12, y + cap, 52 + i * 12, y + cap + desc, (0, 0, 0))
    _rect(px, 50, 700, 950, 701, (72, 72, 72))


def test_baseline_body_drops_descenders_from_the_cap(tmp_path):
    f = _bmp(tmp_path / "d.bmp", _desc_page)
    assert abs(se.measure_page(f)["body"]["cap"] - 12 / H) < 0.002          # today: the run height, descenders in
    b = se.measure_page(f, baseline=True)["body"]
    assert abs(b["cap"] - 8 / H) < 0.002 and b["kind"] == "baseline"


def test_extract_body_table_takes_the_house_table_type_not_the_median_page(tmp_path):
    pages = [_bmp(tmp_path / f"{i}.bmp", lambda px, c=c: _desc_page(px, cap=c, desc=0))
             for i, c in enumerate((8, 8, 12, 12, 12))]
    med = se.extract(pages, slug="t")["body"]["size"]
    tab = se.extract(pages, slug="t", body="table")["body"]["size"]
    assert abs(med - 12 / H / se.CAP) < 0.002 and abs(tab - 8 / H / se.CAP) < 0.002
    assert se.extract(pages, slug="t", body="baseline")["body"]["size"] == med   # baseline alone keeps the median


def _side_title_page(px):
    # PJT-style page (docs/research/2026-12-23-title-position.md): a section badge top-left, the title in a left
    # column, the body in a panel to its right that starts level with the title
    _rect(px, 10, 18, 200, 40, (0, 40, 120))              # section badge pill
    for line in range(3):                                 # three-line title, cap 20 px, in the left column
        for i in range(13):
            _rect(px, 15 + i * 14, 100 + line * 32, 21 + i * 14, 120 + line * 32, (0, 0, 0))
    _rect(px, 260, 95, 950, 115, (0, 40, 120))            # body panel header band
    for k in range(20):                                   # body lines: cap 8 px, pitch 16 px
        y = 130 + k * 16
        for i in range(55):
            _rect(px, 270 + i * 12, y, 272 + i * 12, y + 8, (0, 0, 0))
    for k in range(6):                                    # source notes under the title column
        for i in range(30):
            _rect(px, 15 + i * 6, 600 + k * 8, 17 + i * 6, 605 + k * 8, (90, 90, 90))


def test_side_column_title_is_found_and_body_grid_starts_right_of_it(tmp_path):
    p = se.measure_page(_bmp(tmp_path / "side.bmp", _side_title_page))
    assert p["title"] and abs(p["title"]["top"] - 100 / H) < 0.02 and p["title"]["x"] < 0.03
    assert p["title"]["position"] == "side" and p["title"]["lines"] == 3 and p["title"]["color"] == "000000"
    assert abs(p["margin"] - 260 / W) < 0.02
    assert abs(p["content_top"] - 95 / H) < 0.01           # the body panel starts level with the title, not below it


def test_extract_records_a_side_title_and_the_body_edge(tmp_path):
    pages = [_bmp(tmp_path / f"s{i}.bmp", _side_title_page) for i in range(3)]
    prof = se.extract(pages, slug="t")
    assert prof["title"]["position"] == "side" and abs(prof["title"]["column"] - 0.2) < 0.02
    assert abs(prof["margin"] - 0.26) < 0.02 and prof["confidence"]["title.top"] == 1.0


def test_fidelity_heading_reads_the_side_column_title(tmp_path):
    from firm_memory.fidelity import heading
    hd = heading(_bmp(tmp_path / "side.bmp", _side_title_page))
    assert abs(hd["top"] - 100 / H) < 0.01 and hd["color"] == (0, 0, 0)


def _badge_page(px):
    _page(px)
    _rect(px, 100, 20, 230, 46, (0, 40, 120))             # a filled section badge reaching into the title window


def test_top_title_pages_are_unchanged_and_a_badge_is_not_the_title(tmp_path):
    from firm_memory.fidelity import heading
    p = se.measure_page(_bmp(tmp_path / "a.bmp", _page))
    assert p["title"]["position"] == "top" and abs(p["margin"] - 0.05) < 0.005
    b = se.measure_page(_bmp(tmp_path / "b.bmp", _badge_page))
    assert abs(b["title"]["top"] - 80 / H) < 0.003 and b["title"]["color"] == "002878"
    assert abs(heading(tmp_path / "b.bmp")["top"] - 80 / H) < 0.003
    assert se.extract([tmp_path / "a.bmp"] * 2, slug="t")["title"]["position"] == "top"


def _narrow_left_column_page(px):
    # a top title that crosses 15-30% of the width, then a legend column and a chart with a gutter between them:
    # not a side title
    for i in range(30):
        _rect(px, 50 + i * 14, 80, 56 + i * 14, 104, (0, 40, 120))
    for k in range(5):
        _rect(px, 50, 200 + k * 30, 150, 210 + k * 30, (0, 0, 0))
    for k in range(20):
        _rect(px, 320, 200 + k * 20, 320 + 30 * (k + 1), 210 + k * 20, (0, 40, 120))


def test_a_gutter_under_a_top_title_is_not_a_side_title(tmp_path):
    from firm_memory.fidelity import heading
    p = se.measure_page(_bmp(tmp_path / "n.bmp", _narrow_left_column_page))
    assert p["title"]["position"] == "top" and abs(p["title"]["top"] - 80 / H) < 0.003 and p["margin"] < 0.06
    assert abs(heading(tmp_path / "n.bmp")["top"] - 80 / H) < 0.003


def test_title_confidence_drops_when_other_text_sits_left_of_the_title_on_its_rows(tmp_path):
    # the found "title" is not the leftmost text on its rows (the PJT panel-header case): unsure, so not 1.0
    def paint(px):
        _page(px)
        for i in range(8):
            _rect(px, 50 + i * 12, 82, 56 + i * 12, 100, (0, 0, 0))
    f = _bmp(tmp_path / "c.bmp", paint)
    assert se.measure_page(f)["title"]["flush"] is False
    assert se.measure_page(_bmp(tmp_path / "a.bmp", _page))["title"]["flush"] is True
    assert se.extract([f, f], slug="t")["confidence"]["title.top"] < 1.0
