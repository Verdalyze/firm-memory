import pytest

from scripts.design_updates import choose


def row(i, **kwargs):
    return dict(
        {
            "issue": i,
            "source": str(i),
            "canvas": [960, 540],
            "heading": ["A", 18, "000000"],
            "body": ["B", 9],
            "origin": [30, 30],
        },
        **kwargs,
    )


def test_independent_issues_confirm_fields_separately():
    a, b, c = row(0), row(1, body=["C", 8]), row(2, body=["C", 8], origin=[30, 31])
    assert choose([a, b, b], "confirm") == choose([a], "confirm")
    assert choose([c, a, b, b], "confirm") == dict(choose([a], "confirm"), body=b["body"])


def test_canvas_switch_resets_relative_coordinates():
    a, b = row(0), row(1, canvas=[612, 792], origin=[12, 26])
    assert choose([a, b], "hybrid") == choose([b], "recent")


def test_conflicting_issue_or_reissued_identical_file():
    a, b = row(0), row(1, source="0")
    with pytest.raises(ValueError):
        choose([a, row(0, source="other", origin=[1, 2])], "recent")
    assert choose([a, b], "recent") == choose([a], "recent")


def test_projected_policy_requires_a_real_prior_profile():
    a, b, c = row(0), row(1, body=["C", 8], origin=[30, 31]), row(2, body=["C", 8], origin=[30, 32])
    assert choose([a, b, c], "project") == choose([c], "recent")


def test_same_issue_does_not_confirm_even_if_digest_changes():
    a, b = row(0), row(1, body=["C", 8])
    assert choose([a, b, dict(b, source="revision")], "confirm") == choose([a], "recent")
