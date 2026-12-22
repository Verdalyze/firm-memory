import pytest

from scripts.wave3_o import binom_tail, clopper_pearson, holm, inversions, loco, n_needed


def test_binom_tail():
    assert binom_tail(0, 10) == 1.0
    assert binom_tail(10, 10) == pytest.approx(1 / 1024)
    assert binom_tail(8, 10) == pytest.approx(56 / 1024)


def test_clopper_pearson_brackets_the_rate():
    lo, hi = clopper_pearson(7, 10)
    assert lo == pytest.approx(0.3475, abs=1e-3) and hi == pytest.approx(0.9333, abs=1e-3)
    assert clopper_pearson(0, 5)[0] == 0.0 and clopper_pearson(5, 5)[1] == 1.0


def test_holm_is_monotone_and_capped():
    adj = holm([0.01, 0.04, 0.03, 0.5])
    assert adj == pytest.approx([0.04, 0.09, 0.09, 0.5])


def test_inversions_counts_out_of_order_pairs():
    assert inversions([0, 1, 2]) == 0
    assert inversions([2, 1, 0]) == 3


def test_loco_learns_direction_without_the_held_out_content():
    # the human always picks the lower value, in three contents; one tied pair is not predicted
    diffs = [1.0, -2.0, 0.5, -1.0, 0.0]
    human_a = [False, True, False, True, True]
    contents = ["x", "y", "z", "z", "x"]
    r = loco(diffs, human_a, contents, eps=1e-9)
    assert (r["correct"], r["predicted"]) == (4, 4)
    assert r["folds_same"] == r["folds"]


def test_loco_content_with_only_its_own_signal_is_not_predicted():
    r = loco([1.0, 1.0], [True, True], ["x", "x"], eps=1e-9)
    assert r["predicted"] == 0


def test_power_needs_more_pairs_at_a_stricter_alpha():
    n = n_needed(0.65, 0.05)
    assert 55 <= n <= 75
    assert n_needed(0.65, 0.001) > n
