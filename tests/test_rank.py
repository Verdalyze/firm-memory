import random

from firm_memory import rank


def _variants(n_sets=12, seed=1):
    """Synthetic sets of two variants, 3 families; the judge prefers the lower `band`."""
    rng = random.Random(seed)
    vs, js = {}, []
    for s in range(n_sets):
        fam = f"f{s % 3}"
        for k in "ab":
            f = {name: rng.random() for name in rank.FEATURES}
            vs[f"{s}{k}"] = {"set": str(s), "family": fam, "features": f, "hand": rng.random()}
        a, b = vs[f"{s}a"], vs[f"{s}b"]
        win = "A" if a["features"]["band"] < b["features"]["band"] else "B"
        js.append({"id": s, "left": f"{s}a", "right": f"{s}b", "repeat_of": None, "choice": win,
                   "accept_A": True, "accept_B": False})
    return vs, js


def test_fit_learns_a_separable_direction():
    X = [[1.0, 0.0], [-1.0, 0.0], [2.0, 0.3], [-2.0, -0.3]]
    w = rank.fit(X, [1, 0, 1, 0])
    assert w[0] > 0.5 and abs(w[1]) < w[0]


def test_analyse_leaves_family_out_and_beats_chance_on_learnable_judge():
    vs, js = _variants(30)
    rep = rank.analyse(vs, js)
    assert rep["decisive"] == 30 and rep["heldout"]["n"] == 30
    assert set(rep["heldout"]["per_family"]) == {"f0", "f1", "f2"}
    assert rep["heldout"]["ranker"] >= 0.8
    assert rep["weights_all"]["band"] < 0


def test_repeats_ties_and_errors_are_kept_out_of_training_and_counted():
    vs, js = _variants(6)
    js.append({"id": 100, "left": js[0]["right"], "right": js[0]["left"], "repeat_of": 0,
               "choice": "B" if js[0]["choice"] == "A" else "A"})  # consistent swap
    js.append({"id": 101, "left": js[1]["right"], "right": js[1]["left"], "repeat_of": 1, "choice": "tie"})
    js[2] = dict(js[2], choice="tie")
    js.append({"id": 102, "left": "0a", "right": "0b", "repeat_of": None, "error": "x"})
    rep = rank.analyse(vs, js)
    assert rep["decisive"] == 5 and rep["ties"] == 1 and rep["errors"] == 1
    assert rep["consistency"] == {"repeats": 2, "agree": 1}


def test_binomial_tail():
    assert rank._binom_tail(0, 4) == 1.0
    assert rank._binom_tail(4, 4) == 1 / 16


def test_features_on_a_measured_two_table_row():
    from firm_memory import compose as cp
    t1 = {"title": "Build", "kind": "table", "columns": ["$m", "2026E", "2027E"],
          "rows": [{"cells": ["Revenue", "5,722", "6,007"]}, {"cells": ["EBITDA", "1,203", "1,310"]}]}
    t2 = dict(t1, title="Bridge", columns=["Item", "$m"], rows=[{"cells": ["Debt", "400"]}] * 6)
    sl = {"layout": "tables", "title": "P", "panels": [dict(t1, row=1), dict(t2, row=1)], "footnotes": [], "source": "S"}
    m = cp.measure(sl)
    _, terms = cp.score(m, None, 7.0, sl, max_hole=1, max_band=1, max_ragged=1, max_stretch=99)
    f = rank.features(m, sl, terms)
    assert set(f) == set(rank.FEATURES + rank.READ)
    assert f["width_balance"] > 0 and f["depth_balance"] > 0 and f["stretch"] > 0
