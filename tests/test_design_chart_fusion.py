import pytest
from scripts.design_chart_fusion import combine, vote

LEFT = [.02, .1, .37, .65]
RIGHT = [.56, .2, .95, .7]
LOWER = [.56, .21, .95, .72]


def test_assignment_before_averaging():
    pytest.importorskip("scipy")
    out = combine([RIGHT, LEFT], [LEFT, LOWER])
    assert out[0] == pytest.approx([.56, .205, .95, .71])
    assert out[1] == LEFT


def test_missing_or_disagreeing_channels():
    pytest.importorskip("scipy")
    assert combine([], []) == []
    assert combine([RIGHT], []) == [RIGHT]
    assert combine([], [LEFT]) == [LEFT]
    assert combine([RIGHT], [LEFT]) == [RIGHT]
    assert combine([RIGHT], [LEFT], strict=True) == []
    assert combine([RIGHT], [RIGHT, LEFT], strict=True) == []


def test_early_evidence_ties_and_three_way_votes():
    pytest.importorskip("scipy")
    assert vote([], [], []) == []
    assert vote([LEFT], [], [RIGHT]) == [LEFT]
    assert vote([], [LEFT], [RIGHT]) == [LEFT]
    assert vote([LEFT], [RIGHT], [LOWER]) == [RIGHT]
    assert vote([RIGHT], [LEFT], [LEFT]) == [LEFT]
