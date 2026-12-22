import pytest

from scripts.peer_columns import layout


def test_column_centres_align_two_different_units():
    pair = layout([[4, 8], [2, 1], [6, 6]], 1)
    solo = layout([[0.50], [0.25], [0.75]], 1)
    assert [c["center"] for c in pair] == [c["center"] for c in solo]
    assert pair[0]["bars"][1][1] == 1
    assert pair[0]["bars"][0][1] == 0.5
    assert solo[2]["bars"][0][1] == 1
    assert pair[0]["divider"] and not pair[1]["divider"]


@pytest.mark.parametrize(
    "values,split",
    [
        ([[1], [2]], 2),
        ([[1], [2, 3]], 1),
        ([[1], [None]], 1),
        ([[0], [0]], 1),
        ([[1], [-2]], 1),
        ([[float("nan")], [1]], 1),
    ],
)
def test_reject_malformed_groups(values, split):
    with pytest.raises(ValueError):
        layout(values, split)


def test_marks_can_use_the_chart_rail_without_changing_landscape_defaults(monkeypatch):
    import re
    import struct

    from firm_memory import landscape, render_pptx

    monkeypatch.setattr(landscape.marks, "resolve", lambda *_: bytes(16) + struct.pack(">II", 90, 30))

    def height(**options):
        slide = render_pptx._Slide()
        landscape._company(slide, [], "marks", {"name": "Test", "asset_id": "test"}, 0, 0, 180, 50, **options)
        return int(re.search('cy="([0-9]+)"', slide.parts[0])[1]) / render_pptx.PT

    assert height() == 23
    assert height(max_height=38) == 38
    assert height(max_height=60) == 44


def test_subject_cases_do_not_displace_last_peer():
    from scripts.peer_columns import rails

    a, b = rails([10, 9, 8], [[7], [6, 5]])
    assert a == b
    assert a[2] < 0.6 < a[3] < a[4]
    with pytest.raises(ValueError):
        rails([10, 9, 8], [[7], [6, None]])


def test_note_tracks_actual_right_edge_of_narrow_mark(monkeypatch):
    import struct

    from firm_memory import landscape, render_pptx

    monkeypatch.setattr(landscape.marks, "resolve", lambda *_: bytes(16) + struct.pack(">II", 30, 30))
    assert (
        landscape._company(
            render_pptx._Slide(), [], "marks", {"name": "Narrow", "asset_id": "n"}, 10, 0, 80, 28
        )
        == 61
    )
