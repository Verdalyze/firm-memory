from scripts.step_trace import trace_steps


BLUE = (40, 90, 220)


def chart():
    rows = [[(250, 250, 250)] * 30 for _ in range(23)]
    for x in range(3, 27):
        rows[6 if x < 14 else 17][x] = (99, 143, 255)
        rows[12][x] = (200, 200, 200)
    for y in range(6, 18):
        rows[y][14] = BLUE
    rows[3][8] = BLUE
    return rows


def test_tracks_tinted_step_in_page_coordinates():
    traced = trace_steps(chart(), (3, 2, 26, 20), BLUE)
    assert traced["approximate"]
    assert traced["segments"] == [[[3, 6], [14, 6], [14, 17], [26, 17]]]
    assert traced["gaps"] == []


def test_hidden_jump_is_not_bridged():
    rows = chart()
    for y in range(9, 15):
        rows[y][14] = (250, 190, 10)
    traced = trace_steps(rows, (3, 2, 26, 20), BLUE)
    assert len(traced["segments"]) == 2
    assert traced["gaps"] == [[14, 14]]


def test_empty_columns_and_missing_series():
    rows = chart()
    for x in range(19, 22):
        rows[17][x] = (255, 255, 255)
    traced = trace_steps(rows, (3, 2, 26, 20), BLUE)
    assert traced["gaps"] == [[19, 21]]
    assert len(traced["segments"]) == 2
    missing = trace_steps(rows, (3, 2, 26, 20), (230, 30, 30))
    assert missing["gaps"] == [[3, 26]]
    assert not missing["segments"]


def test_visible_riser_ends_survive_a_reverse_step():
    rows = chart()
    for y in range(9, 15):
        rows[y][14] = (250, 190, 10)
    traced = trace_steps([row[::-1] for row in rows], (3, 2, 26, 20), BLUE)
    assert traced["occlusions"] == [[15, 9, 14]]
    assert traced["segments"] == [[[3, 17], [15, 17], [15, 15]], [[15, 8], [15, 6], [26, 6]]]


def test_hue_wrap_and_noise_inside_a_gap():
    rows = chart()
    for x in range(3, 27):
        if x != 12:
            rows[9][x] = (224, 38, 44)
    rows[18][12] = (220, 40, 40)
    traced = trace_steps(rows, (3, 2, 26, 20), (224, 44, 38))
    assert traced["gaps"] == [[12, 12]]
    assert traced["segments"] == [[[3, 9], [11, 9]], [[13, 9], [26, 9]]]
