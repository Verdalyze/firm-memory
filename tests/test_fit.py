import json
import tempfile
from pathlib import Path

import pytest

from firm_memory import fit, house
from firm_memory import render_pptx as rp
from firm_memory import spec as sm
from test_house import FACTS, SPEC, TASK, _refs

# A measured auto profile (wave 2 G, Centerview's book: large type, about 22 lines)
CV = {"schema": 1, "font": "Arial", "margin": 0.0661, "palette": {"primary": "022698", "accent": "A6BDF9", "accent_light": "A6BDF9", "tint": "DAE6FF", "text": "121617"}, "rules": [{"y": 0.1213, "x0": 0.1772, "x1": 0.9459, "color": "4D6B8E", "pt": 1.92}, {"y": 0.1367, "x0": 0.0751, "x1": 0.7047, "color": "4668D4", "pt": 1.44}], "title": {"size": 0.0466, "bold": False, "italic": False, "color": "010202", "case": "as-is", "top": 0.0773, "max_lines": 2, "x": 0.0681}, "body": {"size": 0.0186, "row_pitch": 1.7921, "air": 0}, "table": {"header_rule": ["000000", 0.75], "row_rule": None, "last_rule": ["000000", 0.75]}, "notes": {"size": 0.0158, "color": "6E6E78", "italic": False, "run_on": False, "columns": 1, "bottom": 0.9373, "x0": 0.0681, "x1": 0.6977}, "footer": {"rule": None, "band": None, "text": "none", "y": 0.95, "size": 0.013, "color": "404040", "page_bar": False, "page_x1": 0.967}, "slug": "auto", "subtitle": {"size": 0.0317, "color": "02040E", "bold": True, "gap": 0.0109, "italic": False}, "content_top": 0.192, "content_bottom": 0.8897, "from_base": []}
SIZE = (999, 750)


def _table(n, cols=6, title="Selected transactions"):
    return {"kind": "table", "title": title, "columns": ["Target / Acquirer"] + [f"Metric {i}" for i in range(cols - 1)],
            "rows": [{"cells": [f"Alpha Holdings {i} / Beta Corp"] + ["$1,234.5"] * (cols - 1)} for i in range(n)]}


def _slide(*panels, **kw):
    return dict({"layout": "tables", "title": "Selected precedent transactions", "subtitle": "", "panels": list(panels),
                 "footnotes": [], "source": "Company proxy statement"}, **kw)


def test_budget_rows_fit_the_renderer_at_house_pitch_and_shrink_with_bigger_type():
    b = fit.budget(CV, SIZE)
    assert 15 <= b["rows"] <= 21  # wave 2 G measured about 22 lines here, headers included
    rp.render({"spec": 2, "deck": {"firm": "K"}, "slides": [_slide(_table(b["rows"]))]},
              Path(tempfile.mkdtemp()) / "x.pptx", SIZE, style=CV)  # the stated limit renders
    big = json.loads(json.dumps(CV))
    big["body"]["size"] *= 1.3
    assert fit.budget(big, SIZE)["rows"] < b["rows"]
    assert b["title_chars"] <= 90 and b["subtitle_chars"] > 0 and b["notes_chars"] > 100 and b["columns"] >= 6
    nosub = dict(CV)
    nosub.pop("subtitle")
    assert fit.budget(nosub, SIZE)["subtitle_chars"] == 0
    text = fit.limits_text(fit.budget(nosub, SIZE))
    assert f"at most {b['rows']} rows" in text and "no subtitle" in text and "fewer than 3 peers" in text


def test_over_says_what_was_measured_and_what_to_cut():
    b = fit.budget(CV, SIZE)
    probs = fit.over(_slide(_table(b["rows"] + 9), footnotes=["x" * (b["notes_chars"] + 50)]), b)
    assert any(f"has {b['rows'] + 9} rows" in p and f"holds {b['rows']}" in p and "drop or merge 9 rows" in p for p in probs)
    assert any("notes area holds" in p for p in probs)
    assert fit.over(_slide(_table(b["rows"])), b) == []
    wide = fit.over(_slide(_table(5, cols=b["columns"] + 2)), b)
    assert wide and "2 columns" in wide[0]


def test_trial_reports_an_empty_band_as_rows_to_add():
    b = fit.budget(CV, SIZE)
    picked, probs = fit.trial(_slide(_table(3, cols=6)), CV, SIZE, b)
    assert not picked["picked"]
    assert any("content height empty" in p and "add at least" in p for p in probs)


