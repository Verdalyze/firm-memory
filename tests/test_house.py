import json
import shutil

import pytest

from firm_memory import house
from test_compose import MS19_LIKE, cp_strings
from test_style_extract import _bmp, _page

SPEC = {"spec": 2, "deck": {"company": "Target Co", "firm": "Kestrel Lane Advisory", "date": "", "status": ""},
        "slides": [dict(MS19_LIKE, footnotes=[], source="", panels=[dict(p, row=1 + (i > 1)) for i, p in enumerate(MS19_LIKE["panels"])])]}
FACTS = " ".join(cp_strings(MS19_LIKE))
TASK = {"audience": "board", "company": "Target Co", "slide_type": "precedent transactions", "facts": FACTS}


def _refs(tmp_path):
    return [_bmp(tmp_path / f"r{i}.bmp", lambda px, t=t: _page(px, t)) for i, t in enumerate((80, 80, 81))]


def test_spec_naming_a_real_bank_is_sent_back_for_repair(tmp_path):
    named = json.loads(json.dumps(SPEC))
    named["slides"][0]["subtitle"] = "Big Bank analysis"
    replies = [json.dumps(named), json.dumps(SPEC)]
    asked = []
    res = house.variants(TASK, _refs(tmp_path), 2, lambda p: asked.append(p) or replies[len(asked) - 1],
                         out=tmp_path / "out", forbid=["Big Bank"], render_png=False)
    assert len(asked) == 2 and "Big Bank" in asked[1]
    assert not res["problems"]
    assert res["profile"]["title"]["color"] == "002878"  # measured from the reference pages, not a bundled profile


@pytest.mark.skipif(not (shutil.which("soffice") or shutil.os.path.exists("/opt/homebrew/bin/soffice")),
                    reason="LibreOffice not installed")
def test_variants_are_rendered_scored_and_ranked(tmp_path):
    refs = _refs(tmp_path)
    floor = [house.fd.features(_bmp(tmp_path / "f.bmp", lambda px: None))]
    res = house.variants(TASK, refs, 3, lambda p: json.dumps(SPEC), out=tmp_path / "out", floor=floor)
    vs = res["variants"]
    assert 1 <= len(vs) <= 3
    for v in vs:
        assert v["png"].exists() and v["pptx"].exists()
        assert isinstance(v["style_pct"], float) and 0 <= v["gap"] <= 1
        assert v["numbers"] == vs[0]["numbers"] > 40
    assert [v["rank_key"] for v in vs] == sorted((v["rank_key"] for v in vs), reverse=True)


def test_unrenderable_subtitle_is_repaired_or_reported(tmp_path, monkeypatch):
    refs = _refs(tmp_path)
    profile = house.se.renderable(house.se.extract(refs), base="neutral")
    profile.pop("subtitle", None)
    monkeypatch.setattr(house.se, "renderable", lambda *args, **kwargs: profile)
    missing = house.variants(TASK, refs, 1, None, out=tmp_path / "empty", spec={"spec": 2}, render_png=False)
    assert missing["problems"] and not missing["variants"]
    draft = json.loads(json.dumps(SPEC))
    draft["slides"][0]["subtitle"] = "Includes contingent consideration"
    saved = house.variants(TASK, refs, 1, None, out=tmp_path / "saved", spec=draft, render_png=False)
    assert not saved["variants"] and "subtitle" in saved["problems"][0]
    prompts = []
    repaired = json.loads(json.dumps(SPEC))
    repaired["slides"][0].pop("subtitle", None)
    repaired["slides"][0]["panels"][0]["title"] = "Includes contingent consideration"
    answers = iter([draft, repaired])
    result = house.variants(TASK, refs, 1, lambda p: prompts.append(p) or json.dumps(next(answers)),
                            out=tmp_path / "retry", render_png=False)
    assert "no subtitle" in prompts[0] and "no subtitle" in prompts[1]
    assert not result["problems"] and result["variants"]
    import zipfile
    with zipfile.ZipFile(result["variants"][0]["pptx"]) as deck:
        assert b"Includes contingent consideration" in deck.read("ppt/slides/slide1.xml")


