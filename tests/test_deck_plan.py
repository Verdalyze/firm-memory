"""deck.plan: deck-level form planner with a graph-share target, a run cap and a practice floor (AUTO-alternation)."""
import itertools
import random

import pytest

from firm_memory import deck


def c(score, form="table", practice=1.0):
    return {"score": score, "form": form, "graph": form in deck.GRAPH_FORMS, "practice": practice}


def brute(pages, **kw):
    best = max(itertools.product(*[range(len(p["candidates"])) for p in pages]),
               key=lambda ks: deck.plan_objective(pages, list(ks), **kw))
    return deck.plan_objective(pages, list(best), **kw)


def test_zero_weights_is_greedy():
    rnd = random.Random(3)
    pages = [{"candidates": [c(rnd.random(), rnd.choice(deck.FORMS)) for _ in range(3)]} for _ in range(6)]
    assert deck.plan(pages, 0.5, 3, 0.4, w_graph=0, w_run=0, w_same=0, w_forms=0) == deck.greedy(pages)


def test_graph_target_flips_a_close_call():
    pages = [{"candidates": [c(0.90), c(0.85, "chart")]} for _ in range(4)]
    assert deck.plan(pages, 0.5, 9, 0.5, w_graph=0.1, w_run=0, w_same=0).count(1) == 2


def test_forms_target_adds_a_new_form():
    pages = [{"candidates": [c(0.9), c(0.88, "text")]}, {"candidates": [c(0.9)]}, {"candidates": [c(0.9)]}]
    assert deck.plan(pages, 0, 9, 1.0, forms_target=2, w_graph=0, w_run=0, w_same=0, w_forms=0.1) == [1, 0, 0]


def test_practice_floor_blocks_a_form_unless_nothing_meets_it():
    pages = [{"candidates": [c(0.9), c(0.99, "chart", practice=0.01)]},
             {"candidates": [c(0.9, "chart", practice=0.0)]}]
    assert deck.plan(pages, 0.5, 9, 0.5, w_graph=0, w_run=0, w_same=0, w_forms=0) == [0, 0]


def test_dp_matches_brute_force():
    rnd = random.Random(7)
    for _ in range(25):
        pages = [{"candidates": [c(rnd.random(), rnd.choice(deck.FORMS)) for _ in range(rnd.randint(1, 3))]}
                 for _ in range(rnd.randint(1, 6))]
        kw = dict(graph_target=rnd.random(), run_cap=rnd.randint(1, 3), same_target=rnd.random(),
                  w_graph=rnd.random() / 5, w_run=rnd.random() / 5, w_same=rnd.random() / 5, w_forms=rnd.random() / 5,
                  forms_target=rnd.randint(0, 4), floor=0.0)
        picks = deck.plan(pages, **kw)
        assert deck.plan_objective(pages, picks, **kw) == pytest.approx(brute(pages, **kw))