def test_trial_reports_an_overfull_page_with_line_counts():
    b = fit.budget(CV, SIZE)
    s = _slide(_table(b["rows"] - 2), _table(8, title="Applied range"))
    s["panels"][1]["row"] = 2
    s["panels"][0]["row"] = 1
    picked, probs = fit.trial(s, CV, SIZE, b)
    assert not picked["picked"]
    assert any("does not fit" in p and "lines stacked" in p for p in probs)


def test_trial_passes_a_page_that_fits():
    b = fit.budget(CV, SIZE)
    notes = ["(1) " + "word " * (b["notes_chars"] // 10)]  # notes half of their budget
    for n in (b["fill_rows"], b["rows"]):  # the stated window composes
        picked, probs = fit.trial(_slide(_table(n), footnotes=notes), CV, SIZE, b)
        assert picked["picked"] and probs == []
    assert fit.trial(_slide(_table(b["fill_rows"] - 2), footnotes=notes), CV, SIZE, b)[1]


def test_tidy_merges_a_footnote_source_into_one_source_line():
    s = _slide(_table(3), source="Source: Company proxy statement. Growth computed from projections.",
               footnotes=["Source: Company proxy statement (Unaudited Prospective Financial Information).",
                          "(1) Non-GAAP."])
    t = fit.tidy(s, CV)
    assert t["footnotes"] == ["(1) Non-GAAP."]
    assert t["source"].lower().count("company proxy statement") == 1
    assert "Unaudited Prospective" in t["source"] or "Growth computed" in t["source"]
    two = fit.tidy(_slide(_table(3), source="Bloomberg", footnotes=["Source: FactSet"]), CV)
    assert "Bloomberg" in two["source"] and "FactSet" in two["source"] and two["footnotes"] == []
    assert s["footnotes"][0].startswith("Source")  # the input is not changed


def test_tidy_keeps_a_subtitle_the_house_cannot_draw():
    nosub = {k: v for k, v in CV.items() if k != "subtitle"}
    s = _slide(_table(3), title="DCF analysis", subtitle="Management case")
    t = fit.tidy(s, nosub)
    assert t["subtitle"] == "" and t["title"] == "DCF analysis: Management case"
    long = fit.tidy(_slide(_table(3), title="T" * 70, subtitle="Implied value per share of common stock"), nosub)
    assert long["subtitle"] == "" and long["footnotes"][0] == "Note: Implied value per share of common stock."
    assert fit.tidy(s, CV)["subtitle"] == "Management case"  # a house with a subtitle slot keeps it


def test_thin_flags_a_two_peer_table_only_on_peer_pages():
    two = _slide(_table(2), {"kind": "table", "title": "x", "columns": ["a"], "rows": [{"cells": ["Mean"]}]})
    two["panels"][0]["rows"].append({"cells": ["Median"] + ["1.0x"] * 5, "style": "subtotal"})
    assert fit.thin(two, "trading comps") and "only 2 peers" in fit.thin(two, "trading comps")[0]
    assert fit.thin(_slide(_table(5)), "precedent transactions") == []
    target = _slide(_table(2))
    target["panels"][0]["rows"].append({"cells": ["Target Co (reference)"] + ["n.a."] * 5})
    assert fit.thin(target, "trading comps")  # wave 2 G EV-COMPS: two peers and an n.a. target row
    assert fit.thin(two, "DCF") == []
    assert fit.thin(two, "premiums paid") == []  # wave 3 L EV-PREM: the check split a quartile table into 3 panels


def test_date_warnings_catch_a_price_labelled_with_the_wrong_date():
    facts = ("The closing price of $15.75 per share on November 6, 2026. The unaffected price was $14.10 on "
             "October 23, 2026.")
    bad = {"slides": [{"layout": "football_field", "lines": [{"label": "Unaffected price (10/23/26)", "value": "15.75"}]}]}
    good = {"slides": [{"layout": "football_field", "lines": [{"label": "Unaffected price (10/23/26)", "value": "14.10"},
                                                              {"label": "Current (11/6/26)", "value": "15.75"}]}]}
    w = fit.date_warnings(bad, facts)
    assert len(w) == 1 and "11/6/26" in w[0]
    assert fit.date_warnings(good, facts) == []
    assert sm.role_warnings(good, facts) == []


def test_house_fit_path_states_limits_and_feeds_measured_failures_back(tmp_path):
    over = json.loads(json.dumps(SPEC))
    over["slides"][0]["footnotes"] = ["Source: Filings", "(1) " + "Methodology prose. " * 150]
    prompts, replies = [], [over, SPEC]
    res = house.variants(TASK, _refs(tmp_path), 2, lambda p: prompts.append(p) or json.dumps(replies[len(prompts) - 1]),
                         out=tmp_path / "out", render_png=False, fit=True)
    assert "Hard limits for this house's page" in prompts[0]
    assert "the notes area holds" in prompts[1] and "cut " in prompts[1]
    assert not res["problems"] and res["variants"]
    assert [bool(a) for a in res["attempts"]] == [True, False]
    assert all(not f.startswith("Source") for f in res["spec"]["slides"][0]["footnotes"])


def test_house_default_path_is_unchanged(tmp_path):
    prompts = []
    house.variants(TASK, _refs(tmp_path), 1, lambda p: prompts.append(p) or json.dumps(SPEC), out=tmp_path / "o",
                   render_png=False)
    assert "Hard limits" not in prompts[0]


def test_explain_turns_a_render_error_into_lines_per_row():
    b = fit.budget(CV, SIZE)
    s = _slide(dict(_table(14), row=1), dict(_table(9, title="Implied value"), row=2))
    msg = fit.explain(s, b, "the renderer cannot draw this spec: panel rows do not fit the slide; shorten that text")
    assert "row 1: 16, row 2: 11" in msg and f"holds {b['rows'] + 2}" in msg and f"remove about {27 - b['rows'] - 2} rows" in msg


def test_trial_keeps_the_models_own_arrangement_when_it_passes(monkeypatch):
    b = fit.budget(CV, SIZE)
    monkeypatch.setattr(fit.cp, "compose", lambda *a, **k: {"picked": [], "pool": 0, "rejected": {"fit": 3}})
    notes = ["(1) " + "word " * (b["notes_chars"] // 10)]
    picked, probs = fit.trial(_slide(_table(b["rows"]), footnotes=notes), CV, SIZE, b)
    assert probs == [] and picked["picked"][0]["family"] == "own"


def test_thin_accepts_the_combined_page_it_asks_for():
    s = _slide(_table(2), {"kind": "labelled", "title": "Peers", "rows": [{"cells": ["Peer A", "8.0x"]}]})
    assert fit.thin(s, "trading comps") == []


def test_bank_names_match_whole_words_only(tmp_path):
    spec = json.loads(json.dumps(SPEC))
    spec["slides"][0]["footnotes"] = ["(1) Includes subsequent purchases."]
    res = house.variants(TASK, _refs(tmp_path), 1, None, out=tmp_path / "o", spec=spec, forbid=["UBS"], render_png=False)
    assert not any("UBS" in p for p in res["problems"])
    spec["slides"][0]["footnotes"] = ["(1) Per UBS research."]
    res = house.variants(TASK, _refs(tmp_path), 1, None, out=tmp_path / "p", spec=spec, forbid=["UBS"], render_png=False)
    assert any("UBS" in p for p in res["problems"])


def test_long_cells_count_as_the_lines_they_wrap_to():
    b = fit.budget(CV, SIZE)
    deals = {"kind": "table", "title": "Selected M&A transactions",
             "columns": ["Announced", "Target", "Business description", "EV / EBITDA"],
             "rows": [{"cells": ["7/28/2025", "Alpha Nordic A/S", "Alpha develops, manufactures and supplies vaccines "
                                 "for public health markets in Europe, North America and Asia. " * 2, "7.5x"]}] * 7}
    assert fit._body_lines(deals, b["line_chars"]) >= 14
    probs = fit.over(_slide(deals), b)
    assert probs and "wrap to about" in probs[0] and "has 7 rows" in probs[0]
    msg = fit.explain(_slide(deals), b, "the renderer cannot draw this spec: panel row does not fit; x")
    assert "lines fit" not in msg and "remove about" in msg


def test_a_measured_pitch_tighter_than_a_line_uses_the_renderers_minimum():
    tight = json.loads(json.dumps(CV))
    tight["body"]["row_pitch"] = 1.04  # wave 3 L, Kroll exc-2: measured pitch under the 1.2 line height
    b = fit.budget(tight, SIZE)
    rp.render({"spec": 2, "deck": {"firm": "K"}, "slides": [_slide(_table(b["rows"]))]},
              Path(tempfile.mkdtemp()) / "x.pptx", SIZE, style=tight)
