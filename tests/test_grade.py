from datetime import date

import pytest

from firm_memory.grade import grade_edits, pattern


def ed(kind, before=None, after=None, slide=1, author="Ann", d="2026-12-01", deliv="oak", from_slide=-1):
    return {"from_slide": slide if from_slide == -1 else from_slide, "matter": "m", "deliverable": deliv, "from_version": f"{deliv}1", "to_version": f"{deliv}2",
            "slide": slide, "kind": kind, "before": before, "after": after, "author": author, "date": d}


def ver(path, slides=(), comments=()):
    return {"path": path, "props": {}, "slides": [{"index": i + 1, "title": t, "text": x}
            for i, (t, x) in enumerate(slides)], "comments": list(comments)}


def test_pattern_examples():
    assert pattern(ed("title", "Market overview", "Revenue grew twelve percent on strong demand.")) == "title: topic → sentence"
    assert pattern(ed("title", "A very long title here now", "Short")) == "title: shortened"
    assert pattern(ed("text", "a" * 100, "a" * 50)) == "text: cut >20%"
    assert pattern(ed("text", "a" * 50, "a" * 100)) == "text: expanded >20%"
    assert pattern(ed("text", "Rev $1,000", "Rev 1000")) == "text: numbers reformatted"
    assert pattern(ed("text", "alpha beta", "gamma delta")) == "text: reworded"
    assert pattern(ed("font", "14", "12")) == "font: size down"
    assert pattern(ed("font", "false", "true")) == "font: bold on"
    assert pattern(ed("color", "FF0000", "00FF00")) == "color: changed"
    assert pattern(ed("shape", "0,0,10,10", "5,0,10,10")) == "shape: moved right"
    assert pattern(ed("shape", "0,9,10,10", "0,0,10,10")) == "shape: moved up"
    assert pattern(ed("shape", "0,0,10,10", "0,0,20,10")) == "shape: enlarged"
    assert pattern(ed("shape", "0,0,20,20", "0,0,10,10")) == "shape: shrunk"
    assert pattern(ed("table", "a\nb", "a\nb\nc")) == "table: rows added"
    assert pattern(ed("chart", "barChart", "lineChart")) == "chart: barChart → lineChart"
    assert pattern(ed("slide_removed")) == "slide: removed"
    assert pattern(ed("slide_moved")) == "slide: moved"


def test_pattern_never_leaks_client_text():
    for k in ("title", "text", "font", "color", "shape", "table", "slide_added"):
        p = pattern(ed(k, "Acme Corp plan", "Acme Corp revised plan, and more words here today."))
        assert "acme" not in p.lower()
    assert "acme" not in pattern(ed("chart", "AcmeChart", "Acme Revenue")).lower()
    assert pattern(ed("chart", "Acme", None)) == "chart: other → none"
    assert pattern(ed("chart", "pieChart, Acme", "scatterChart")) == "chart: pieChart, other → scatterChart"


def test_font_patterns_by_attribute():
    assert pattern(ed("font", "font=Arial", "font=Calibri")) == "font: typeface changed"
    assert pattern(ed("font", "size=None", "size=14.0")) == "font: size set"
    assert pattern(ed("font", "size=14.0", "size=None")) == "font: size removed"
    assert pattern(ed("font", "size=12.0", "size=14.0")) == "font: size up"
    assert pattern(ed("font", "bold=True", "bold=False")) == "font: bold off"
    assert pattern(ed("font", "bold=None", "bold=True")) == "font: bold on"


NOW = date(2026, 12, 1)


def graded(edits, versions=None, finals=None, roles=None, now=NOW):
    return grade_edits(edits, versions or {}, finals or {}, roles or {}, now)


def test_single_occurrence_low_but_nonzero():
    g = graded([ed("color", "a", "b")])[0]
    assert g["factors"]["recurrence"] == 0.4 and g["grade"] > 0


def test_grade_factors():
    v = ver("oak1", [("T", "x")], [{"slide": 1, "author": "Bob", "date": None, "text": "c"}])
    final = ver("oakF", [("T", "keep this text")])
    e = ed("text", "old", "Keep  This text", author="ann", d="2026-12-01")
    g = graded([e, ed("text", "old", "Keep  This text", deliv="p2")], {"oak1": v}, {"oak": final}, {"ANN": "Partner"})[0]
    f = g["factors"]
    assert f == pytest.approx({"who": 1.0, "survived": 1.0, "explained": 1.0, "recurrence": 0.6, "recency": 1.0})
    assert abs(g["grade"] - 0.6) < 1e-9
    assert g["pattern"] == "text: expanded >20%"


