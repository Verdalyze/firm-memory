from scripts.prism_marks import score


def test_blank_only_the_bar_not_adjacent_ink():
    rows = [[(0, 0, 0)] * 5 + [(255, 255, 255)] * 6 + [(0, 140, 250)] * 11] * 8
    assert score(rows, 110, 2, (242, 264), True, True) == ((242, 264), 0, (220, 230))
    assert rows[0][-1] == (0, 140, 250)


def test_wrong_bar_and_missing_are_distinct():
    blank = (255, 255, 255)
    rows = [[blank] * 9] * 4
    assert score(rows, 1, 1, (4, 9), True, True) == (None, None, None)
    assert score([[(0, 0, 0)] * 9] * 4, 1, 1, (6, 10), True, True)[1] == 5


def test_route_by_other_rows_only():
    from scripts.prism_marks import route

    vivid = ((2, 8), 0, None)
    absent = (None, None, None)
    gray = ((4, 7), 2, (11, 22))
    assert route([vivid, vivid, absent], [gray] * 3) == [gray, gray, absent]
    assert route([absent] * 3, [gray] * 3) == [gray] * 3
