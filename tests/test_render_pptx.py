import copy
import re
import shutil
import zipfile

import pytest

from firm_memory.render_pptx import render, to_png

# Figures from the Morgan Stanley football field and comps in the Soho House proxy (corpus/edgar/0001140361-25-035726).
EXAMPLE = {
    "spec": 1,
    "deck": {"company": "Soho House & Co", "firm": "Kestrel Lane Advisory", "date": "August 2025",
             "status": "Preliminary draft"},
    "slides": [
        {"layout": "football_field",
         "title": "Summary of valuation analyses", "subtitle": "Implied value per share ($); balance sheet data as of Q2 2025",
         "axis": {"min": 3, "max": 11, "step": 1, "format": "$0.00"},
         "lines": [{"label": "Unaffected price", "value": "4.91"},
                   {"label": "Adj. unaffected", "value": "5.16"},
                   {"label": "Offer price", "value": "9.00", "emphasis": True}],
         "groups": [
             {"name": "Valuation methodologies", "rows": [
                 {"label": "Comparable companies", "basis": "10.25x–11.25x 2025F EBITDA",
                  "low": "6.19", "high": "7.23",
                  "alt": {"label": "Consensus", "low": "4.27", "high": "5.12"}},
                 {"label": "Precedent transactions", "basis": "30%–60% premium to unaffected price",
                  "low": "6.38", "high": "7.86",
                  "alt": {"label": "Adj. unaffected", "low": "6.71", "high": "8.26"}},
                 {"label": "Sum of the parts", "basis": "Segment multiples on 2025F EBITDA",
                  "low": "5.77", "high": "7.85"},
                 {"label": "Discounted cash flow", "basis": "12.2%–13.5% WACC; 9.75x–10.75x exit",
                  "low": "8.64", "high": "10.30", "markers": [{"label": "Midpoint", "value": "9.47"}]}]},
             {"name": "For reference only", "reference": True, "rows": [
                 {"label": "Recent unaffected range", "basis": "Low 6 Jul 2024; high 26 Aug 2024",
                  "low": "4.55", "high": "6.33", "markers": [{"label": "1M VWAP", "value": "4.92"}]},
                 {"label": "Analyst price targets", "basis": "Unaffected; average $7.17",
                  "low": "5.50", "high": "9.00", "markers": [{"label": "Average", "value": "7.17"}]},
                 {"label": "Levered cash buyer", "basis": "20%–25% target IRR; 9.75x–10.75x exit",
                  "low": "7.37", "high": "9.65",
                  "alt": {"label": "17.5% margin", "low": "6.27", "high": "7.03"}}]}],
         "footnotes": ["Bridge from equity value to aggregate value includes $887mm of net debt and non-controlling interest per Q2 2025 balance sheet.",
                       "Unaffected date as of 18 December 2024, immediately prior to announcement of Consortium offer."],
         "source": "Proxy statement, summary of financial analyses; broker estimates; public filings."},
        {"layout": "tables",
         "title": "Comparable companies analysis", "subtitle": "Implied valuation for the Company ($mm, unless otherwise noted)",
         "panels": [
             {"title": "Selected public companies", "kind": "table",
              "columns": ["Company", "AV ($bn)", "2025E AV/EBITDA", "2026E AV/EBITDA"],
              "align": ["left", "right", "right", "right"],
              "rows": [{"cells": ["Vail Resorts", "9.4", "9.6x", "9.1x"]},
                       {"cells": ["Marriott", "86.1", "17.1x", "15.9x"]},
                       {"cells": ["Hilton", "72.8", "18.6x", "17.0x"]},
                       {"cells": ["Life Time", "9.9", "10.4x", "9.3x"]},
                       {"cells": ["Planet Fitness", "11.6", "17.9x", "15.8x"]},
                       {"cells": ["Median", "", "13.0x", "12.3x"], "style": "subtotal"},
                       {"cells": ["Soho House (unaffected)", "1.9", "9.0x", "8.1x"], "style": "highlight"}]},
             {"title": "Key terms", "kind": "labelled",
              "rows": [{"cells": ["Offer price", "$9.00 per share in cash"]},
                       {"cells": ["Equity value", "$1,784mm, on 198.2mm diluted shares"]},
                       {"cells": ["Applied multiple", "10.25x–11.25x 2025F EBITDA, anchored on Vail Resorts' 9.6x with a premium for growth"]}]}],
         "footnotes": ["Market data as of 18 December 2024."],
         "source": "Public filings, budget, projections."}],
}


def _render(tmp_path, spec=EXAMPLE):
    out = tmp_path / "deck.pptx"
    render(spec, out)
    return out


def _slide(out, n):
    with zipfile.ZipFile(out) as z:
        return z.read(f"ppt/slides/slide{n}.xml").decode()


def _shape(xml, name):
    """(x, y, w, h) of the shape whose cNvPr name is `name`."""
    m = re.search(rf'name="{re.escape(name)}".*?<a:off x="(-?\d+)" y="(-?\d+)"/><a:ext cx="(\d+)" cy="(\d+)"/>', xml, re.S)
    assert m, name
    return tuple(int(v) for v in m.groups())


def test_package_has_parts_and_one_slide_per_spec_slide(tmp_path):
    out = _render(tmp_path)
    with zipfile.ZipFile(out) as z:
        names = set(z.namelist())
        assert z.testzip() is None
        pres = z.read("ppt/presentation.xml").decode()
        ct = z.read("[Content_Types].xml").decode()
    for part in ("[Content_Types].xml", "_rels/.rels", "ppt/presentation.xml", "ppt/_rels/presentation.xml.rels",
                 "ppt/slideMasters/slideMaster1.xml", "ppt/slideLayouts/slideLayout1.xml", "ppt/theme/theme1.xml",
                 "docProps/core.xml", "docProps/app.xml"):
        assert part in names
    slides = sorted(n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n))
    assert len(slides) == len(EXAMPLE["slides"]) == pres.count("<p:sldId ")
    assert 'cx="12192000" cy="6858000"' in pres  # 16:9
    for s in slides:
        assert f'PartName="/{s}"' in ct


def test_bars_are_proportional_to_values(tmp_path):
    xml = _slide(_render(tmp_path), 1)
    dcf, comps = _shape(xml, "Bar: Discounted cash flow"), _shape(xml, "Bar: Comparable companies")
    # x = x0 + (v - min) * k for both bars: solve from one, check the other
    k = dcf[2] / (10.30 - 8.64)
    assert comps[2] / (7.23 - 6.19) == pytest.approx(k, rel=0.01)
    assert (dcf[0] - comps[0]) / k == pytest.approx(8.64 - 6.19, rel=0.01)
    offer = _shape(xml, "Line: Offer price")
    assert (offer[0] - comps[0]) / k == pytest.approx(9.00 - 6.19, rel=0.01)


def test_tables_are_real_and_numbers_right_aligned(tmp_path):
    xml = _slide(_render(tmp_path), 2)
    assert xml.count("<a:tbl>") == 2
    cell = re.search(r'<a:tc>(?:(?!</a:tc>).)*?>9\.6x</a:t>', xml, re.S).group(0)
    assert 'algn="r"' in cell
    name = re.search(r'<a:tc>(?:(?!</a:tc>).)*?>Vail Resorts</a:t>', xml, re.S).group(0)
    assert 'algn="r"' not in name
    median = re.search(r'<a:tc>(?:(?!</a:tc>).)*?>Median</a:t>', xml, re.S).group(0)
    assert 'b="1"' in median


def test_no_pictures_and_dashed_reference_lines(tmp_path):
    out = _render(tmp_path)
    with zipfile.ZipFile(out) as z:
        assert not [n for n in z.namelist() if n.startswith("ppt/media/")]
    xml = _slide(out, 1)
    assert "<p:pic>" not in xml
    line = re.search(r'name="Line: Unaffected price".*?</p:cxnSp>', xml, re.S).group(0)
    assert "<a:prstDash" in line
    assert 'prst="diamond"' in xml


