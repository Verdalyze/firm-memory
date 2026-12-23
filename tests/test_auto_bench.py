import json
import math

from scripts.auto_bench import (SPLIT_FILE, data_shape, deck_metrics, drawn_text, entropy, frame_shape, half, is_graph,
                                kinds, longest_run, numbers, space, type_sizes)


def test_data_shape_title_classes_and_counts():
    assert data_shape("Valuation Summary", "") == "range"
    assert data_shape("Summary of Illustrative & Preliminary Financial Analyses", "") == "range"
    assert data_shape("Selected Precedent Transactions", "") == "peer"
    assert data_shape("Discounted Cash Flow Analysis", "") == "time series"
    assert data_shape("Pro Forma Ownership", "") == "composition"
    assert data_shape("EV to Equity Value Bridge", "") == "bridge"
    assert data_shape("Overview", "a few words 1 2") == "text"
    assert data_shape("Overview", "1 2 3 4 5") == "single kpi"
    assert data_shape("Overview", "FY23A FY24A FY25E FY26E 1 2 3 4 5") == "time series"
    assert data_shape("Overview", " ".join(str(i) for i in range(20))) == "other"


def test_frame_shape_reads_title_and_cells():
    sl = {"title": "Overview", "layout": "tables", "panels": [{"kind": "table", "rows": [{"cells": ["a", "1.0", "2"]}]}]}
    assert frame_shape(sl) == "text"


def test_entropy_and_runs():
    assert entropy([]) == 0.0
    assert entropy(["a", "a"]) == 0.0
    assert math.isclose(entropy(["a", "b"]), 1.0)
    assert longest_run(["a", "a", "b", "a", "a", "a"]) == 3
    assert longest_run([]) == 0


def test_kinds_and_graph():
    ff = {"layout": "football_field"}
    assert kinds(ff) == "football field" and is_graph(ff)
    t = {"layout": "tables", "panels": [{"kind": "grid"}, {"kind": "bullets"}]}
    assert kinds(t) == "table+text" and not is_graph(t)
    c = {"layout": "tables", "panels": [{"kind": "table"}], "side": {"panels": [{"kind": "columns"}]}}
    assert kinds(c) == "columns+table" and is_graph(c)
    assert not is_graph({"layout": "tables", "panels": [{"kind": "cards"}]})


def _img(h, inked_rows, w=40):
    """A BGR image, white except black rows in inked_rows."""
    rows = [bytes([0, 0, 0] * w) if y in inked_rows else bytes([255, 255, 255] * w) for y in range(h)]
    return (w, h, rows, 3)


def test_space_bands_and_gaps():
    h = 100  # content band rows 15..89
    s = space(_img(h, set(range(15, 30)) | set(range(60, 90))))
    assert math.isclose(s["fill"], 45 / 75)
    assert math.isclose(s["band"], 30 / 100)  # rows 30..59
    assert s["mid_gaps"] == 1
    lead = space(_img(h, set(range(50, 90))))
    assert math.isclose(lead["band"], 35 / 100) and lead["mid_gaps"] == 0  # a lead band is not a mid-page gap
    assert space(_img(h, set()))["band"] == 75 / 100


def test_xml_readers():
    xml = '<a:rPr lang="en" sz="1000"/><a:t>$1,234.5</a:t><a:rPr sz="800" b="1"/><a:t>FY2025 (3%)</a:t>'
    assert type_sizes(xml) == [8.0, 10.0]
    assert drawn_text(xml) == ["$1,234.5", "FY2025 (3%)"]
    assert numbers(drawn_text(xml)) == 3


def _page(form, **kw):
    base = {"form": form, "kind": form, "graph": form != "table", "eligible": True, "practice": 0.5, "modal": True,
            "fill": 0.8, "cover": 0.5, "band": 0.1, "mid_gaps": 0, "collisions": 0, "overflow": 0, "n_sizes": 3,
            "min_pt": 7.0, "least": 1.0, "ok95": True, "numbers": 40, "invented": 0, "fallback": False}
    return dict(base, **kw)


def test_deck_metrics():
    ps = [_page("table"), _page("table"), _page("chart", band=0.3, mid_gaps=1), _page("table", fallback=True)]
    d = deck_metrics(ps, 5)
    assert d["pages"] == 4 and d["pages per frame"] == 0.8 and d["fallback pages"] == 1
    assert d["distinct forms"] == 2 and d["longest run"] == 2
    assert d["graph share"] == 0.25 and d["eligible drawn as graph"] == 0.25
    assert d["largest band (max)"] == 0.3 and d["mid gaps"] == 1


def test_split_frozen_and_disjoint():
    sp = json.loads(SPLIT_FILE.read_text())
    dev = {c for g in sp["splits"]["dev"] for c in sp["decks"][g]}
    held = {c for g in sp["splits"]["heldout"] for c in sp["decks"][g]}
    assert not dev & held and len(dev | held) == 55
    assert all(8 <= len(v) <= 15 for v in sp["decks"].values())
    assert half("0001104659-26-134396") == half("0001104659-26-134396") in ("fit", "check")


def test_difference_handles_an_empty_signature():
    from firm_memory.compose import difference
    empty = {"blocks": [], "order": [], "lead": None, "family": "", "share": {}}
    other = {"blocks": [], "order": [["table", "t", [0, 0, 1, 1]]], "lead": ["table", "t"], "family": "one",
             "exhibits": 1, "share": {"table": 1.0}}
    assert difference(empty, other)[0] > 0
    assert difference(other, empty)[0] > 0


def test_tick_labels_are_not_data():
    from scripts.auto_bench import _without, tick_text
    xml = ('<p:sp><p:nvSpPr><p:cNvPr id="3" name="Tick 7"/></p:nvSpPr><a:t>7.00</a:t></p:sp>'
           '<p:sp><p:nvSpPr><p:cNvPr id="4" name="Bar"/></p:nvSpPr><a:t>7.00</a:t></p:sp>')
    assert tick_text(xml) == ["7.00"]
    assert _without(["7.00", "7.00", "x"], ["7.00"]) == ["7.00", "x"]