def test_light_chart_accent_is_not_reused_for_small_headings(tmp_path, monkeypatch):
    refs = _refs(tmp_path)
    profile = house.se.renderable(house.se.extract(refs), base="neutral")
    profile["palette"] = {"accent": "9EBEFF", "text": "181818"}
    monkeypatch.setattr(house.se, "renderable", lambda *args, **kwargs: profile)
    result = house.variants(TASK, refs, 1, None, out=tmp_path / "out", spec=SPEC, render_png=False)
    assert result["profile"]["panel_title"]["color"] == "181818"
    assert result["profile"]["palette"]["accent"] == "9EBEFF"


# --- wave 4 Q teardown fixes: all opt-in ----------------------------------------------------------------------
def _dense(rows, cols=3, header="Metric"):
    return {"spec": 2, "deck": {"firm": "Kestrel Lane Advisory"}, "slides": [{
        "layout": "tables", "title": "Dense", "subtitle": "", "footnotes": [], "source": "",
        "panels": [{"kind": "table", "title": "", "columns": ["Company"] + [header] * cols,
                    "rows": [{"cells": [f"Peer {i}"] + ["1.0x"] * cols, **({"style": "subtotal"} if i == rows - 1 else {})}
                             for i in range(rows)]}]}]}


def _xml(pptx):
    import re
    import zipfile
    xml = zipfile.ZipFile(pptx).read("ppt/slides/slide1.xml").decode()
    return xml, sorted({int(v) / 100 for v in re.findall(r'sz="(\d+)"', xml)})


def test_teardown_leaves_the_profile_alone_and_sets_only_opt_in_fields():
    base = house.rp.load_style("jp-morgan")
    before = json.dumps(base, sort_keys=True)
    p = house.teardown(base, auto=False, subtotal_fill="D3EADB")
    assert json.dumps(base, sort_keys=True) == before
    assert p["fit"] == house.TEARDOWN and p["body"]["justify"] == 3.0 and p["table"]["subtotal_fill"] == "D3EADB"
    assert p["notes"]["size"] == base["notes"]["size"] and p["font"] == base["font"]
    auto = house.teardown(dict(base, notes=dict(base["notes"], size=0.03)))
    assert auto["fit"]["frame"] == "notes" and auto["notes"]["size"] == pytest.approx(0.8 * base["body"]["size"])
    assert auto["notes"]["max_h"] == base["notes"]["max_h"]  # a measured limit stays
    ms = house.rp.load_style("morgan-stanley")
    assert house.teardown(ms, auto=False)["body"]["justify"] == ms["body"]["justify"]  # a house's own limit stays


def test_fit_floor_draws_a_dense_page_the_house_floor_refuses(tmp_path):
    spec, base = _dense(52), house.rp.load_style("jp-morgan")
    with pytest.raises(ValueError):
        house.rp.render(spec, tmp_path / "a.pptx", (1333, 749), style=base)
    house.rp.render(spec, tmp_path / "b.pptx", (1333, 749), style=house.teardown(base, auto=False))
    body = [v for v in _xml(tmp_path / "b.pptx")[1] if v < 10]
    assert 5 <= min(body) < 6  # under the house floor (the 7 pt body less 2, at least 6), never under 5 pt


def test_justify_spreads_a_short_table_down_the_page(tmp_path):
    spec, base = _dense(8), house.rp.load_style("jp-morgan")
    heights = []
    for name, st in (("a", base), ("b", house.teardown(base, auto=False))):
        house.rp.render(spec, tmp_path / f"{name}.pptx", (1333, 749), style=st)
        m = house.cp.read(tmp_path / f"{name}.pptx")
        heights.append(next(e[5] for e in m["body"] if e[0] == "graphicFrame") / m["H"])
    assert heights[0] < 0.2 and heights[1] > 2 * heights[0]


