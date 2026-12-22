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
