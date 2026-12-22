from scripts.revision_basis import conflicts, fit, premium


def test_revision_conflicts_require_same_date_method_and_side():
    a = ("June", "peers", "low")
    b = ("July", "peers", "low")
    assert conflicts([("initial", {a: 520}), ("repeat", {a: 520}), ("next", {a: 450, b: 570})]) == {
        a: {520: ["initial", "repeat"], 450: ["next"]}
    }


def test_round_at_display_precision():
    assert premium(705, (915, 1055))
    assert premium(705, (915, 1060))
    assert not premium(714, (915, 1055))
    assert premium(714, (930, 1070))


def test_pixel_mapping_does_not_use_disputed_bar():
    predict = fit([(100, 45), (200, 55), (300, 65)])
    assert abs(predict(500) - 85) < 1e-6


def test_rebind_by_visible_date_and_role_not_slot():
    from scripts.revision_basis import DATES, METHODS, bind
    from scripts.utz_swap_probe import KEY

    a = bind(KEY, DATES[1:], METHODS)
    assert bind(KEY, DATES[:0:-1], METHODS) != a
    assert bind(KEY, DATES[1:], METHODS[::-1]) != a
    reverse = {(1 - d, r, s): v for (d, r, s), v in KEY.items()}
    assert bind(reverse, DATES[:0:-1], METHODS) == a