def test_three_line_headers_and_subtotal_fill_are_opt_in(tmp_path):
    spec, base = _dense(6, cols=16, header="Enterprise value over EBITDA"), house.rp.load_style("jp-morgan")
    with pytest.raises(ValueError):
        house.rp.render(spec, tmp_path / "a.pptx", (1333, 749), style=dict(base, fit={"body": 1.0}))
    house.rp.render(spec, tmp_path / "b.pptx", (1333, 749), style=dict(base, fit={"body": 1.0, "header_lines": 3}))
    house.rp.render(_dense(6), tmp_path / "c.pptx", (1333, 749), style=base)
    house.rp.render(_dense(6), tmp_path / "d.pptx", (1333, 749), style=house.teardown(base, auto=False, subtotal_fill="D3EADB"))
    assert "D3EADB" not in _xml(tmp_path / "c.pptx")[0] and "D3EADB" in _xml(tmp_path / "d.pptx")[0]


def test_frame_notes_lets_the_body_run_down_to_the_pages_own_notes(tmp_path):
    base = dict(house.rp.load_style("jp-morgan"), content_bottom=0.6)
    spec = _dense(30)
    with pytest.raises(ValueError):
        house.rp.render(spec, tmp_path / "a.pptx", (1333, 749), style=base)
    house.rp.render(spec, tmp_path / "b.pptx", (1333, 749), style=dict(base, fit={"frame": "notes"}))


@pytest.mark.skipif(not (shutil.which("soffice") or shutil.os.path.exists("/opt/homebrew/bin/soffice")),
                    reason="LibreOffice not installed")
def test_max_gap_drops_a_variant_with_an_empty_band(tmp_path):
    refs = _refs(tmp_path)
    floor = [house.fd.features(_bmp(tmp_path / "f.bmp", lambda px: None))]
    kept = house.variants(TASK, refs, 2, lambda p: json.dumps(SPEC), out=tmp_path / "a", floor=floor)
    none = house.variants(TASK, refs, 2, lambda p: json.dumps(SPEC), out=tmp_path / "b", floor=floor, max_gap=0.0)
    assert kept["variants"] and not none["variants"] and none["rejected"]["empty-band"] == len(kept["variants"])


def test_fit_keeps_the_house_size_when_the_rows_fit_at_it(tmp_path):
    spec, base = _dense(6), house.rp.load_style("jp-morgan")
    one = spec["slides"][0]["panels"][0]
    spec["slides"][0]["panels"] = [dict(one, row=1), dict(one, row=2, title="Second")]
    for name, st in (("a", base), ("b", house.teardown(base, auto=False))):
        house.rp.render(spec, tmp_path / f"{name}.pptx", (1333, 749), style=st)
    assert min(_xml(tmp_path / "a.pptx")[1]) == min(_xml(tmp_path / "b.pptx")[1])  # the low floor is not used


# --- wave 4 W: calibrated fit (profile fit.calib), all opt-in ---------------------------------------------------

def _styled(profile, fn, h=6858000):
    rp = house.rp
    with rp._RENDER_LOCK:
        saved = rp._use_style(profile, h)
        try:
            return fn()
        finally:
            rp.__dict__.update(saved)


def test_calibrate_leaves_the_profile_alone_and_sets_only_fit_calib():
    base = house.rp.load_style("jp-morgan")
    before = json.dumps(base, sort_keys=True)
    p = house.calibrate(base, pad=0.3)
    assert json.dumps(base, sort_keys=True) == before
    assert p["fit"]["calib"] == {**house.CALIB, "pad": 0.3}
    assert {k: v for k, v in p.items() if k != "fit"} == base


