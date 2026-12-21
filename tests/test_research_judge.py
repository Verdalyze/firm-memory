from scripts.research_judge import comparison, neighbors


def test_pair_ties():
    assert [comparison(v, 1) for v in (0, 1, 2)] == [0, .5, 1]


def test_other_deals_and_banks_only():
    meta = [('a', 'x'), ('a', 'y'), ('b', 'x'), ('c', 'z')]
    assert neighbors(meta, 0, False) == [2, 3]
    assert neighbors(meta, 0, True) == [3]


def test_library_excludes_all_later_samples():
    meta = [('a', 'x'), ('b', 'y'), ('c', 'z')]
    assert neighbors(meta, 2, True, limit=1) == [0]


def test_pilot_votes_require_two_agreeing_labels():
    from scripts.research_judge import majority
    assert majority("GUF") == "U"
    assert majority("FFU") == "F"
    assert majority("GGF") == "G"


def test_source_cues_ignore_styles_and_require_repeated_blanks():
    from scripts.research_review import cues
    assert cues("<style>.supplied{}</style>ND ND") == (False, False)
    assert cues("Source: supplied excerpt <b>ND</b> ND Not disclosed") == (True, True)
