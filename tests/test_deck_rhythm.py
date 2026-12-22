"""deck.choose: one variant per page for a whole deck (wave 4 R, docs/research/protocols/R-rhythm.md)."""
import itertools
import random

from firm_memory import deck

FULL = [(0, 0, 1, 1)]
SPLIT = [(0, 0, 0.5, 1), (0.5, 0, 0.5, 1)]
ZERO = {"same": 0.0, "repeat": 0.0, "run": 0.0}


def c(score, form="table", boxes=FULL):
    return {"score": score, "form": form, "boxes": boxes}


def test_form_of_slide():
    assert deck.form_of({"layout": "football_field"}) == "football_field"
    assert deck.form_of({"layout": "tables", "panels": [{"kind": "columns"}, {"kind": "table"}]}) == "mixed"
    assert deck.form_of({"layout": "tables", "panels": [{"kind": "table"}, {"kind": "labelled"}]}) == "table"
    assert deck.form_of({"layout": "tables", "panels": [{"kind": "bullets"}]}) == "text"
    assert deck.form_of({"layout": "tables", "panels": [{"kind": "bridge"}, {"kind": "table"}]}) == "bridge"
    assert deck.form_of({"layout": "tables", "panels": [{"kind": "line"}]}) == "chart"
    assert deck.form_of({"layout": "tables", "panels": [{"kind": "table"}],
                         "side": {"panels": [{"kind": "columns"}]}}) == "mixed"


def test_layout_iou():
    assert deck.layout_iou(FULL, FULL) == 1.0
    assert deck.layout_iou(FULL, SPLIT) == 0.5
    assert deck.layout_iou([], []) == 1.0 and deck.layout_iou(FULL, []) == 0.0


def test_one_candidate_each_and_no_rhythm_is_greedy():
    pages = [{"candidates": [c(0.9)]} for _ in range(5)]
    assert deck.choose(pages) == [0] * 5
    rnd = random.Random(1)
    pages = [{"candidates": [c(rnd.random(), rnd.choice(deck.FORMS)) for _ in range(3)]} for _ in range(6)]
    assert deck.choose(pages, weights=ZERO) == deck.greedy(pages)


def test_repeat_penalised_except_for_parallel_content():
    first = {"candidates": [c(0.95)]}
    second = {"candidates": [c(0.95), c(0.94, boxes=SPLIT)]}
    assert deck.choose([first, second], target=None) == [0, 1]
    assert deck.choose([first, dict(second, parallel=True)], target=None) == [0, 0]


def test_same_form_target_and_run_cap():
    pages = [{"candidates": [c(0.95, "table"), c(0.94, "mixed")]} for _ in range(4)]
    alt = deck.choose(pages, target=0.0, weights={"same": 0.05, "repeat": 0, "run": 0})
    forms = [pages[i]["candidates"][k]["form"] for i, k in enumerate(alt)]
    assert all(a != b for a, b in zip(forms, forms[1:]))
    assert deck.choose(pages, target=1.0) == [0] * 4
    long = [{"candidates": [c(0.95, "table"), c(0.90, "mixed")]} for _ in range(8)]
    got = deck.choose(long, target=None, weights={"same": 0, "repeat": 0, "run": 0.1}, cap=3)
    forms = [long[i]["candidates"][k]["form"] for i, k in enumerate(got)]
    assert max(len(list(g)) for _, g in itertools.groupby(forms)) <= 3


def test_dp_matches_brute_force():
    rnd = random.Random(7)
    boxes = [FULL, SPLIT, [(0, 0, 1, 0.5), (0, 0.5, 1, 0.5)]]
    for _ in range(30):
        pages = [{"parallel": rnd.random() < 0.3,
                  "candidates": [c(round(rnd.uniform(0.85, 1), 3), rnd.choice(["table", "mixed", "chart"]),
                                   rnd.choice(boxes)) for _ in range(rnd.randint(1, 3))]} for _ in range(rnd.randint(2, 6))]
        kw = {"target": rnd.random(), "weights": {"same": 0.03, "repeat": 0.04, "run": 0.05}, "cap": 2}
        best = max(itertools.product(*[range(len(p["candidates"])) for p in pages]),
                   key=lambda ks: deck.objective(pages, list(ks), **kw))
        got = deck.choose(pages, **kw)
        assert abs(deck.objective(pages, got, **kw) - deck.objective(pages, list(best), **kw)) < 1e-9


def test_rhythm_stats():
    st = deck.rhythm(["table", "table", "mixed", "table"], [True, True, False], [False, True, False])
    assert st["same_form_rate"] == 1 / 3 and st["runs"] == [2, 1, 1]
    assert st["repeat_nonparallel"] == [1, 2] and st["same_form_and_repeat"] == 1 / 3
