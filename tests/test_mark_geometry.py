from scripts.mark_geometry import detect


def test_grey_fill_and_sparse_price_marker():
    grey = (160, 164, 168)
    blank = (255, 255, 255)
    rows = [[blank] * 5 + [grey] * 9 + [blank] * 5 for _ in range(10)]
    for row in rows[:5]:
        row[2] = (0, 110, 240)
    assert detect(rows, neutral=True, project=True) == (5, 14)
    assert detect(rows, neutral=False, project=True) is None


def test_white_gap_in_bar_and_absent_bar():
    row = [(0, 90, 190)] * 6 + [(255, 255, 255)] * 2 + [(0, 90, 190)] * 4
    assert detect([row] * 6, neutral=False, project=True) == (0, 12)
    assert detect([[(255, 255, 255)] * 12] * 6, neutral=True, project=True) is None
