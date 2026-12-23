"""Wave 4 Z: table micro-style measured from pixels and applied as opt-in profile fields."""
import re
import struct
import zipfile

from firm_memory import render_pptx as rp
from firm_memory import style_extract as se

W, H = 1000, 560


def _page(path, bold_row=4, fill_row=6, italic_row=2):
    """A white page holding one table: a dark header band, 9 body rows of 'glyph' stems (2 px stems on the bold
    row, slanted stems on the italic row, an indented label on it), a light fill behind one row."""
    px = [[(255, 255, 255)] * W for _ in range(H)]

    def box(x0, y0, x1, y1, c):
        for y in range(y0, y1):
            for x in range(x0, x1):
                px[y][x] = c

    def word(x0, y, n, stem=1, slant=0.0):
        for g in range(n):
            sx = lambda dy: x0 + g * 6 + round(slant * (10 - dy))
            for dy in range(10):
                box(sx(dy), y + dy, sx(dy) + stem, y + dy + 1, (20, 20, 20))
            for dy in (0, 9):   # serifs centred on the stem: no lean of their own
                box(sx(dy) - 1, y + dy, sx(dy) + stem + 1, y + dy + 1, (20, 20, 20))

    for i in range(24):                          # a title of glyph stems, so the content starts below it (a solid
        box(60 + i * 14, 20, 66 + i * 14, 44, (30, 40, 90))   # block would read as a filled badge, not a title)
    box(60, 100, 940, 130, (20, 50, 110))        # header band (white text is not ink)
    for c in (400, 560, 720, 860):
        box(c, 110, c + 40, 120, (250, 250, 250))
    for i in range(9):
        y = 145 + i * 30
        if i == fill_row:
            box(60, y - 8, 940, y + 18, (220, 230, 242))
        bold = i == bold_row
        word(70 + (14 if i == italic_row else 0), y, 12, 2 if bold else 1, 0.3 if i == italic_row else 0.0)
        for c in (400, 560, 720, 860):
            word(c, y, 5, 2 if bold else 1)
    data = b"".join(bytes(v for p in row for v in reversed(p)) + b"\0" * (-3 * W % 4) for row in reversed(px))
    path.write_bytes(struct.pack("<2sIHHI", b"BM", 54 + len(data), 0, 0, 54)
                     + struct.pack("<IiiHHIIiiII", 40, W, H, 1, 24, 0, len(data), 2835, 2835, 0, 0) + data)
    return path


def test_measure_table_reads_header_band_fill_bold_italic_and_indent(tmp_path):
    m = se.measure_table(_page(tmp_path / "t.bmp"))
    assert m["tables"] >= 1
    assert m["header_fill"] == "dark" and se.cdist(m["main"]["header_fill_color"], "14326E") < 0.08
    assert m["body_fill"] and se.cdist(m["main"]["body_fill_color"], "DCE6F2") < 0.05
    assert m["bold_rows"] and m["italic_rows"] and m["indent"]
    assert m["rows"] == "none" and m["header_rule"] == "none"
    plain = se.measure_table(_page(tmp_path / "u.bmp", bold_row=-1, fill_row=-1, italic_row=-1))
    assert not plain["bold_rows"] and not plain["body_fill"] and not plain["italic_rows"] and not plain["indent"]


def test_extract_table_votes_pages_into_opt_in_fields(tmp_path):
    pages = [_page(tmp_path / f"{i}.bmp") for i in range(2)] + [_page(tmp_path / "p.bmp", bold_row=-1)]
    prof = se.extract_table(pages, ["Revenue $1,204 1,283 1,330 (20) (46) Total $1,971"])
    t = prof["table"]
    assert t["header_color"] == "FFFFFF" and t["header_rule"] is None and t["row_rule"] is None
    assert "subtotal_fill" in t and t["ratio_italic"] is True and t["indent"] > 0
    assert prof["labels"]["bold_rows"] is True and prof["confidence"]["bold_rows"] == 0.67
    assert prof["numbers"] == {"negative": "parens", "dollar": "first_total"}


def test_number_format_from_text():
    assert se.number_format(["-1.6% -3.1 2.2 (no) 10.1%"])["negative"] == "minus"
    assert se.number_format(["$1.00 $2.00 $3.00 $4.00"])["dollar"] == "all"
    assert se.number_format(["1,000 2,000 3.5"])["dollar"] == "none"


def _spec():
    return {"spec": 2, "deck": {"firm": "Kestrel Lane Advisory"}, "slides": [{
        "layout": "tables", "title": "T", "subtitle": "", "footnotes": [], "source": "",
        "panels": [{"kind": "table", "title": "", "columns": ["$mm", "2026E", "2027E"], "rows": [
            {"cells": ["Revenue", "$1,124", "$1,221"]}, {"cells": ["% Growth", "6.4%", "-8.7%"]},
            {"cells": ["(-) D&A", "$(89)", "(92)"]}, {"cells": ["EBITDA", "$364", "$403"], "style": "subtotal"}]}]}]}


def _xml(p):
    return zipfile.ZipFile(p).read("ppt/slides/slide1.xml").decode()


