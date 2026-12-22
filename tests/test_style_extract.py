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
    assert prof["font"] == "Arial"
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
