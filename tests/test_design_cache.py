from scripts.design_cache import measure, transitions


def rows():
    return [
        {
            "issue": i,
            "source": str(i),
            "heading": ["Arial", 20],
            "body": ["Arial", 10],
            "canvas": [800, 600],
            "origin": [30, 40],
        }
        for i in range(3)
    ]


def test_ancestry_and_revision_must_both_invalidate():
    scores = measure([rows()], "project")
    assert scores["combined"]["exact"] == len(list(transitions(rows())))
    for mode in ("revision", "ancestry", "direct", "reuse"):
        assert scores[mode]["exact"] < scores[mode]["n"]


def test_old_value_can_survive_but_invalid_ids_must_go():
    scores = measure([rows()], "project")
    assert scores["reuse"]["value"] > scores["reuse"]["exact"]
    assert scores["combined"]["extra"] == 0


def test_duplicate_and_unrelated_changes_should_hit_cache():
    scores = measure([rows()], "recent")
    assert scores["combined"]["hits"] >= 2


def test_dependency_edit_invalidates_even_with_same_denials_and_revision(monkeypatch):
    from scripts.preference_lineage import PARENTS, resolve

    events = [("a", 1, "a", "copy", "A")]
    assert resolve(events, {"new"}, "lineage", True) == {"a"}
    monkeypatch.setitem(PARENTS, "copy", ("old", "new"))
    assert resolve(events, {"new"}, "lineage", True) == set()
