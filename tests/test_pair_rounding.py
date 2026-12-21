from scripts.research_pair_rounding import difference, reverses, stress


def test_touching_intervals_abstain():
    assert difference("1052","1053") == (-2,0)
    assert not reverses((-2,0),(3,5))
    assert reverses((-2,-1),(3,5))
    assert reverses((3,5),(-2,-1))


def test_sign_changes_and_counterfactuals():
    rows = stress()
    assert sum(reverses(a,b) for a,b in rows.values()) == 2
    assert len(rows) == 8
    assert rows['European Wax Center'][1] == (42.5-0.75,42.5+0.75)
    assert rows['Personalis'][0][0] == 0
    assert rows['Personalis'][1][0] == 15


def test_reported_delta_can_resolve_boundary():
    from scripts.research_pair_rounding import corroborate
    a,b = stress()['Mister Car Wash']
    assert reverses(corroborate(a, '-1'), corroborate(b, '4'))
    assert corroborate(a,'4') is None
