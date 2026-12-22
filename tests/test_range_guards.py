from scripts.range_guards import guarded, guide_columns, sparse, supported


def test_guide_veto_only_when_candidate_is_mostly_guide():
    mask = {2, 3, 4, 5}
    assert guarded((2, 6), mask, 1, False) is None
    assert guarded((2, 32), mask, 1, False) == (2, 32)
    assert guarded(None, mask, 1, True) is None


def test_consensus_requires_recurring_ink():
    black = (10, 10, 10)
    white = (255, 255, 255)
    assert guide_columns([[black, black], [white, black], [white, black]]) == {1}


def test_floor_drops_true_short_ranges_too():
    assert guarded((3, 8), set(), 2, True) is None
    assert guarded((3, 9), set(), 2, True) == (3, 9)


def test_uniform_divider_does_not_veto_every_range():
    assert sparse({0, 1, 2, 3}, 4) == set()


def test_hollow_candidate_is_not_a_filled_bar():
    paper = (255,) * 3
    dark = (30,) * 3
    assert not supported((0, 5), [[dark, paper, paper, paper, dark]] * 10)
    assert supported((0, 5), [[dark] * 5] * 10)


def test_band_can_miss_center_and_reject_sparse_guide():
    from scripts.range_guards import band

    paper = (255,) * 3
    dark = (30,) * 3
    assert band((0, 12), [[paper] * 12] * 4 + [[dark] * 12] * 6)
    assert not band((0, 12), [[paper, dark] * 6] * 10)
