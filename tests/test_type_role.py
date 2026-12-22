from scripts.type_role import compatible, decide


def test_missing_or_shifted_ink_abstains():
    a = {"top": 0.07, "x": 0.03, "cap": 0.03, "color": "222222"}
    assert compatible(a, a)
    assert not compatible(a, None)
    assert not compatible(a, dict(a, cap=0.04))
    assert not compatible(a, dict(a, top=0.12))


def test_filtering_before_retrieval_can_promote_the_runner_up():
    pool = {1: (1.0, 0.9), 2: (0.7, 0.6)}
    assert decide(pool, {2}, "plain", (0.5, 0.1)) == 1
    assert decide(pool, {2}, "before", (0.5, 0.1)) == 2
    assert decide(pool, {2}, "after", (0.5, 0.1)) is None