def test_overlong_table_raises(tmp_path):
    spec = copy.deepcopy(EXAMPLE)
    spec["slides"][1]["panels"][0]["rows"] *= 8
    with pytest.raises(ValueError):
        render(spec, tmp_path / "x.pptx")


def test_text_too_long_for_cell_raises(tmp_path):
    spec = copy.deepcopy(EXAMPLE)
    spec["slides"][1]["panels"][0]["rows"][0]["cells"][1] = "9.4 " * 200
    with pytest.raises(ValueError):
        render(spec, tmp_path / "x.pptx")


@pytest.mark.skipif(not (shutil.which("soffice") or shutil.os.path.exists("/opt/homebrew/bin/soffice")),
                    reason="LibreOffice not installed")
def test_to_png_one_image_per_slide(tmp_path):
    pngs = to_png(_render(tmp_path), tmp_path / "png")
    assert len(pngs) == len(EXAMPLE["slides"])
    for p in pngs:
        assert p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" and p.stat().st_size > 5000


def test_four_by_three_sets_size_and_stays_on_the_slide(tmp_path):
    out = tmp_path / "43.pptx"
    render(EXAMPLE, out, size=(1024, 768))
    with zipfile.ZipFile(out) as z:
        assert '<p:sldSz cx="12192000" cy="9144000"/>' in z.read("ppt/presentation.xml").decode()
    for n in (1, 2):
        xml = _slide(out, n)
        for x, y, w, h in re.findall(r'<a:off x="(-?\d+)" y="(-?\d+)"/><a:ext cx="(\d+)" cy="(\d+)"/>', xml):
            assert 0 <= int(x) and int(x) + int(w) <= 12192000
            assert 0 <= int(y) and int(y) + int(h) <= 9144000


@pytest.mark.parametrize("size", [(1600, 900), (1024, 768)])
def test_fourteen_row_football_field_fits(tmp_path, size):
    spec = copy.deepcopy(EXAMPLE)
    g = spec["slides"][0]["groups"]
    g[0]["rows"] = g[0]["rows"] * 2 + g[0]["rows"][:3]
    assert sum(len(x["rows"]) for x in g) == 14  # spec.check's maximum
    render(spec, tmp_path / "big.pptx", size=size)


def _tables_spec(panels, **kw):
    return {"spec": 1, "deck": {"company": "Acme", "firm": "Kestrel Lane Advisory", "date": "May 2025"},
            "slides": [dict({"layout": "tables", "title": "T", "panels": panels}, **kw)]}


def test_a_narrow_two_column_panel_with_long_labels_fits_beside_a_wide_table(tmp_path):
    wide = {"kind": "table", "title": "Premiums", "columns": ["Percentile", "1 Day Prior", "1 Week Prior", "1 Month Prior"],
            "rows": [{"cells": ["75th Percentile", "70.3%", "72.8%", "72.7%"]}, {"cells": ["25th Percentile", "20.6%", "23.1%", "25.5%"]}]}
    narrow = {"kind": "table", "title": "Implied value", "columns": ["Metric", "Value"],
              "rows": [{"cells": ["Unaffected share price as of September 23, 2025", "$7.77"]},
                       {"cells": ["Illustrative reference premium range", "20.6% – 72.8%"]},
                       {"cells": ["Implied equity value per share", "$9.37 – $13.43"]},
                       {"cells": ["Merger consideration per share", "$9.65"]},
                       {"cells": ["Premium to unaffected price", "24.2%"]}]}
    _render(tmp_path, _tables_spec([wide, narrow]))


def test_seventeen_row_four_column_table_fits_with_notes(tmp_path):
    rows = [{"cells": [f"Acquirer {i} / Target {i}", "Mar-2024", "$1,234", "12.5x"]} for i in range(17)]
    _render(tmp_path, _tables_spec([{"kind": "table", "title": "Selected transactions",
                                     "columns": ["Acquirer / Target", "Date", "Value ($m)", "EV/EBITDA"], "rows": rows}],
                                   footnotes=["(1) Note one.", "(2) Note two."], source="Proxy statement."))


def test_source_and_notes_are_shown_as_written(tmp_path):
    out = _render(tmp_path, _tables_spec([{"kind": "table", "title": "p", "columns": ["a", "b"], "rows": [{"cells": ["x", "1.0x"]}]}],
                                         footnotes=["(1) First note."], source="Source: Proxy statement."))
    xml = _slide(out, 1)
    assert "Source: Source:" not in xml and "Source: Proxy statement." in xml
    assert "(1) First note." in xml and "1. (1)" not in xml


def test_real_failing_shapes_fit_side_by_side_or_stacked(tmp_path):
    # shapes of two real specs from the H25 pilot that did not fit
    deals = {"kind": "table", "title": "Selected Merger and Acquisition Transactions",
             "columns": ["Announced", "Acquiror", "Target", "EV / LTM Adj. EBITDA – NCI"],
             "rows": [{"cells": ["Mar-2024", "Bain Capital Private Equity, LP", "Surgery Center Holdings of America", "12.5x"]}] * 17}
    implied = {"kind": "table", "title": "Implied Value per Share ($ in millions, except per share data)",
               "columns": ["CY2026E Adj. EBITDA – NCI", "Selected Reference Range", "Implied Value per Share", "Per Share Consideration"],
               "rows": [{"cells": ["$414", "11.0x – 14.0x", "$15.00 – $24.50", "$25.00"]}]}
    notes = ["(1) " + "Long footnote text about the analysis. " * 5] * 3
    _render(tmp_path, _tables_spec([deals, implied], footnotes=notes, source="Proxy statement. " * 6))
    narrow = {"kind": "table", "title": "Implied value", "columns": ["Metric", "Value"],
              "rows": [{"cells": ["Implied equity value per share at the illustrative premium range", "$9.37 – $13.43"]}] * 5}
    wide = {"kind": "table", "title": "Premiums", "columns": ["Percentile", "1 Day Prior", "1 Week Prior", "1 Month Prior"],
            "rows": [{"cells": ["75th Percentile", "70.3%", "72.8%", "72.7%"]}] * 2}
    _render(tmp_path, _tables_spec([wide, narrow], footnotes=notes[:2]))


def test_empty_cells_carry_a_sized_character_so_rows_keep_their_height(tmp_path):
    # LibreOffice sizes an empty cell at its default 18pt, which made summary rows overflow into the notes
    out = _render(tmp_path, _tables_spec([{"kind": "table", "title": "p", "columns": ["a", "b", "c"],
                                           "rows": [{"cells": ["High", "", "21.5x"], "style": "subtotal"}]}]))
    assert "<a:t></a:t>" not in _slide(out, 1)


def test_only_the_first_of_consecutive_summary_rows_gets_the_dark_rule(tmp_path):
    rows = [{"cells": ["Deal", "9.0x"]}] + [{"cells": [k, "9.0x"], "style": "subtotal"} for k in ("High", "Mean", "Low")]
    out = _render(tmp_path, _tables_spec([{"kind": "table", "title": "p", "columns": ["a", "b"], "rows": rows}]))
    drawn = re.findall(r"<a:lnT[^>]*>(?:(?!</a:lnT>).)*solidFill", _slide(out, 1), re.S)
    assert len(drawn) == 2  # one per cell of the first summary row


# --- Soho House native study (docs/research/2026-12-22-soho-native.md) ---------------------------------------

