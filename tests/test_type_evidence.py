from scripts.type_evidence import combine


def test_conflict_does_not_mix_visual_fields():
    native = ("Verdana-Bold", 25, 52, 9)
    ribbon = {"top": 0.026, "cap": 0.028, "x": 0.045, "color": "889CAD"}
    result = combine(native, 0.085, ribbon)
    assert result["status"] == "review_conflict"
    assert result["face"] == "Verdana-Bold"
    assert "color" not in result
    assert result["left_fraction"] == 52 / 960


def test_raster_only_keeps_face_and_point_size_unknown():
    title = {"top": 0.063, "cap": 0.044, "x": 0.048, "color": "5A3A7B"}
    result = combine(None, None, title)
    assert result["face"] is result["size_pt_at_960"] is None
    assert result["status"] == "review_ink_only"
    assert result["cap_fraction"] == 0.044
    assert result["left_fraction"] == 0.048
    assert combine(None, None, None) is None


def test_agreement_and_native_only():
    title = {"top": 0.063, "cap": 0.044, "x": 0.048, "color": "5A3A7B"}
    native = ("Example", 30, 45, 11)
    assert combine(native, 0.062, title)["status"] == "aligned"
    assert combine(native, 0.062, None)["status"] == "native_only"


def test_ink_touching_edge_is_not_a_margin():
    wedge = {"top": 0.063, "cap": 0.033, "x": 0, "color": "083B5B"}
    assert combine(None, None, wedge) is None
