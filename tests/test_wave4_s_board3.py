import random

from scripts.wave4_s_board3 import (
    _ratio_row, elements, reformat, seed_align, seed_colour, seed_type, sequence,
)

CELL = '<a:tc><a:txBody><a:p><a:pPr algn="r"/><a:r><a:rPr sz="{sz}"/><a:t>{t}</a:t></a:r></a:p></a:txBody></a:tc>'


def _table(name, rows, sz=1000):
    trs = "".join('<a:tr h="100">' + "".join(CELL.format(sz=sz, t=t) for t in r) + "</a:tr>" for r in rows)
    return (f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="2" name="{name}"/></p:nvGraphicFramePr>'
            f'<a:tbl>{trs}</a:tbl></p:graphicFrame>')


def _slide(*shapes):
    return "<p:sld><p:cSld><p:spTree>" + "".join(shapes) + "</p:spTree></p:cSld></p:sld>"


def test_elements_finds_top_level_shapes_by_name():
    xml = _slide(_table("Table: A", [["x"]]), '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Title"/></p:nvSpPr></p:sp>')
    assert [n for _, _, n in elements(xml)] == ["Table: A", "Title"]


def test_reformat_keeps_the_value():
    assert reformat("(6.1%)", "minus") == "-6.1%"
    assert reformat("2,636", "nocomma") == "2636"
    assert reformat("(9)", "dollar") == "($9)"
    assert reformat("15.7%", "decimal") == "15.70%"
    assert reformat("n.a.", "decimal") == "n.a."


def test_ratio_row_brackets_negatives_and_skips_text():
    row = _ratio_row("r", ["a", "50", "-9", "n.a."], ["b", "200", "100", "5"])
    assert row["cells"] == ["r", "25.0%", "(9.0%)", "n.a."]


def test_seed_align_leaves_header_and_other_columns():
    xml = _slide(_table("Table: T", [["h1", "h2"], ["1", "2"], ["3", "4"]]))
    out = seed_align(xml, "mild", {"table": "Table: T", "cols": {1: "ctr"}})
    assert out.count('algn="ctr"') == 2 and out.count('algn="r"') == 4


def test_seed_type_only_touches_named_shape_and_floors():
    xml = _slide(_table("Table: A", [["1"]]), _table("Table: B", [["2"]]).replace('id="2"', 'id="4"'))
    out = seed_type(xml, "mild", {"shapes": {"Table: A": -8}})
    assert 'sz="500"' in out and 'sz="1000"' in out


def test_seed_colour_raises_when_colour_absent():
    xml = _slide(_table("Table: A", [["1"]]).replace("<a:tbl>", '<a:srgbClr val="C3E8F8"/><a:tbl>'))
    assert 'val="E2EFDA"' in seed_colour(xml, "mild", {"shapes": ["Table"], "from": "C3E8F8", "to": "E2EFDA"})
    try:
        seed_colour(xml, "mild", {"shapes": ["Table"], "from": "000000", "to": "E2EFDA"})
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError")


def test_sequence_spaces_bases_and_places_repeats():
    items = ([{"pid": f"B{b}", "base": f"B{b}", "kind": "clean", "severity": None} for b in range(8)]
             + [{"pid": f"B{b}-{s}", "base": f"B{b}", "kind": "seeded", "severity": s}
                for b in range(8) for s in ("mild", "strong")])
    seq = sequence(items, random.Random(1))
    assert len(seq) == len(items) + 6
    for i, x in enumerate(seq):
        assert all(seq[j]["base"] != x["base"] for j in range(i + 1, min(i + 4, len(seq))))
        if x["repeat_of"]:
            first = next(k for k, y in enumerate(seq) if y["pid"] == x["pid"])
            assert 8 <= i - first <= 14 and first < len(items) // 2
