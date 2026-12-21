from scripts.release_screen import disposition


def test_defect_precedes_preference():
    assert disposition(True, (False,False)) == 'repair'
    assert disposition(False, (True,True)) == 'inspect'
    assert disposition(False, (True,False)) == 'inspect'
    assert disposition(False, (False,False)) == 'review_evidence'
    assert disposition(False, ()) == 'incomplete'
