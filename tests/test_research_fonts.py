from scripts.research_fonts import missing_faces


def test_require_all_faces_even_when_another_family_renders():
    sample = "name type\n--- ---\nAAAAAA+Arial-BoldMT TrueType\nBBBBBB+LiberationSans TrueType"
    assert missing_faces(sample, ["Arial-BoldMT", "ArialMT"]) == ["ArialMT"]


def test_embedded_font_without_subset_prefix():
    assert missing_faces("name type\n--- ---\nVerdana TrueType", ["Verdana"]) == []