def test_table_fields_are_opt_in_and_change_only_what_they_name(tmp_path):
    base = rp.load_style("jp-morgan")
    rp.render(_spec(), tmp_path / "a.pptx", (1333, 749), style=base)
    tb = dict(base["table"], header_rule=None, band_fill="EEEEEE", subtotal_bold=False, ratio_italic=False, indent=0)
    st = dict(base, table=tb, numbers=dict(base.get("numbers") or {}, negative="parens", dollar="first_total"))
    rp.render(_spec(), tmp_path / "b.pptx", (1333, 749), style=st)
    a, b = _xml(tmp_path / "a.pptx"), _xml(tmp_path / "b.pptx")
    assert "EEEEEE" not in a and "EEEEEE" in b
    assert ">(8.7%)<" in b and ">-8.7%<" in a
    assert ">(89)<" in b and ">$364<" in b and ">$1,124<" in b    # $ stays on the first and subtotal rows
    assert re.search(r'i="1"[^>]*>(?:(?!</a:r>).)*% Growth', a) and not re.search(r'i="1"[^>]*>(?:(?!</a:r>).)*% Growth', b)
    assert re.search(r'b="1"[^>]*>(?:(?!</a:r>).)*>EBITDA<', a) and not re.search(r'b="1"[^>]*>(?:(?!</a:r>).)*>EBITDA<', b)


# --- HOR-r3: per-book table grammar (firm_memory.table_style) ------------------------------------------------------
from firm_memory import table_style as ts  # noqa: E402

_G = {"header_fill": "182040", "header_text": {"color": "FFFFFF", "bold": True},
      "header_rule": {"form": "segments", "color": "4471C4", "pt": 1.5},
      "body": {"rule": ["B0B0B0", 0.5]},
      "summary": {"fill": "key", "rule_above": False, "box": "3055C7", "bold": True},
      "numbers": "center"}


def _texts(x):
    return re.findall(r"<a:t>([^<]*)</a:t>", x)


def test_no_grammar_changes_nothing(tmp_path):
    prof = rp.load_style("jp-morgan")
    assert ts.profile(prof, None) is prof
    assert ts.grammar_for("/corpus/edgar/0000/not-a-book/p1.jpg") is None
    rp.render(_spec(), tmp_path / "a.pptx", (1333, 749), style=prof)
    before = (tmp_path / "a.pptx").read_bytes()
    ts.post(tmp_path / "a.pptx", None)
    assert (tmp_path / "a.pptx").read_bytes() == before


def test_grammar_for_finds_the_book_of_a_page():
    g = ts.grammar_for("/x/edgar/0001140361-26-045394/ny20083135x2_exc12/ny20083135x2_exc12img07.jpg")
    assert g and g["book"] == "ny20083135x2_exc12" and g["trained_on"]
    for book, g in ts.GRAMMARS.items():   # every grammar cites pages of its own accession and never a test page
        assert g["book"] == book and g["trained_on"] and not set(g["trained_on"]) & set(ts.TEST_PAGES)


def test_profile_sets_only_renderer_keys():
    prof = rp.load_style("jp-morgan")
    out = ts.profile(prof, _G)
    t = out["table"]
    assert t["header_fill"] == "182040" and t["header_color"] == "FFFFFF" and t["header_bold"] is True
    # segments are drawn by post (which clears the header cells' border); the profile keeps the colour and weight,
    # because the renderer draws the rule above subtotal rows in the header rule's colour
    assert t["header_rule"] == ["4471C4", 1.5]
    assert ts.profile(prof, {"header_rule": {"form": "none"}})["table"].get("header_rule") == prof["table"].get("header_rule")
    assert t["row_rule"] == ["B0B0B0", 0.5]
    assert t["subtotal_fill"] == t["key_fill"] == prof["palette"]["tint"] and t["subtotal_bold"] is True
    assert prof["table"].get("header_fill") != "182040"  # input not mutated
    assert ts.profile(prof, dict(_G, body="none"))["table"]["row_rule"] is None
    assert ts.profile(prof, dict(_G, summary={"fill": None}))["table"]["key_fill"] is None
    keep = ts.profile(prof, {"book": "b"})                # absent fields keep the renderer's drawing
    assert keep["table"] == prof["table"]


def test_post_draws_segments_box_and_centres_without_touching_text(tmp_path):
    prof = ts.profile(rp.load_style("jp-morgan"), _G)
    p = tmp_path / "a.pptx"
    rp.render(_spec(), p, (1333, 749), style=prof)
    a = _xml(p)
    ts.post(p, _G)
    b = _xml(p)
    assert _texts(a) == _texts(b)                         # never a cell's text
    segs = re.findall(r'name="Header rule: [^"]*"', b)
    assert len(segs) == 3 and "4471C4" in b                # one segment per non-blank header cell (3 columns)
    tbl = b[b.index("<a:tbl>"):b.index("</a:tbl>")]
    rows = re.findall(r"<a:tr .*?</a:tr>", tbl, re.S)
    assert 'algn="r"' not in "".join(rows[1:]) and 'algn="ctr"' in rows[1]   # numbers centred
    assert re.search(r'<a:pPr algn="l"', rows[1])            # labels stay left
    last = rows[-1]                                          # the subtotal row: boxed, no separate rule above
    assert last.count('<a:lnT w="19050"><a:solidFill><a:srgbClr val="3055C7"/>') == 3
    assert '<a:lnL w="19050"><a:solidFill><a:srgbClr val="3055C7"/>' in last
    assert '<a:lnR w="19050"><a:solidFill><a:srgbClr val="3055C7"/>' in last
    ts.post(p, dict(_G, header_rule={"form": "continuous", "color": "000000", "pt": 0.75},
                    summary={"rule_above": False}, numbers="right"))
    c = _xml(p)
    assert len(re.findall(r'name="Header rule: ', c)) == 3   # idempotent on a second pass: nothing added


def test_post_removes_rule_above_summary(tmp_path):
    g = {"summary": {"rule_above": False}}
    p = tmp_path / "a.pptx"
    rp.render(_spec(), p, (1333, 749), style=rp.load_style("jp-morgan"))
    ts.post(p, g)
    rows = re.findall(r"<a:tr .*?</a:tr>", _xml(p), re.S)
    assert '<a:lnT w="0"><a:noFill/></a:lnT>' in rows[-1] and rows[-1].count("<a:lnT w=\"0\">") == 3