def _stress():
    import importlib.util
    from pathlib import Path
    path = Path(__file__).parents[1] / "scripts" / "render_stress.py"
    spec = importlib.util.spec_from_file_location("render_stress", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_default_output_is_byte_identical_to_the_frozen_renderer_wherever_it_succeeded():
    import json
    from pathlib import Path
    stress = _stress()
    golden = json.loads((Path(__file__).parent / "fixtures" / "render_golden.json").read_text())
    makers = {**stress.KINDS, "example": lambda s: (EXAMPLE, tuple(map(int, s.split("x"))))}
    checked = 0
    for key, want in golden.items():
        if key.startswith("_") or want is None:
            continue
        kind, seed = key.split("/")
        status, got = stress.attempt(*makers[kind](seed if kind == "example" else int(seed)))
        assert (status, got) == ("ok", want), key
        checked += 1
    assert checked > 500


def test_na_endpoints_render_instead_of_crashing(tmp_path):
    spec = copy.deepcopy(EXAMPLE)
    rows = spec["slides"][0]["groups"][0]["rows"]
    rows[0]["low"] = "n.a."                       # one-sided range (KORE: nonmeaningful 2026E EBITDA low)
    rows[1]["high"] = "n.a."
    rows[2]["low"] = rows[2]["high"] = "n.a."
    rows[3]["markers"] = [{"label": "Midpoint", "value": "n.a."}]
    rows[1]["alt"]["low"] = "n.a."
    spec["slides"][0]["lines"].append({"label": "52-week high", "value": "n.a."})
    out = tmp_path / "na.pptx"
    render(spec, out)
    xml = _slide(out, 1)
    assert "Low: n.a." in xml and "High: n.a." in xml and ">n.a.<" in xml
    assert "Bar: Comparable companies" not in xml and "Tick: Comparable companies" in xml
    assert "Line: 52-week high" not in xml and "Marker: Discounted cash flow" not in xml


def test_a_long_highlighted_cell_beside_other_panels_is_not_a_crash(tmp_path):
    # H25-GPT FONAR draft: _natural measures highlight rows in regular weight but they are wrapped in bold, so with
    # side-by-side widths (no spare) the bold cell did not fit, _wrap returned None and len(None) raised TypeError
    flows = {"kind": "table", "title": "Projected Unlevered Cash Flows",
             "columns": ["($ in thousands)", "Years 1–10E", "Terminal: Year 11E"],
             "rows": [{"cells": ["Unlevered, after-tax free cash flow", "n.a.", "n.a."], "style": "subtotal"}]}
    method = {"kind": "labelled", "title": "Methodology and Key Assumptions", "rows": [
        {"cells": ["Discount rate", "WACC: 14.5%; cost of equity: approximately 16.2%; after-tax cost of debt: approximately 4.6%"]},
        {"cells": ["Terminal value", "Gordon Growth Model; perpetual growth: 2.0%; reported terminal multiple: 8.0x"]}]}
    bridge = {"kind": "table", "title": "Reported Equity Value Bridge", "columns": ["($ in thousands)", "Value"],
              "rows": [{"cells": ["Equity value before minority interest (1)", "$142,376"], "style": "subtotal"},
                       {"cells": ["Less: Minority interest adjustment at 29.37%", "(41,816)"]},
                       {"cells": ["Reported common equity value range", "$97,600–$104,000"], "style": "highlight"}]}
    render(_tables_spec([flows, method, bridge]), tmp_path / "x.pptx")


SOHO_PREMIUMS = [  # shape of the Soho native draft that failed: 16 x 5 deals, 4 x 5 statistics, 2 x 3 implied value
    {"kind": "table", "title": "16 Selected Transactions – Premium Paid",
     "columns": ["Announced", "Target", "Acquiror", "1-Day Prior", "Unaffected"],
     "rows": [{"cells": ["Mar 2021", "Extended Stay America", "Blackstone / Starwood", "21%", "21%"]}] * 16},
    {"kind": "table", "title": "Summary Premiums",
     "columns": ["Statistic", "Selected (16): 1-Day", "Selected (16): Unaffected", "Take-Private (10): 1-Day",
                 "Take-Private (10): Unaffected"],
     "rows": [{"cells": ["Bottom Quartile", "7%", "30%", "6%", "17%"], "style": "highlight"}] * 4},
    {"kind": "table", "title": "Implied Value per Share of Common Stock",
     "columns": ["Benchmark", "Premium Applied", "Implied Value per Share"],
     "rows": [{"cells": ["Adjusted Unaffected Stock Price (1)", "30% – 60%", "$6.71 – $8.26"]}] * 2}]


def test_column_fallback_puts_the_long_table_beside_a_stack_of_the_others(tmp_path):
    notes = ["Note: Screen: relevant industries since 2004; publicly traded target; controlling stake acquired; cash "
             "consideration. Controlling shareholder take-privates are a separate set of 10.",
             "Note: Applied range reflects professional judgment and experience.",
             "(1) Unaffected Stock Price plus 5%, the calculated average increase in comparable companies' share "
             "prices from the trading day after the Unaffected Date through August 8, 2025."]
    spec = _tables_spec(SOHO_PREMIUMS, subtitle="Cash acquisitions of control of public targets since 2004",
                        footnotes=notes, source="Morgan Stanley analysis, per Soho House proxy statement.")
    with pytest.raises(ValueError, match="does not fit"):
        render(spec, tmp_path / "default.pptx")
    out = tmp_path / "column.pptx"
    render(spec, out, column_fallback=True)
    xml = _slide(out, 1)
    deals = _shape(xml, "Table: 16 Selected Transactions – Premium Paid")
    stats = _shape(xml, "Table: Summary Premiums")
    implied = _shape(xml, "Table: Implied Value per Share of Common Stock")
    assert deals[0] < stats[0] == implied[0]                     # long table left, the others stacked right
    assert stats[1] + stats[3] < implied[1]                      # in spec order, without overlap
    assert deals[0] + deals[2] < stats[0]


# --- spec v2: renderer ceiling (docs/research/2026-12-22-renderer-ceiling.md) --------------------------------

STRIP = {"header": "Share Price", "values": ["3", "5", "7", "9", "11"], "rows": [
    {"label": "Prem. to unaffected", "cells": ["(39%)", "2%", "43%", "83%", "124%"]},
    {"label": "Equity value ($bn)", "cells": ["0.6", "1.0", "1.4", "1.8", "2.2"], "style": "highlight"}]}
GRID = {"title": "Implied equity value per share", "kind": "grid", "row_header": "WACC",
        "col_header": "Perpetuity Growth Rate", "columns": ["1.5%", "2.0%", "2.5%"],
        "rows": [{"label": "10.0%", "cells": ["$22.60", "$23.88", "$25.33"]},
                 {"label": "11.0%", "cells": ["$18.42", "$19.36", "$20.41"]},
                 {"label": "12.0%", "cells": ["$15.04", "$15.75", "$16.54"]}]}


def _v2(slide):
    return {"spec": 2, "deck": EXAMPLE["deck"], "slides": [slide]}


def _frame(xml, name):
    """(x, y, column widths, row heights) of the table graphicFrame named `name`."""
    m = re.search(rf'name="{re.escape(name)}".*?<p:xfrm><a:off x="(\d+)" y="(\d+)"/>.*?<a:tblGrid>(.*?)</a:tblGrid>'
                  rf'(.*?)</a:tbl>', xml, re.S)
    assert m, name
    cols = [int(v) for v in re.findall(r'gridCol w="(\d+)"', m.group(3))]
    return int(m.group(1)), int(m.group(2)), cols, m.group(4)


def test_v2_keys_are_inert_in_a_v1_spec(tmp_path):
    plain, extra = _render(tmp_path), tmp_path / "extra.pptx"
    spec = copy.deepcopy(EXAMPLE)
    spec["slides"][0]["strip"] = STRIP
    spec["slides"][1]["panels"][0]["spanners"] = [{"label": "AV/EBITDA", "from": 2, "to": 3}]
    render(spec, extra)
    assert _slide(plain, 1) == _slide(extra, 1) and _slide(plain, 2) == _slide(extra, 2)


def test_strip_cells_sit_under_their_axis_values(tmp_path):
    slide = copy.deepcopy(EXAMPLE["slides"][0])
    slide["strip"] = STRIP
    out = tmp_path / "s.pptx"
    render(_v2(slide), out)
    xml = _slide(out, 1)
    for v, cell in (("5", "2%"), ("9", "83%")):
        gx, _, gw, _ = _shape(xml, f"Gridline {v}")
        x, _, w, _ = _shape(xml, f"Strip: Prem. to unaffected {v}")
        assert abs((x + w / 2) - (gx + gw / 2)) < 2000
        assert f">{cell}<" in xml
    _, gy, _, gh = _shape(xml, "Gridline 9")
    _, sy, _, _ = _shape(xml, "Strip: Equity value ($bn) 9")
    assert sy > gy + gh                                    # the strip sits below the chart
    assert "Tick 9" not in xml                             # the strip's header row replaces the tick labels


def test_strip_needs_one_cell_per_value(tmp_path):
    slide = copy.deepcopy(EXAMPLE["slides"][0])
    slide["strip"] = copy.deepcopy(STRIP)
    slide["strip"]["rows"][0]["cells"].pop()
    with pytest.raises(ValueError, match="strip"):
        render(_v2(slide), tmp_path / "s.pptx")


def test_close_share_prices_keep_distinct_centred_columns(tmp_path):
    slide = copy.deepcopy(EXAMPLE["slides"][0])
    prices = ["4.91", "5.88", "6.05", "8"]
    slide["strip"] = {"values": prices, "rows": [
        {"label": "Premium", "cells": ["0%", "20%", "23%", "63%"]},
        {"label": "Value", "cells": ["491", "588", "605", "800"], "style": "highlight"}]}
    out = tmp_path / "s.pptx"
    render(_v2(slide), out, size=(1056, 816))
    xml = _slide(out, 1)
    x0 = _shape(xml, "Gridline 5")[0]
    step = _shape(xml, "Gridline 6")[0] - x0
    columns = []
    for name in ["Strip value ", "Strip: Premium ", "Strip: Value "]:
        spans = [(_shape(xml, name + v)[0], _shape(xml, name + v)[2]) for v in prices]
        assert all(x + w <= nxt + 1 for (x, w), (nxt, _) in zip(spans, spans[1:]))
        for v, (x, w) in zip(prices, spans):
            anchor = x0 + (float(v) - 5) * step
            assert x < anchor < x + w
        columns.append(spans)
    assert columns[0] == columns[1] == columns[2]
    last_x, last_w = columns[0][-1]
    assert abs(last_x + last_w / 2 - _shape(xml, "Gridline 8")[0]) < 2000
    anchors = {name: attrs for name, attrs in re.findall(
        r'name="Strip anchor ([\d.]+)".*?<a:xfrm([^>]*)>', xml, re.S)}
    assert 'flipH="1"' in anchors["5.88"]
    assert 'flipH' not in anchors["6.05"]


@pytest.mark.parametrize("values", [["6", "5"], ["5", "5.00"], ["4.999", "5", "5.001"]])
def test_unresolvable_price_strip_fails_before_export(tmp_path, values):
    slide = copy.deepcopy(EXAMPLE["slides"][0])
    slide["strip"] = {"values": values, "rows": [{"label": "Delta", "cells": ["10%"] * len(values)}]}
    with pytest.raises(ValueError, match="strip"):
        render(_v2(slide), tmp_path / "s.pptx")


def test_v2_price_labels_keep_one_value_and_the_qualifier(tmp_path):
    slide = copy.deepcopy(EXAMPLE["slides"][0])
    slide["lines"] = [{"label": "Closing price $5.18 (12/01/25)", "value": "5.18"}]
    out = tmp_path / "p.pptx"
    render(_v2(slide), out)
    xml = _slide(out, 1)
    label = _drawn(re.search(r'name="Line label: [^"]*".*?</p:sp>', xml, re.S).group(0))
    assert " ".join(label).count("$5.18") == 1
    assert "(12/01/25)" in " ".join(label)


@pytest.mark.parametrize("fail", [True, False])
def test_width_cache_is_render_local_and_face_specific(monkeypatch, tmp_path, fail):
    from firm_memory import render_pptx as rp

    words = "Restricted budget"
    regular = rp.text_w(words, 9)
    other = rp._FACES["Work Sans"]["w"]
    assert rp._ADVANCES.get() is None

    def draw(*args):
        assert rp._ADVANCES.get() == {}
        assert rp.text_w(words, 9) == regular
        assert rp.text_w(words, 18) == 2 * regular
        monkeypatch.setattr(rp, "_AW", other)
        assert rp.text_w(words, 9) != regular
        if fail:
            raise ValueError("fit")

    monkeypatch.setattr(rp, "_render", draw)
    if fail:
        with pytest.raises(ValueError, match="fit"):
            rp.render({}, tmp_path / "x.pptx")
    else:
        rp.render({}, tmp_path / "x.pptx")
    assert rp._ADVANCES.get() is None


def test_v2_price_does_not_absorb_a_different_axis_unit(tmp_path):
    slide = copy.deepcopy(EXAMPLE["slides"][0])
    slide["axis"]["format"] = "A$0.00"
    slide["lines"] = [{"label": "US close US$5.18", "value": "5.18"}]
    out = tmp_path / "p.pptx"
    render(_v2(slide), out)
    xml = _slide(out, 1)
    label = _drawn(re.search(r'name="Line label: [^"]*".*?</p:sp>', xml, re.S).group(0))
    assert " ".join(label) == "US close US$5.18 A$5.18"


def test_strip_cannot_put_different_metrics_below_identical_printed_prices(tmp_path):
    slide = copy.deepcopy(EXAMPLE["slides"][0])
    slide["axis"]["format"] = "$0"
    slide["strip"] = {"values": ["5.88", "6.05"], "rows": [{"label": "Delta", "cells": ["20%", "23%"]}]}
    with pytest.raises(ValueError, match="strip"):
        render(_v2(slide), tmp_path / "s.pptx")


def test_grid_has_a_column_spanner_a_rotated_row_band_and_a_highlighted_base_case(tmp_path):
    slide = {"layout": "tables", "title": "DCF", "panels": [GRID], "footnotes": [], "source": "Projections"}
    out = tmp_path / "g.pptx"
    render(_v2(slide), out)
    xml = _slide(out, 1)
    hx, hy, hw, hh = _shape(xml, "Grid header: Perpetuity Growth Rate")
    bx, by, bw, bh = _shape(xml, "Grid band: WACC")
    assert re.search(r'name="Grid band: WACC".*?vert="vert270"', xml, re.S)
    tx, ty, cols, body = _frame(xml, "Grid: Implied equity value per share")
    assert abs(hx - (tx + cols[0])) < 2000 and abs(hw - sum(cols[1:])) < 2000   # spanner over the value columns
    assert bx + bw <= tx and by >= ty                                           # band left of the body rows
    cells = re.findall(r"<a:tc>(.*?)</a:tc>", body, re.S)
    centre = next(c for c in cells if ">$19.36<" in c)
    assert THEME_TINT in centre and 'b="1"' in centre
    assert THEME_TINT not in next(c for c in cells if ">$22.60<" in c)


def test_spanners_label_and_rule_their_columns(tmp_path):
    panel = {"title": "Deals", "kind": "table", "columns": ["Target", "Value", "1-Day", "Unaffected"],
             "rows": [{"cells": ["Belmond", "3,176", "42%", "124%"]}],
             "spanners": [{"label": "Premium Paid", "from": 2, "to": 3}]}
    out = tmp_path / "t.pptx"
    render(_v2({"layout": "tables", "title": "Precedents", "panels": [panel], "footnotes": [], "source": "Filings"}), out)
    xml = _slide(out, 1)
    tx, ty, cols, _ = _frame(xml, "Table: Deals")
    sx, sy, sw, _ = _shape(xml, "Spanner: Premium Paid")
    lx, ly, lw, _ = _shape(xml, "Spanner rule: Premium Paid")
    left = tx + sum(cols[:2])
    assert abs((sx + sw / 2) - (left + sum(cols[2:]) / 2)) < 2000 and sy < ty
    assert left <= lx and lx + lw <= left + sum(cols[2:]) and sy < ly < ty


def test_panel_rows_sit_side_by_side_and_rows_stack(tmp_path):
    table = {"title": "Build", "kind": "table", "columns": ["$m", "2026E", "2027E"],
             "rows": [{"cells": ["Revenue", "5,722", "6,007"]}], "row": 1}
    grids = [dict(GRID, title=f"Grid {i}", row=2) for i in range(3)]
    out = tmp_path / "r.pptx"
    render(_v2({"layout": "tables", "title": "DCF", "panels": [table] + grids, "footnotes": [], "source": "P"}), out)
    xml = _slide(out, 1)
    _, ty, _, _ = _frame(xml, "Table: Build")
    frames = [_frame(xml, f"Grid: Grid {i}") for i in range(3)]
    assert len({f[1] for f in frames}) == 1 and frames[0][1] > ty
    assert frames[0][0] < frames[1][0] < frames[2][0]


def test_bullets_panel_writes_each_point(tmp_path):
    panel = {"title": "", "kind": "bullets", "row": 1,
             "rows": [{"cells": ["Control premiums of 40% (median) and 54% (average)."]},
                      {"cells": ["Take-privates exhibit lower premiums of 33% (average)."]}]}
    table = {"title": "Deals", "kind": "table", "columns": ["Target", "Value"], "row": 1,
             "rows": [{"cells": ["Belmond", "3,176"]}]}
    out = tmp_path / "b.pptx"
    render(_v2({"layout": "tables", "title": "Precedents", "panels": [panel, table], "footnotes": [], "source": "F"}), out)
    xml = _slide(out, 1)
    assert "Control premiums of 40%" in xml and "Take-privates exhibit" in xml
    assert xml.count('name="Bullet mark') == 2


THEME_TINT = 'val="E3EEF8"'


def test_v2_tables_tighten_row_padding_before_failing(tmp_path):
    rows = [{"cells": [f"Line item {i}", "(1,123)", "1,541", "1,609", "1,673", "1,770", "1,803", "1,803"]}
            for i in range(21)]
    build = {"title": "", "kind": "table", "columns": ["$m", "Q2-Q4", "2027E", "2028E", "2029E", "2030E", "2031E", "TV"],
             "rows": rows, "row": 1}
    grids = [dict(GRID, title=f"Grid {i}", row=2) for i in range(2)]
    slide = {"layout": "tables", "title": "DCF", "panels": [build] + grids, "footnotes": [], "source": "P"}
    v1 = {"spec": 1, "deck": EXAMPLE["deck"], "slides": [dict(slide, panels=[build, grids[0]])]}
    with pytest.raises(ValueError):
        render(v1, tmp_path / "v1.pptx", size=(1600, 900))
    out = tmp_path / "v2.pptx"
    render(_v2(slide), out, size=(1600, 900))
    assert 'marT="4572"' in _slide(out, 1)                 # 0.005in cell margins in the dense table


# --- house styles (style=) ---------------------------------------------------------------------------------------

STYLE = {
    "slug": "test-house", "font": "Arial", "margin": 0.03,
    "palette": {"primary": "123456", "accent": "AB0000", "text": "111111"},
    "families": [["00AA88", "007766"], ["0055AA", "003366"]], "reference_family": ["0055AA", "003366"],
    "logo": {"x": 0.03, "y": 0.03, "w": 0.2, "h": 0.03, "color": "333333"},
    "tag": {"text": "CONFIDENTIAL", "x1": 0.97, "y": 0.05, "size": 0.01, "color": "444444", "spacing": 300},
    "rules": [{"y": 0.11, "x0": 0.03, "x1": 0.97, "color": "A8A8A8", "pt": 0.75}],
    "title": {"size": 0.045, "bold": False, "color": "2B2D33", "case": "sentence", "top": 0.12},
    "subtitle": {"size": 0.025, "bold": False, "italic": True, "color": "8C6A44", "gap": 0.004},
    "content_top": 0.2,
    "body": {"size": 0.013, "row_pitch": 1.25},
    "table": {"header_color": "000000", "header_rule": ["000000", 0.75], "row_rule": ["404040", 0.5],
              "last_rule": ["000000", 0.75]},
    "panel_title": {"size": 0.016, "bold": True, "color": "1E90C8"},
    "notes": {"size": 0.011, "color": "7A7A82", "italic": True, "run_on": True, "bottom": 0.99, "x0": 0.1,
              "x1": 0.9},
    "footer": {"band": {"y": 0.94, "color": "F6F7F9"}, "rule": None, "y": 0.955, "size": 0.012,
               "color": "000000", "page_bar": True},
    "reference_line": {"color": "808080", "emphasis_color": "C00000", "pt": 1, "dash": "dash"},
}


def _styled(tmp_path, style=STYLE, spec=EXAMPLE, name="styled.pptx"):
    out = tmp_path / name
    render(spec, out, style=style)
    return out


def test_style_none_is_the_default_and_a_styled_render_leaves_no_trace(tmp_path):
    plain = _render(tmp_path)
    _styled(tmp_path)
    again = tmp_path / "again.pptx"
    render(EXAMPLE, again, style=None)
    for n in (1, 2):
        assert _slide(plain, n) == _slide(again, n)


def test_style_sets_heading_size_weight_colour_case_and_italic_subtitle(tmp_path):
    xml = _slide(_styled(tmp_path), 2)
    title = re.search(r'name="Title".*?</p:sp>', xml, re.S).group(0)
    assert 'b="0"' in title and 'val="2B2D33"' in title
    assert ">Comparable companies analysis<" in title             # sentence case
    size = int(re.search(r'sz="(\d+)"', title).group(1)) / 100
    assert size == pytest.approx(0.045 * 540, abs=0.6)          # 16:9 slide is 540 pt tall
    sub = re.search(r'name="Subtitle".*?</p:sp>', xml, re.S).group(0)
    assert 'i="1"' in sub and 'val="8C6A44"' in sub
    x, y, w, h = _shape(xml, "Title")
    assert x == round(0.03 * 12192000)


def test_style_draws_rules_logo_block_with_the_deck_firm_tag_and_footer_band(tmp_path):
    xml = _slide(_styled(tmp_path), 1)
    _, y, _, _ = _shape(xml, "Header rule 0")
    assert y == round(0.11 * 6858000)
    logo = re.search(r'name="Logo block".*?</p:sp>', xml, re.S).group(0)
    assert "KESTREL LANE ADVISORY" in logo.upper()
    assert "CONFIDENTIAL" in xml and 'spc="300"' in xml
    _, by, _, _ = _shape(xml, "Footer band")
    assert by == round(0.94 * 6858000)


def test_style_run_on_notes_are_one_italic_paragraph_in_their_column(tmp_path):
    xml = _slide(_styled(tmp_path), 1)
    notes = re.findall(r'name="Notes[^"]*".*?</p:sp>', xml, re.S)
    assert len(notes) == 1 and 'i="1"' in notes[0]
    x, y, w, h = _shape(xml, "Notes")
    assert x == round(0.1 * 12192000) and y + h == pytest.approx(0.99 * 6858000, abs=2)


def test_style_two_column_notes_split_into_two_boxes(tmp_path):
    style = copy.deepcopy(STYLE)
    style["notes"].update(run_on=False, columns=2)
    xml = _slide(_styled(tmp_path, style), 1)
    assert len(re.findall(r'name="Notes( \d)?"', xml)) == 2


def test_style_row_pitch_makes_tables_denser_than_the_default(tmp_path):
    def row_h(xml):
        return [int(v) for v in re.findall(r'<a:tr h="(\d+)"', _frame(xml, "Table: Selected public companies")[3])]
    plain, dense = row_h(_slide(_render(tmp_path), 2)), row_h(_slide(_styled(tmp_path), 2))
    assert max(dense[1:]) < min(plain[1:])
    body_pt = 0.013 * 540
    assert max(dense[1:]) <= 1.25 * body_pt * 12700 + 0.012 * 914400


def test_style_colours_football_field_families_and_reference_lines(tmp_path):
    xml = _slide(_styled(tmp_path), 1)
    assert 'val="00AA88"' in re.search(r'name="Bar: Comparable companies".*?</p:sp>', xml, re.S).group(0)
    assert 'val="0055AA"' in re.search(r'name="Bar: Analyst price targets".*?</p:sp>', xml, re.S).group(0)
    assert 'val="C00000"' in re.search(r'name="Line: Offer price".*?</p:cxnSp>', xml, re.S).group(0)


def test_style_loads_from_a_path_and_from_a_bundled_slug(tmp_path):
    import json
    p = tmp_path / "house.json"
    p.write_text(json.dumps(STYLE))
    a, b = _styled(tmp_path, p, name="a.pptx"), _styled(tmp_path, STYLE, name="b.pptx")
    assert _slide(a, 1) == _slide(b, 1)
    render(EXAMPLE, tmp_path / "ms.pptx", style="morgan-stanley")


BANK_WORDS = re.compile(r"morgan|stanley|goldman|sachs|j\.?\s?p\.?\s?morgan|chase|citi(?!es)|citigroup|investment banking",
                        re.I)


@pytest.mark.parametrize("slug", ["morgan-stanley", "goldman-sachs", "jp-morgan", "citi"])
def test_bundled_profiles_render_and_never_print_a_bank_name(tmp_path, slug):
    from firm_memory.render_pptx import load_style
    style = load_style(slug)
    font = style["font"]
    assert {font["title"], font["body"]} <= {"Arial", "Work Sans"} and style.get("font_observed")  # wave 3 N
    out = tmp_path / f"{slug}.pptx"
    render(EXAMPLE, out, style=style)
    with zipfile.ZipFile(out) as z:
        for n in z.namelist():
            if n.endswith(".xml"):
                drawn = " ".join(re.findall(r"<a:t>([^<]*)</a:t>", z.read(n).decode()))
                assert not BANK_WORDS.search(drawn), (n, BANK_WORDS.search(drawn))


def test_style_bar_height_highlight_rules_and_grid_base_fill(tmp_path):
    style = copy.deepcopy(STYLE)
    style.update(bar_height=0.9, grid={"base_fill": None})
    style["table"]["highlight_rule"] = ["000000", 0.75]
    thin, thick = _slide(_styled(tmp_path), 1), _slide(_styled(tmp_path, style, name="thick.pptx"), 1)
    assert _shape(thick, "Bar: Sum of the parts")[3] > _shape(thin, "Bar: Sum of the parts")[3]
    xml = _slide(_styled(tmp_path, style, name="t.pptx"), 2)
    soho = re.search(r'<a:tc>(?:(?!</a:tc>).)*?>Soho House \(unaffected\)</a:t>.*?</a:tc>', xml, re.S).group(0)
    assert re.search(r'<a:lnT w="9525"><a:solidFill><a:srgbClr val="000000"/>', soho)
    grid = _v2({"layout": "tables", "title": "Grid", "panels": [
        {"title": "g", "kind": "grid", "row_header": "WACC", "col_header": "g", "columns": ["1%", "2%"],
         "rows": [{"label": "9%", "cells": ["1", "2"]}, {"label": "10%", "cells": ["3", "4"]}], "row": 1}]})
    gx = _slide(_styled(tmp_path, style, grid, "g.pptx"), 1)
    assert 'val="E3EEF8"' not in gx.split('name="Grid: g"')[1]


def test_default_and_styled_renders_in_parallel_threads_do_not_leak_style(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    want = tmp_path / "solo.pptx"
    render(EXAMPLE, want)

    def job(i):
        p = tmp_path / f"{i}.pptx"
        render(EXAMPLE, p, style="morgan-stanley" if i % 2 else None)
        return p
    with ThreadPoolExecutor(8) as ex:
        outs = list(ex.map(job, range(16)))
    assert all(_slide(p, 1) == _slide(want, 1) for p in outs[::2])


# --- HOR-r1 board4-tells (opt-in) ---------------------------------------------------------------------------------

def _drawn(xml):
    return re.findall(r"<a:t>([^<]*)</a:t>", xml)


def test_label_dedupe_drops_the_value_a_label_already_shows(tmp_path):
    spec = copy.deepcopy(EXAMPLE)
    sl = spec["slides"][0]
    sl["lines"] = [{"label": "Offer price: $9.00", "value": "9.00", "emphasis": True}]
    sl["groups"][1]["rows"][1]["markers"] = [{"label": "Average: $7.17", "value": "7.17"}]
    line_label = lambda xml: _drawn(re.search(r'name="Line label: [^"]*".*?</p:sp>', xml, re.S).group(0))
    plain = _slide(_styled(tmp_path, STYLE, spec, "plain.pptx"), 1)
    assert "Average: $7.17: $7.17" in _drawn(plain)                         # today: the value drawn a second time
    assert line_label(plain) == ["Offer price: $9.00", "$9.00"]
    style = copy.deepcopy(STYLE)
    style["labels"] = {"dedupe": True}
    xml = _slide(_styled(tmp_path, style, spec, "dedupe.pptx"), 1)
    assert "Average: $7.17" in _drawn(xml) and "Average: $7.17: $7.17" not in _drawn(xml)
    assert line_label(xml) == ["Offer price: $9.00"]                       # no second value line under the label
    sl["lines"] = [{"label": "Offer price", "value": "9.00", "emphasis": True}]
    kept = _slide(_styled(tmp_path, style, spec, "kept.pptx"), 1)
    assert line_label(kept) == ["Offer price", "$9.00"]                    # a label without the number keeps it


def test_label_dedupe_on_bars_lines(tmp_path):
    bars = {"spec": 2, "deck": {"firm": "Kestrel Lane Advisory"}, "slides": [
        {"layout": "bars", "title": "Premiums", "format": "0%",
         "bars": [{"value": "50", "group": "2023"}, {"value": "29", "group": "2024"}],
         "lines": [{"label": "Median: 40%", "value": "40", "from": 0, "to": 1},
                   {"label": "Mean", "value": "39", "from": 0, "to": 1}],
         "rows": [{"label": "Count", "cells": ["67", "78"]}]}]}
    style = copy.deepcopy(STYLE)
    plain = _drawn(_slide(_styled(tmp_path, style, bars, "p.pptx"), 1))
    assert "Median: 40%: 40%" in plain
    style["labels"] = {"dedupe": True}
    drawn = _drawn(_slide(_styled(tmp_path, style, bars, "d.pptx"), 1))
    assert "Median: 40%" in drawn and "Mean: 39%" in drawn and not any("40%: 40%" in d for d in drawn)


def test_label_shows_value_compares_numbers_at_printed_precision():
    from firm_memory.render_pptx import _shows
    assert _shows("Rehab Median: 8.9 x", "8.9 x")
    assert _shows("Offer: $ 16.50", "$ 16.50") and _shows("Current Share Price: $7.21", "$7.21")
    assert not _shows("Offer price", "$9.00") and not _shows("Median: 41%", "40%")
    assert _shows("Cap: $1,250", "$1,250.00") and not _shows("Top 10", "$10.50")


def _notes_spec(footnotes, source="Public filings."):
    spec = copy.deepcopy(EXAMPLE)
    spec["slides"] = [dict(spec["slides"][1], footnotes=footnotes, source=source)]
    return spec


def _boxes(xml, prefix="Notes"):
    """{name: (x, y, w, h, drawn text)} of the notes shapes."""
    out = {}
    for sp in re.findall(r"<p:sp>.*?</p:sp>", xml, re.S):
        name = re.search(r'name="([^"]*)"', sp).group(1)
        if name.startswith(prefix):
            out[name] = _shape(sp, name) + (" ".join(_drawn(sp)),)
    return out


def test_notes_reflow_uses_one_column_when_it_fits_and_never_splits_a_paragraph(tmp_path):
    style = copy.deepcopy(STYLE)
    style["notes"].update(run_on=False, columns=2)
    short = _notes_spec(["Note: market data as of 18 December 2024; premiums are to the unaffected price of $4.91, "
                         "adjusted for rumours within one month or confirmed sale processes within six months."])
    assert len(_boxes(_slide(_styled(tmp_path, style, short, "a.pptx"), 1))) == 2   # today: split over 2 columns
    style["notes"]["reflow"] = True
    assert list(_boxes(_slide(_styled(tmp_path, style, short, "b.pptx"), 1))) == ["Notes"]
    paras = [f"({i}) " + " ".join(f"word{i}x{j}" for j in range(6)) for i in range(1, 13)]
    paras[3] += " " + " ".join(f"more{j}" for j in range(30))           # one note wraps: it must not straddle columns
    style["notes"]["max_h"] = 0.12
    boxes = _boxes(_slide(_styled(tmp_path, style, _notes_spec(paras), "c.pptx"), 1))
    assert len(boxes) == 2
    for i in range(1, 13):                                                 # each note whole in one box
        assert sum(f"word{i}x0" in b[4] and f"word{i}x5" in b[4] for b in boxes.values()) == 1
    assert sum("more0" in b[4] and "more29" in b[4] for b in boxes.values()) == 1
    style["notes"]["max_h"] = 0.16                                         # 1 column fits, but is taller than 2:
    assert len(_boxes(_slide(_styled(tmp_path, style, _notes_spec(paras), "d.pptx"), 1))) == 2   # keep 2 (D1)


def test_notes_reflow_keeps_notes_inside_the_body_margin(tmp_path):
    style = copy.deepcopy(STYLE)
    style["notes"].update(run_on=False, x1=0.995, reflow=True, bottom=0.93)
    x, y, w, h, _ = _boxes(_slide(_styled(tmp_path, style, _notes_spec(["Note: as of today."]), "m.pptx"), 1))["Notes"]
    assert x + w <= round((1 - style["margin"]) * 12192000) + 1


def test_notes_hang_puts_labels_in_their_own_column(tmp_path):
    style = copy.deepcopy(STYLE)
    style["notes"].update(run_on=False, reflow=True, hang=True)
    spec = _notes_spec(["Note: all metrics are calendar year " + "ending December 31st " * 6,
                        "(1) Leverage reflects balance sheet data as of Q2'25.", "(2) Unaudited."])
    boxes = _boxes(_slide(_styled(tmp_path, style, spec, "h.pptx"), 1))
    lx, ly, lw, lh, labels = boxes["Notes labels"]
    tx, ty, tw, th, text_ = boxes["Notes"]
    assert labels.split() == ["Source:", "Note:", "(1)", "(2)"]
    assert "Source:" not in text_ and "(1)" not in text_ and text_.startswith("Public filings.")
    assert tx == lx + lw and ty == ly and tx + tw <= round(0.9 * 12192000) + 1
    assert spec["slides"][0]["footnotes"][0][6:] .split()[0] in text_


def test_head_widths_give_spare_width_to_a_long_header_before_shrinking_type(tmp_path):
    cols = ["Company"] + [f"'2{i}E EV / EBITDA" for i in range(8)] + ["'25A/E EBITDA less Capex (% of Sales)"]
    rows = [{"cells": ["Mister Car Wash (Management Projections)"] + ["12.2x"] * 9}] * 6
    spec = _v2({"layout": "tables", "title": "Comps", "panels": [{"title": "t", "kind": "table", "columns": cols, "rows": rows}]})
    style = copy.deepcopy(STYLE)
    style["body"]["size"] = 0.02                                   # 11pt on a 540pt slide
    style["fit"] = {"body": 0.5, "header_lines": 2}

    def sizes(st, name):
        tbl = re.search(r'name="Table: t".*?</a:tbl>', _slide(_styled(tmp_path, st, spec, name), 1), re.S).group(0)
        return {int(v) / 100 for v in re.findall(r'sz="(\d+)"', tbl)}
    assert max(sizes(style, "even.pptx")) < 11                    # spare spread evenly: the long header needs 3 lines
    style["fit"]["head_widths"] = True
    assert sizes(style, "head.pptx") == {11}


# --- HOR-r2 integrate-tells (opt-in) -------------------------------------------------------------------------------

def test_marker_split_finds_footnote_markers_and_nothing_else():
    from firm_memory.render_pptx import _markers
    assert _markers("Terminal EBITDA (1)") == [("Terminal EBITDA ", False), ("(1)", True)]
    assert _markers("A Recent Unaffected Range (2)(3)") == [("A Recent Unaffected Range ", False), ("(2)(3)", True)]
    assert _markers("years of projections(7)") == [("years of projections", False), ("(7)", True)]
    assert _markers("margin of 17.8% (6) and") == [("margin of 17.8% ", False), ("(6)", True), (" and", False)]
    assert _markers("Share Price1") == [("Share Price", False), ("1", True)]
    assert _markers("(+) Total Debt (as of 06/30/2026)3") == [("(+) Total Debt (as of 06/30/2026)", False), ("3", True)]
    for plain in ("(7)", "(1.2)", "FY2025", "Q4", "Net debt", "shares. (2) Reflects", "(+) Total Debt", "$ (12)", "1H'29"):
        assert _markers(plain) == [(plain, False)], plain


def test_notes_superscript_draws_markers_as_raised_runs_with_the_same_text(tmp_path):
    spec = _v2({"layout": "tables", "title": "DCF", "panels": [{"title": "Implied Share Price Build (2)", "kind": "table",
                "columns": ["$MM", "1H'29"], "rows": [{"cells": ["Terminal EBITDA (1)", "(7)"]},
                                                      {"cells": ["Share Price1", "$9.45"]}]}]})
    plain = _slide(_styled(tmp_path, STYLE, spec, "p.pptx"), 1)
    assert "baseline=" not in plain
    style = copy.deepcopy(STYLE)
    style["notes"]["superscript"] = True
    xml = _slide(_styled(tmp_path, style, spec, "s.pptx"), 1)
    raised = re.findall(r'<a:rPr [^>]*baseline="30000"[^>]*>.*?<a:t>([^<]*)</a:t>', xml)
    assert sorted(raised) == ["(1)", "(2)", "1"]
    assert "".join(_drawn(xml)) == "".join(_drawn(plain))               # the same characters, in the same order


def _merge_spec():
    spec = copy.deepcopy(EXAMPLE)
    spec["slides"][0]["lines"].insert(1, {"label": "1M VWAP", "value": "4.92"})
    return spec


def test_lines_merge_draws_one_line_and_one_label_for_lines_that_read_as_one(tmp_path):
    lines = lambda xml: re.findall(r'name="Line: ([^"]*)"', xml)
    plain = _slide(_styled(tmp_path, STYLE, _merge_spec(), "p.pptx"), 1)
    assert len(lines(plain)) == 4
    style = copy.deepcopy(STYLE)
    style["lines"] = {"merge": True}
    xml = _slide(_styled(tmp_path, style, _merge_spec(), "m.pptx"), 1)
    assert lines(xml) == ["Unaffected price", "Adj. unaffected", "Offer price"]
    lab = _drawn(re.search(r'name="Line label: Unaffected price".*?</p:sp>', xml, re.S).group(0))
    assert lab == ["Unaffected price: $4.91", "1M VWAP: $4.92"]           # each value as printed alone, never averaged
    x = lambda name: _shape(xml, name)[0]
    assert x("Line: Unaffected price") == _shape(plain, "Line: Unaffected price")[0]   # drawn at the lower value
    far = copy.deepcopy(_merge_spec())
    far["slides"][0]["lines"][1]["value"] = "5.05"                         # visibly apart: both lines stay
    assert len(lines(_slide(_styled(tmp_path, style, far, "f.pptx"), 1))) == 4


def test_pad_scale_shrinks_cell_padding_with_the_type_so_a_wide_table_keeps_more_type(tmp_path):
    cols = ["Company"] + [f"'2{i}E" for i in range(10)]
    rows = [{"cells": ["Mister Car Wash"] + ["$12,345.6"] * 10}] * 6
    spec = _v2({"layout": "tables", "title": "Comps", "panels": [{"title": "t", "kind": "table", "row": 1, "columns": cols,
                                                                  "rows": rows}]})
    style = copy.deepcopy(STYLE)
    style["body"]["size"] = 0.024
    style["fit"] = {"body": 0.5, "calib": {"pad": 1.2}}

    def drawn(st, name):
        tbl = re.search(r'name="Table: t".*?</a:tbl>', _slide(_styled(tmp_path, st, spec, name), 1), re.S).group(0)
        return max(int(v) / 100 for v in re.findall(r'sz="(\d+)"', tbl)), int(re.search(r'marL="(\d+)"', tbl).group(1))
    pt0, mx0 = drawn(style, "a.pptx")
    style["fit"]["pad_scale"] = True
    pt1, mx1 = drawn(style, "b.pptx")
    assert pt1 > pt0 and mx1 < mx0
    house = round(0.024 * 540 * 2) / 2
    assert abs(mx1 - mx0 * pt1 / house) <= 1                              # padding in proportion to the type set


# --- HOR-r3 stack-board5 (opt-in) ----------------------------------------------------------------------------------

def test_labels_echo_drops_a_marker_label_a_reference_line_already_prints(tmp_path):
    spec = copy.deepcopy(EXAMPLE)
    sl = spec["slides"][0]
    sl["lines"].insert(1, {"label": "1M VWAP", "value": "4.92"})          # the row marker says the same thing
    names = lambda xml: re.findall(r'name="(Marker[^"]*)"', xml)
    plain = _slide(_styled(tmp_path, STYLE, spec, "p.pptx"), 1)
    assert "Marker label: Recent unaffected range 1M VWAP" in names(plain)
    style = copy.deepcopy(STYLE)
    style["labels"] = {"echo": True}
    xml = _slide(_styled(tmp_path, style, spec, "e.pptx"), 1)
    assert "Marker label: Recent unaffected range 1M VWAP" not in names(xml)
    assert "Marker: Recent unaffected range 1M VWAP" in names(xml)        # the diamond stays
    assert "Marker label: Analyst price targets Average" in names(xml)    # a marker no line prints keeps its label
    sl["lines"][1]["value"] = "4.95"                                      # same words, other value: not an echo
    assert "Marker label: Recent unaffected range 1M VWAP" in names(_slide(_styled(tmp_path, style, spec, "v.pptx"), 1))


def test_labels_echo_drops_a_panel_title_that_repeats_the_slide_title_or_its_first_header(tmp_path):
    rows = [{"cells": ["Share Price", "$216.87"]}, {"cells": ["Market Cap", "14,268"]}]
    spec = _v2({"layout": "tables", "title": "Selected Precedent Transactions", "panels": [
        {"title": "Selected Precedent Transactions", "kind": "table", "row": 1, "columns": ["Target", "Value"], "rows": rows},
        {"title": "Memo (Minority Equity Value):", "kind": "table", "row": 2,
         "columns": ["Memo (Minority Equity Value):", "Value"], "rows": rows}]})
    style = copy.deepcopy(STYLE)
    style["title"]["case"] = "as-is"
    plain = _slide(_styled(tmp_path, style, spec, "p.pptx"), 1)
    assert _drawn(plain).count("Selected Precedent Transactions") == 2
    assert _drawn(plain).count("Memo (Minority Equity Value):") == 2
    style["labels"] = {"echo": True}
    xml = _slide(_styled(tmp_path, style, spec, "e.pptx"), 1)
    assert _drawn(xml).count("Selected Precedent Transactions") == 1     # the slide title only
    assert _drawn(xml).count("Memo (Minority Equity Value):") == 1       # the panel title, not the header cell too
    assert "Target" in _drawn(xml) and "$216.87" in _drawn(xml)


def test_notes_single_sets_one_column_no_taller_than_the_columns_it_replaces(tmp_path):
    style = copy.deepcopy(STYLE)
    style["notes"].update(run_on=False, columns=2, reflow=True, max_h=0.16)
    paras = [f"({i}) " + " ".join(f"word{i}x{j}" for j in range(30)) for i in range(1, 7)]
    two = _boxes(_slide(_styled(tmp_path, style, _notes_spec(paras), "two.pptx"), 1))
    assert len(two) == 2                                                  # D1: one column would be taller
    style["notes"]["single"] = 0.6
    one = _boxes(_slide(_styled(tmp_path, style, _notes_spec(paras), "one.pptx"), 1))
    assert list(one) == ["Notes"]
    assert one["Notes"][3] <= max(b[3] for b in two.values()) + 1        # no taller: the body keeps its room
    style["notes"]["single"] = 0.99                                       # may not shrink enough: columns stay
    assert len(_boxes(_slide(_styled(tmp_path, style, _notes_spec(paras), "keep.pptx"), 1))) == 2


def test_head_target_brings_headers_down_a_line_at_a_time_while_spare_width_lasts(tmp_path):
    cols = ["Date", "Target", "Offer Value ($bn)", "Enterprise Value ($bn)", "NTM Sales Growth %"]
    rows = [{"cells": ["Mar-21", "GenMark", "$1.8", "$1.8", "8%"]}] * 4
    spec = _v2({"layout": "tables", "title": "Prec", "panels": [{"title": "t", "kind": "table", "columns": cols, "rows": rows}]})
    style = copy.deepcopy(STYLE)
    style["body"]["size"] = 0.03
    style["fit"] = {"body": 0.5, "header_lines": 3, "head_widths": True}
    style["table"] = dict(STYLE["table"], max_stretch=1.25)

    def lines(st, name):
        tbl = re.search(r'name="Table: t".*?</a:tr>', _slide(_styled(tmp_path, st, spec, name), 1), re.S).group(0)
        return max(len(re.findall(r"<a:p>", c)) for c in re.findall(r"<a:tc.*?</a:tc>", tbl, re.S))
    assert lines(style, "a.pptx") == 3
    style["fit"]["head_target"] = 2
    assert lines(style, "b.pptx") == 2


def test_marker_join_keeps_a_wrapped_header_marker_on_its_word_and_raises_it(tmp_path):
    cols = ["$MM", "2024", "1H'29 (7)", "Terminal Year"]
    rows = [{"cells": ["EBITDA", "132", "203", "345"]}] * 3
    spec = _v2({"layout": "tables", "title": "DCF", "panels": [{"title": "t", "kind": "table", "columns": cols, "rows": rows}]})
    style = copy.deepcopy(STYLE)
    style["body"]["size"] = 0.03
    style["notes"]["superscript"] = True
    style["table"] = dict(STYLE["table"], max_stretch=1.0)

    def head(st, name):
        return re.search(r'name="Table: t".*?</a:tr>', _slide(_styled(tmp_path, st, spec, name), 1), re.S).group(0)
    plain = head(style, "p.pptx")
    assert re.search(r"<a:t>\(7\)</a:t>", plain) and 'baseline="30000"' not in plain   # its own line, plain
    style["notes"]["marker_join"] = True
    xml = head(style, "j.pptx")
    assert re.search(r'baseline="30000"[^>]*>.*?<a:t>\(7\)</a:t>', xml, re.S)
    assert "".join(_drawn(xml)).replace(" ", "").startswith("$MM20241H'29(7)")       # same characters
