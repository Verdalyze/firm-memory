from scripts.auto_space import guard, sign_test


def test_guard_drops_dirty_picks_only_when_a_clean_one_exists():
    clean = {"space": {"fill": 0.8}, "overflow": 0, "collisions": 0}
    over = {"space": {"fill": 0.9}, "overflow": 2, "collisions": 0}
    hit = {"space": {"fill": 0.9}, "overflow": 0, "collisions": 1}
    assert guard([over, clean, hit]) == [clean]
    assert guard([over, hit]) == [over, hit]


def test_sign_test_one_sided():
    assert sign_test(0, 0) == 1.0
    assert abs(sign_test(17, 7) - 0.0320) < 1e-3
    assert sign_test(5, 0) == 1 / 32
