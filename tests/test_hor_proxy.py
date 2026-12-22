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


# --- HOR-r2 graded tell-count scorer ----------------------------------------------------------------------------------
def _t(tag, box):
    return {"tag": tag, "box": box, "what": ""}


def test_tells_match_on_tag_and_place():
    a = _t("labels and text", [0.1, 0.1, 0.3, 0.2])
    assert hp.tells_match(a, _t("labels and text", [0.12, 0.11, 0.31, 0.22]))  # overlapping boxes
    small = _t("labels and text", [0.1, 0.1, 0.14, 0.14])
    assert hp.tells_match(small, _t("labels and text", [0.15, 0.15, 0.19, 0.19]))  # no overlap, centres 0.07 apart
    assert not hp.tells_match(a, _t("colours", [0.1, 0.1, 0.3, 0.2]))  # other tag
    assert not hp.tells_match(a, _t("labels and text", [0.7, 0.7, 0.9, 0.9]))  # far away


def test_consensus_counts_tells_from_two_of_three_judges():
    j1 = [_t("labels and text", [0.1, 0.1, 0.2, 0.2]), _t("colours", [0.5, 0.5, 0.9, 0.9])]
    j2 = [_t("labels and text", [0.11, 0.1, 0.21, 0.2])]
    j3 = [_t("table style", [0.0, 0.0, 1.0, 1.0]), _t("colours", [0.52, 0.5, 0.9, 0.88])]
    assert hp.consensus_count([j1, j2, j3]) == 2  # labels (j1, j2), colours (j1, j3); table style alone
    assert hp.consensus_count([j1, [], []]) == 0
    # two tells of the same judge never make a consensus on their own
    assert hp.consensus_count([[_t("colours", [0.1, 0.1, 0.2, 0.2]), _t("colours", [0.1, 0.1, 0.2, 0.2])], [], []]) == 0


def test_bad_boxes_are_clamped_and_ordered():
    assert hp.norm_box([0.5, 0.9, 0.1, 1.4]) == [0.1, 0.9, 0.5, 1.0]
    assert hp.norm_box("nonsense") == [0.0, 0.0, 1.0, 1.0]


def test_parse_tells_reply():
    r = hp.parse_tells('x {"tells": [{"tag": "Colours", "box": [0,0,1,1], "what": "w"},'
                       ' {"tag": "weird", "box": [0,0,1,1]}], "bank_made": 35} y')
    assert [t["tag"] for t in r["tells"]] == ["colours", "other"]
    assert r["bank_made"] == 35.0
    import pytest
    with pytest.raises(ValueError):
        hp.parse_tells('{"bank_made": 10}')


def test_spearman_and_median():
    assert abs(hp.spearman([1, 2, 3, 4], [10, 20, 30, 40]) - 1) < 1e-9
    assert abs(hp.spearman([1, 2, 3, 4], [4, 3, 2, 1]) + 1) < 1e-9
    assert abs(hp.spearman([1, 1, 2, 3], [1, 2, 2, 3]) - 5 / 6) < 1e-9  # ties take mid ranks
    assert hp.median([3, 1, 2]) == 2 and hp.median([1, 2, 3, 4]) == 2.5


def test_prepare_erases_and_crops(tmp_path):
    import pytest
    pytest.importorskip("PIL")
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (200, 100), "white")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 199, 19], fill="navy")  # title band
    d.rectangle([150, 80, 190, 95], fill="red")  # a logo
    d.rectangle([20, 40, 120, 60], fill="black")  # content
    src = tmp_path / "p.png"
    im.save(src)
    out = tmp_path / "o.png"
    hp.prepare(src, out, crop=(0.2, 1.0), erase=[(0.74, 0.79, 0.96, 0.96)], width=200)
    o = Image.open(out).convert("RGB")
    assert o.size == (200, 80)
    assert o.getpixel((170, 68)) == (255, 255, 255)  # logo gone
    assert o.getpixel((50, 30)) == (0, 0, 0)  # content kept
    assert o.getpixel((5, 0)) == (255, 255, 255)  # title band cropped away


def test_bars_apply_the_four_registered_rules():
    ch, idn = ["a", "b"], ["c"]
    main = {"a-before": 4, "a-after": 2, "b-before": 3, "b-after": 3, "c-before": 2, "c-after": 2.5,
            "a-real": 1, "c-real": 2}
    retest = {"a-after": 2, "b-after": 4, "c-after": 2}
    r = hp.bars(main, retest, changed=ch, identical=idn, need_changed=1)
    assert r["1 changed improved"] == [1, 2] and r["1 pass"]
    assert r["2 identical median |d|"] == 0.5 and r["2 pass"]
    assert r["3 mean real"] == 1.5 and r["3 mean after"] == 2.25 and r["3 real in after range"] == 1
    assert not r["3 pass"]  # needs 3 real pages in range
    assert "4 spearman" in r and not r["all pass"]