def test_role_weights_and_unknown():
    es = [ed("color", author=a) for a in ("Pat", "Mo", "Zed")]
    w = [g["factors"]["who"] for g in graded(es, roles={"pat": "MD", "mo": "analyst"})]
    assert w == [0.9, 0.4, 0.5]


def test_recency_half_life():
    r = graded([ed("color", d="2025-12-01"), ed("color", d=None, deliv="z")])
    assert abs(r[0]["factors"]["recency"] - 0.5) < 1e-9
    assert r[1]["factors"]["recency"] == 1.0


def test_finals_never_cross_matters():
    from datetime import date
    from firm_memory.grade import grade_edits
    final = lambda text: {"path": "x", "props": {}, "comments": [],
                          "slides": [{"index": 1, "title": "", "text": text}]}
    edit = {"matter": "alpha", "deliverable": "deck", "from_version": "a1", "to_version": "a2", "slide": 1,
            "kind": "text", "before": "old words", "after": "new words", "author": "p", "date": None}
    finals = {("alpha", "deck"): final("something else"), ("beta", "deck"): final("new words")}
    (g,) = grade_edits([edit], {}, finals, {}, date(2026, 12, 19))
    assert g["factors"]["survived"] == 0.3  # alpha's own final dropped it; beta's must not count


def test_survived_uses_bodies_and_titles_separately():
    final = {"path": "f", "props": {}, "comments": [], "slides": [
        {"index": 1, "title": "Market", "text": "extra line\nMarket\nmore words"},
        {"index": 2, "title": "Zed", "text": "Zed\nbody"}]}
    f = {("m", "oak"): final}
    sv = lambda e: graded([e], finals=f)[0]["factors"]["survived"]  # noqa: E731
    assert sv(ed("text", "x", "Extra  line more words")) == 1.0  # title not first in the slide text
    assert sv(ed("title", "x", "zed")) == 1.0
    assert sv(ed("title", "x", "body")) == 0.3  # a body word is not a title
    assert sv(ed("text", "x", "market")) == 0.3  # a title is not body text
    assert sv(ed("slide_removed", "Zed", None)) == 0.3


def test_explained_matches_comment_on_old_slide_index():
    v = ver("oak1", [("A", "a"), ("B", "b")], [{"slide": 2, "author": "Bob", "date": None, "text": "c"}])
    g = lambda e: graded([e], {"oak1": v})[0]["factors"]["explained"]  # noqa: E731
    assert g(ed("text", "b", "bb", slide=1, from_slide=2)) == 1.0  # new index 1 came from old slide 2
    assert g(ed("text", "a", "aa", slide=2, from_slide=1)) == 0.6  # new index 2 matches the comment but old slide 1 does not
    assert g(ed("slide_added", None, "T", slide=2, from_slide=None)) == 0.6


def test_text_patterns_name_what_reviewers_did_without_client_text():
    from firm_memory.grade import pattern
    t = lambda b, a: pattern({"kind": "text", "before": b, "after": a})
    assert t("EV of $412m implies 8.5x", "EV of $412m implies 8.5x\nSource: Company filings, FactSet as of Mar-2026") == "text: source line added"
    assert t("Peers trade at 9.1x\n(1) Excludes Acme", "Peers trade at 9.1x") != "text: source line added"
    assert t("Key takeaways\nStrong growth\nMargin upside\nValuation range 8-10x", "Valuation range 8-10x") == "text: summary box removed"
    assert t("Summary: buyers like it\nRange 8-10x", "Range 8-10x") == "text: summary box removed"
    assert t("Revenue grew strongly across all segments this year", "Revenue grew") == "text: cut >20%"  # generic cut still works


def test_text_patterns_work_on_flattened_shape_text():
    from firm_memory.grade import pattern
    t = lambda b, a: pattern({"kind": "text", "before": b, "after": a})
    assert t("EV of € 416 m implies 8.0 x", "EV of €416m implies 8.0x Source: Company filings, Dec-2025") == "text: source line added"
    assert t("Key takeaways Strong growth Margin upside Range 8-10x", "Range 8-10x") == "text: summary box removed"
    assert t("Valuation summary Range 8-10x", "Valuation summary Range 8.0x-10.0x") != "text: summary box removed"
