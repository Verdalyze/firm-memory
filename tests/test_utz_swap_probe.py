from scripts.utz_swap_probe import KEY, checks, swap


def test_swap_inside_range_needs_an_endpoint_side():
    trial = swap(KEY, (0, 1, 0), (0, 1, 1))
    assert checks(trial) == {"order", "slot"}


def test_swap_of_plausible_lows_same_method():
    trial = swap(KEY, (0, 1, 0), (1, 1, 0))
    assert checks(trial) == {"date", "slot"}


def test_equal_value_noop_and_missing_slot():
    assert not checks(swap(KEY, (0, 6, 1), (1, 6, 1)))
    trial = dict(KEY)
    trial.pop((0, 7, 2))
    assert {"page", "slot"} <= checks(trial)


def test_exchange_whole_ranges_keeps_order():
    from scripts.utz_swap_probe import whole_ranges

    trials = list(whole_ranges(KEY))
    assert len(trials) == 66
    assert all("order" not in checks(t) and "page" not in checks(t) for t in trials)
