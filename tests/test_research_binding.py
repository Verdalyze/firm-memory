from scripts.research_binding import evaluate, pages


def test_boundary_includes_text_before_image():
    assert pages('<p>First</p><img src="a.jpg"><div style="page-break-before:always">Second<img src="b.jpg">') == [
        ("a.jpg", "First"), ("b.jpg", "Second")]


def test_no_order_or_numeric_leakage():
    source = "Alpha $1.20 $2.30 Beta $3.40 $4.50"
    assert evaluate(source, "$3.40–$4.50 for Beta\n$1.20–$2.30 for Alpha") == "support"
    assert evaluate(source, "Alpha and Beta imply $3.40–$4.50 and $1.20–$2.30, respectively") == "flag"
    assert evaluate(source, "Alpha $1.20–$4.50\nBeta $3.40–$2.30") == "flag"
    assert evaluate(source, "Alpha $1.20–$4.50\nBeta $3.40–$5.30") == "absent_value"


def test_nonlocal_and_missing_labels():
    assert evaluate("Alpha Beta $1 $2", "Alpha $1\nBeta $2") == "tie"
    assert evaluate("Alpha $1 $2", "Alpha $1\nBeta $2") == "absent_label"
    assert evaluate("Alpha 11.00 Beta 2", "Alpha $1.00\nBeta $2") == "absent_value"


def test_range_order_is_independent_of_source():
    assert evaluate("", "Alpha $3–$2\nBeta $1–$2", method="order") == "flag"
    assert evaluate("", "Alpha $1–$2\nBeta $3–$4", method="order") == "tie"


def test_repeated_terms_are_ambiguous():
    assert evaluate("Alpha $1 Beta $2 Alpha", "Alpha $1\nBeta $2", method="unique") == "repeat"


def test_first_mentions_avoid_later_distractor():
    assert evaluate("Alpha $1 Beta Other Alpha $2", "Alpha $1\nBeta $2", method="first") == "support"
