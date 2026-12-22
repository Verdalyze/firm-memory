import pytest

from scripts.signed_peer_grid import group_bars

GROUPS = [["a"], ["b"], ["c", "d", "e"]]
RATES = {"a": -1.6, "b": 3.7, "c": 15.5, "d": 6.0, "e": 3.2}


def test_swapped_companies_keep_their_numbers_and_negative_bar():
    normal = group_bars(GROUPS, RATES)
    swapped = group_bars([["a"], ["b"], ["d", "c", "e"]], RATES)
    assert normal[2][0] == swapped[3][0] == "c"
    assert normal[2][1] == swapped[3][1] == 15.5
    assert normal[2][2] == swapped[2][2]
    assert normal[0][1] < 0
    assert normal[3][2] - normal[2][2] < normal[2][2] - normal[1][2]


@pytest.mark.parametrize(
    "order,values",
    [
        ([["a"], ["b"], ["c", "d", "d"]], RATES),
        (GROUPS, dict(RATES, f=5)),
        (GROUPS, dict(RATES, c=None)),
        (GROUPS, dict(RATES, c=float("nan"))),
        (GROUPS, dict.fromkeys("abcde", 0)),
        (GROUPS, dict.fromkeys("abcd", 1)),
    ],
)
def test_reject_same_width_with_changed_entities_or_invalid_units(order, values):
    with pytest.raises(ValueError):
        group_bars(order, values)


def test_paired_growth_uses_one_zero_and_one_scale():
    from scripts.signed_peer_grid import scales

    a, b, c, d = scales(
        [
            {"scale": "growth", "values": {"a": -1.6, "b": 15.5}},
            {"scale": "growth", "values": {"a": 2.7, "b": 10.7}},
            {"values": {"a": 45.3}},
            {"values": {"a": 17.2}},
        ]
    )
    assert a == b == (-1.6, 15.5)
    assert c == (0, 45.3) and d == (0, 17.2)