def test_calibrated_widths_use_the_bold_table_and_less_headroom():
    rp, base = house.rp, house.rp.load_style("jp-morgan")
    w = lambda prof: _styled(prof, lambda: (rp.text_w("1,234", 10), rp.text_w("1,234", 10, True), rp.text_w("margin", 10, True)))
    reg, bold, word = w(base)
    assert bold == pytest.approx(1.08 * reg)  # default: any bold text is charged 8%
    creg, cbold, cword = w(house.calibrate(base))
    assert cbold == creg == pytest.approx(reg * 1.02 / 1.05)  # Arial's bold digits are as wide as its regular ones
    assert cword > word * 1.02 / 1.05  # bold lower case is wider than regular x 1.08
    assert rp.text_w("1,234", 10, True) == pytest.approx(1.08 * rp.text_w("1,234", 10))  # nothing leaks out


def test_calibrated_padding_is_in_em_and_replaces_the_column_allowance():
    rp, base = house.rp, house.rp.load_style("jp-morgan")
    assert _styled(house.calibrate(base), lambda: (rp.CELL_MX, rp.COL_AIR)) == (round(0.05 * rp.EMU_IN), 0.08 * rp.EMU_IN)
    mx, air = _styled(house.calibrate(base, pad=0.3), lambda: (rp.CELL_MX, rp.COL_AIR))
    assert air == 0 and mx == round(0.3 * 7 * rp.PT)  # 0.3 em of the 7 pt house body


def test_a_table_with_the_same_columns_continues_the_one_above_under_one_header(tmp_path):
    spec, base = _dense(6), house.teardown(house.rp.load_style("jp-morgan"), auto=False)
    one = spec["slides"][0]["panels"][0]
    spec["slides"][0]["panels"] = [dict(one, row=1), dict(one, row=2, title="Second block")]
    house.rp.render(spec, tmp_path / "a.pptx", (1333, 749), style=base)
    house.rp.render(spec, tmp_path / "b.pptx", (1333, 749), style=house.calibrate(base))
    a, b = _xml(tmp_path / "a.pptx")[0], _xml(tmp_path / "b.pptx")[0]
    assert a.count("<a:tbl>") == 2 and b.count("<a:tbl>") == 1
    assert a.count(">Company<") == 2 and b.count(">Company<") == 1
    assert b.count(">Peer 5<") == 2 and 'gridSpan="4"' in b and ">Second block<" in b  # every row kept; a section row


def test_mixed_sizes_keep_the_long_table_larger_than_the_grids_under_it(tmp_path):
    spec, base = _dense(30), house.teardown(house.rp.load_style("jp-morgan"), auto=False)
    grid = {"kind": "grid", "title": "Sensitivity", "row": 2, "col_header": "Growth", "row_header": "WACC",
            "columns": ["1.0%"] * 8, "rows": [{"label": "9.0%", "cells": ["$1,234,567"] * 8} for _ in range(5)]}
    spec["slides"][0]["panels"] = [dict(spec["slides"][0]["panels"][0], row=1), grid, dict(grid, title="Second")]
    import re

    def sizes(st, name):  # type of the long table and of the grids
        house.rp.render(spec, tmp_path / name, (1333, 749), style=st)
        xml = _xml(tmp_path / name)[0]
        at = lambda t: int(re.findall(r'sz="(\d+)"(?:(?!<a:t>).)*<a:t>' + re.escape(t) + "<", xml)[0]) / 100
        return at("Peer 0"), at("$1,234,567")

    one, mixed = sizes(base, "a.pptx"), sizes(house.calibrate(base, **{"continue": False}), "b.pptx")
    assert one[0] == one[1] < 7  # one size for the page: the table shrinks with the grids
    assert mixed[0] > one[0] and mixed[0] > mixed[1] >= 0.7 * mixed[0]


# --- wave 5 AE: notes at the house's measurements, type ladder (fit.calib.notes, fit.calib.ladder), opt-in --------

def _notes_spec():
    spec = _dense(6)
    spec["slides"][0]["source"] = "Company filings, FactSet as of 1 December 2026"
    spec["slides"][0]["footnotes"] = [f"({i}) A note long enough to wrap onto a second line when the block is narrow."
                                      for i in range(1, 5)]
    return spec


