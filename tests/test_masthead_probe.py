from scripts.masthead_probe import reject


def test_guard_requires_lower_candidate_and_cross_page_support():
    siblings = [(b"x", b"a"), (b"x", b"b"), (b"x", b"c")]
    assert reject(b"x", siblings, True)
    assert not reject(b"x", siblings, False)
    assert not reject(b"x", siblings[:2], True)
    assert not reject(b"y", siblings, True)


def test_repeated_heading_with_stable_body():
    siblings = [(b"x", b"a")] * 4
    assert reject(b"x", siblings, False, guard=False)
    assert not reject(b"x", siblings, True)
