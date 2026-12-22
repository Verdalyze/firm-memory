import pytest

from scripts.visual_choice_audit import signature, summarize


def frame(*slides):
    return {"content": "sample", "frame": 0, "picks": [{"slide": s} for s in slides]}


def panel(kind):
    return {"layout": "tables", "panels": [{"kind": kind}]}


def test_same_graph_different_positions_and_repetitions():
    side = dict(panel("table"), side={"panels": [{"kind": "columns"}] * 2})
    assert signature(side) == signature(panel("columns"))
    stats = summarize([frame(panel("cards"), side, panel("columns"))])
    assert stats["graph_lower_only"] == stats["graph_vs_none"] == 1
    assert stats["different_graph_signatures"] == 0


def test_choices_are_within_frames():
    a = frame({"layout": "football_field"})
    b = dict(frame(panel("bridge")), frame=1)
    assert summarize([a, b])["different_graph_signatures"] == 0
    assert summarize([frame(panel("columns"), panel("bridge"))])["different_graph_signatures"] == 1


def test_bad_input_does_not_inflate_counts():
    with pytest.raises(ValueError):
        summarize([frame(), frame()])
    with pytest.raises(ValueError):
        signature(panel("unknown"))
    assert summarize([frame()])["no_valid"] == 1


def test_missing_mark_notes_flagged_only_on_non_graph_winners():
    notes = ["Bars show value per share.", "Reference lines are dashed."]
    table = dict(panel("table"), footnotes=notes)
    graph = dict(panel("columns"), footnotes=notes)
    unrelated = dict(panel("table"), footnotes=["EBITDA by line of business.", "Line items in USD."])
    assert summarize([frame(table, graph)])["review_first_notes"] == 1
    assert summarize([frame(graph, table)])["review_first_notes"] == 0
    assert summarize([frame(unrelated)])["review_first_notes"] == 0


def test_detects_marks_without_exact_source_wording():
    for text in ("Dashed line indicates the bid.", "The bars represent revenue.", "DOTTED LINES show the median."):
        assert summarize([frame(dict(panel("table"), footnotes=[text]))])["review_first_notes"] == 1
