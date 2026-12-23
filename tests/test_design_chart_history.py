import random

import pytest

from scripts.design_chart_history import choose, iou, masks, similarity

LEFT = [0.0, .1, .4, .8]
RIGHT = [.5, .1, .9, .8]
ALT = [.5, .1, 1, .9]


def row(issue, boxes, w=720, series="a", status="single"):
    return {"issue": issue, "canvas": [w, 540], "boxes": boxes, "series": series, "status": status}


def test_area_and_invalid_rectangles():
    assert iou(LEFT, LEFT) == 1 and iou(LEFT, RIGHT) == 0
    assert iou(ALT, RIGHT) == pytest.approx(.7)
    for bad in ([2, 0, 1, 1], [0, .2, .4, float("nan")], [0, 0, .4, 1.03], [0, 0, 0, 0]):
        with pytest.raises(ValueError):
            iou(bad, RIGHT)


def test_no_future_cross_role_partial_or_silent_backfill():
    data = [row("2023Q2", [RIGHT]), row("2025Q1", [RIGHT], 960, status="partial"),
            row("2026Q1", [LEFT], 960), row("2025Q4", [RIGHT], 960, series="b")]
    pools = masks(data, "a", "2026Q1")
    assert pools["latest"] == pools["old"] == [data[0]]
    assert pools["four"] == pools["two"] == pools["canvas_four"] == []
    assert pools["canvas"] == [data[0]]
    assert choose([]) is None
    with pytest.raises(ValueError):
        masks(data + [data[0]], "a", "2026Q1")


def test_never_reuse_a_panel_and_ignore_order():
    pytest.importorskip("scipy")
    assert similarity([LEFT, RIGHT], [RIGHT, LEFT]) == pytest.approx(100)
    assert similarity([LEFT, RIGHT], [RIGHT]) == pytest.approx(50)
    assert similarity([LEFT, RIGHT], [LEFT, LEFT]) == pytest.approx(50)
    assert similarity([LEFT], []) == 0


def test_actual_observation_tie_break_and_canvas_are_historical():
    pytest.importorskip("scipy")
    data = [row("2024Q2", [LEFT]), row("2024Q3", [LEFT]), row("2025Q3", [RIGHT], 960),
            row("2025Q4", [ALT], 960), row("2026Q1", [LEFT], 720)]
    assert choose(data[:2]) == data[1]
    rng = random.Random(33)
    for _ in range(5):
        pools = masks(rng.sample(data, len(data)), "a", "2026Q1")
        assert choose(pools["all"]) == data[1]
        assert choose(pools["canvas"]) == choose(pools["four"]) == data[3]


def test_identical_canvas_tie_control_and_absence_scoring():
    pytest.importorskip("scipy")
    from scripts.design_chart_history import recommend, score
    history = [row("2024Q4", [LEFT]), row("2025Q1", [LEFT]), row("2025Q3", [RIGHT])]
    picks = recommend(history, "a", "2026Q1")
    assert len(picks["random_four"]) == 3
    outcome = score(picks, row("2026Q1", [RIGHT]))
    assert outcome["all"]["score"] == 0
    assert outcome["four"]["score"] == pytest.approx(100.)
    assert outcome["random_four"]["score"] == pytest.approx(200./3)
    absent = score(picks, row("2026Q1", [], status="partial"))
    assert absent["latest"]["unsupported"] and absent["latest"]["score"] == 0
    empty = score(recommend(history, "b", "2026Q1"), row("2026Q1", [LEFT]))
    assert all(not arm["coverage"] and arm["score"] == 0 for arm in empty.values())