def test_calibrated_notes_sit_at_the_house_anchor_with_its_leading_and_columns(tmp_path):
    import re
    base = house.calibrate(house.rp.load_style("jp-morgan"))
    house.rp.render(_notes_spec(), tmp_path / "a.pptx", (1333, 749), style=base)
    house.rp.render(_notes_spec(), tmp_path / "n.pptx", (1333, 749), style=house.calibrate(
        house.rp.load_style("jp-morgan"), notes={"bottom": 0.99, "columns": 2, "pitch": 1.05, "x1": 0.8}))
    top = lambda x: int(re.search(r'name="Notes"/>.*?<a:off x="\d+" y="(\d+)"', x, re.S).group(1))
    a, n = _xml(tmp_path / "a.pptx")[0], _xml(tmp_path / "n.pptx")[0]
    assert top(n) > top(a) and 'name="Notes 2"' in n and 'name="Notes 2"' not in a
    pt = int(re.search(r'name="Notes"/>.*?sz="(\d+)"', n, re.S).group(1))
    assert f'<a:spcPts val="{round(pt * 1.05)}"/>' in n


def test_type_ladder_leaves_at_most_four_sizes_and_never_grows_a_run(tmp_path):
    import re
    spec, base = _notes_spec(), house.calibrate(house.rp.load_style("morgan-stanley"), **{"continue": False})
    spec["slides"][0]["subtitle"] = "A subtitle"
    grid = {"kind": "grid", "title": "Sensitivity", "row": 2, "col_header": "Growth", "row_header": "WACC",
            "columns": ["1.0%"] * 4, "rows": [{"label": "9.0%", "cells": ["$1,234"] * 4} for _ in range(3)]}
    spec["slides"][0]["panels"] = [dict(spec["slides"][0]["panels"][0], row=1, title="Main"), grid]
    house.rp.render(spec, tmp_path / "a.pptx", (1333, 749), style=base)
    house.rp.render(spec, tmp_path / "l.pptx", (1333, 749), style=house.calibrate(base, ladder=4))
    runs = lambda x: [(int(v) / 100, t) for v, t in re.findall(r'<a:rPr[^>]* sz="(\d+)"(?:(?!</a:r>).)*?<a:t>([^<]*)</a:t>', x, re.S)]
    a, la = runs(_xml(tmp_path / "a.pptx")[0]), runs(_xml(tmp_path / "l.pptx")[0])
    assert [t for _, t in a] == [t for _, t in la]
    assert all(y <= x for (x, _), (y, _) in zip(a, la))
    assert len({z for z, t in a if len(t.strip()) > 1}) > 4 >= len({z for z, t in la if len(t.strip()) > 1})


def test_calibrated_notes_wrap_short_of_the_page_number_instead_of_raising(tmp_path):
    import re
    st = house.calibrate(house.rp.load_style("jp-morgan"), notes={"bottom": 0.99, "pitch": 1.2, "x1": 0.97})
    house.rp.render(_notes_spec(), tmp_path / "n.pptx", (1333, 749), style=st)
    x, w = map(int, re.search(r'name="Notes"/>.*?<a:off x="(\d+)" y="\d+"/><a:ext cx="(\d+)"', _xml(tmp_path / "n.pptx")[0], re.S).groups())
    assert x + w < 0.95 * house.rp.W


@pytest.mark.parametrize("floor", [0.5058, 0.5602])
def test_invalid_style_span_keeps_raw_distance_and_composition_rank(tmp_path, monkeypatch, floor):
    refs = _refs(tmp_path)
    monkeypatch.setattr(house, "span", lambda *args: {"floor": floor, "ceiling": 0.5602})
    monkeypatch.setattr(house.rp, "to_png", lambda *args, **kwargs: [refs[0]])
    result = house.variants(TASK, refs, 1, lambda _: json.dumps(SPEC), out=tmp_path / "out",
                            floor=[house.fd.features(refs[1])])
    variant, = result["variants"]
    assert variant["style_pct"] is None
    assert variant["distance"] >= 0
    assert variant["rank_key"] == round(variant["compose_score"], 4)
