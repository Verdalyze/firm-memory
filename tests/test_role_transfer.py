from scripts.role_transfer import match, overlap, threshold


def test_empty_features_never_create_agreement():
    assert overlap([], []) == 0
    assert overlap([1, 2, 0], [1, 1, 1]) == 0.5


def test_reject_ties_and_weak_candidate():
    assert match([("foo", 0.8), ("bar", 0.8)], 0.5) is None
    assert match([("foo", 0.4)], 0.5) is None
    assert match([("foo", 0.6), ("bar", 0.5)], 0.5) == "foo"
    assert match([], 0.5) is None


def test_floor_excludes_all_calibration_impostors():
    floor = threshold([0.64, 0.38])
    assert match([("foo", 0.64)], floor) is None
    assert match([("foo", 0.65)], floor) == "foo"


def test_heading_groups_adjacent_runs_without_stealing_other_panel():
    from scripts.role_transfer import heading_words

    def span(x, text):
        return {"text": text, "size": 20, "bbox": (x, 43, x + 115, 77)}

    spans = [span(25, "Cybersecurity"), span(145, "M&A Activity"), span(510, "Financing Activity")]
    assert heading_words(spans, spans[0]) == {"cybersecurity", "m&a", "activity"}


def test_exclusive_token_rejects_shared_heading():
    from scripts.role_transfer import distinct

    assert distinct({"m&a", "activity"}, [{"financing", "activity"}]) == {"m&a"}


def test_separate_votes_abstain_when_body_disagrees():
    from scripts.role_transfer import consensus

    assert consensus({"a": [1, 0, False, 0.1], "b": [0, 0, False, 0.9]}, 0.51, 0.08) is None
    assert consensus({"a": [1, 0, False, 0.9], "b": [0, 0, False, 0.1]}, 0.51, 0.08) == "a"
