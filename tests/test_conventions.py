from firm_memory import conventions as cv


def test_number_reads_formats_and_skips_text():
    assert cv.number("(1,234.5)")["neg_paren"] and cv.number("(1,234.5)")["sep"] and cv.number("(1,234.5)")["dec"] == 1
    assert cv.number("-$12")["neg_minus"] and cv.number("9.5 x")["kind"] == "x" and cv.number("5.0 %")["pct_space"]
    assert cv.number("2026")["sep"] is None and cv.number("$4.91 (3)")["neg_paren"] is False
    for text in ("n.a.", "9/30/2025", "Fully diluted, as of October 21, 2026", "Mid-year"):
        assert cv.number(text) is None


def test_formats_flags_mixed_conventions_within_a_table_only():
    clean = [["", "2026E", "2027E"], ["Revenue", "$5,722", "$6,007"], ["Capex", "(21)", "(23)"], ["Margin", "9.3%", "9.9%"]]
    assert cv.formats([clean]) == []
    mixed = [r[:] for r in clean] + [["Taxes", "-15", "-16"], ["Debt", "5722", "6.00%"]]
    found = {f[1] for f in cv.formats([mixed])}
    assert found == {"neg", "sep", "dec"}


def test_source_units_alignment_and_palette():
    slide = {"subtitle": "", "panels": [{"kind": "table", "title": "Build", "columns": ["", "2026E"],
                                          "rows": [{"cells": ["Revenue", "5,722"]}]}]}
    assert cv.source_units(slide) == ["source", "units"]
    slide.update(subtitle="($ in millions)", source="Source: Company filings")
    assert cv.source_units(slide) == []
    xml = ('<a:tbl><a:tr h="1"><a:tc><a:t>x</a:t></a:tc><a:tc><a:t>2026E</a:t></a:tc></a:tr>'
           '<a:tr h="1"><a:tc><a:pPr algn="l"/><a:t>Revenue</a:t></a:tc><a:tc><a:pPr algn="ctr"/><a:t>5,722</a:t></a:tc>'
           '</a:tr></a:tbl><a:srgbClr val="0B2D5B"/><a:srgbClr val="ED7D31"/><a:srgbClr val="7F7F7F"/>')
    assert cv.alignment(xml) == [(0, 1, ["ctr"])]
    assert cv.off_palette(xml) == ["ED7D31"]
