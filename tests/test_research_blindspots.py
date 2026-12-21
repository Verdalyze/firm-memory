from scripts.research_blindspots import classify


def test_border_warning_is_distinct_from_dom_collision_and_preference():
    results = {}
    for subject, category in (("real", "Excessive Text Density"), ("candidate", "Occluded Content")):
        results["id", "flaws", subject, None] = {"flaws": [{"category": category}]}
    for order, verdict in (("CR", "worse"), ("RC", "better")):
        results["id", "pair", None, order] = {"verdict": verdict}
    assert classify(results, "id") == (True, False, "split")
    results["id", "pair", None, "CR"]["verdict"] = "better"
    assert classify(results, "id") == (True, False, "better")
