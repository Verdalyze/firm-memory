import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import hor_proxy as hp  # noqa: E402


def test_view_maps_back_to_question_sides():
    assert hp.to_question("L", swapped=False) == "L"
    assert hp.to_question("L", swapped=True) == "R"
    assert hp.to_question("R", swapped=True) == "L"


def test_majority_pick_and_tie_break():
    views = [("L", 0.9), ("L", 0.6), ("R", 0.7), ("R", 0.7), ("L", 0.5), ("R", 0.5)]  # 3-3, L conf 2.0 vs R 1.9
    assert hp.majority_pick(views) == "L"
    assert hp.majority_pick([("R", 0.1), ("R", 0.1), ("L", 1.0)]) == "R"
    assert hp.majority_pick([("R", 0.5), ("L", 0.5)]) == "L"  # full tie goes to L


def test_fool_rate_counts_views_on_our_side():
    assert hp.fool_rate(["L", "L", "R", "R", "R", "R"], ours="L") == 2 / 6


def test_verdict_majority_ties_to_fix():
    assert hp.verdict(["yes", "no", "yes"]) == "yes"
    assert hp.verdict(["yes", "no", "fix"]) == "fix"
    assert hp.verdict(["no", "no", "fix"]) == "no"


def test_bootstrap_interval_brackets_mean():
    lo, hi = hp.bootstrap([0.0, 0.5, 1.0, 0.5], n=500, seed=1)
    assert 0.0 <= lo <= 0.5 <= hi <= 1.0
    assert hp.bootstrap([0.2, 0.2], n=50, seed=1) == (0.2, 0.2)


def test_kappa_and_wilson():
    assert hp.kappa([0, 1, 2, 2], [0, 1, 2, 2]) == 1.0
    assert abs(hp.kappa([0, 0, 1, 1], [0, 1, 0, 1])) < 1e-9
    lo, hi = hp.wilson(14, 17)
    assert round(lo, 2) == 0.59 and round(hi, 2) == 0.94
