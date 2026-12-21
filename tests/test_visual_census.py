from scripts.research_visual_census import families, question, rates, evaluate, census


def test_labels():
    assert question("DCF") == question("discounted cash flow") == "DCF"
    assert question("football field") is None
    assert question("valuation summary table") is None
    assert families(["line chart with volume bars", "indexed line chart"]) == {"line", "bar"}
    assert families(["sensitivity table", "comps table", "median reference lines"]) == {"sensitivity", "table"}
    assert families(["stacked bar chart", "range bar chart"]) == {"stacked", "range"}
    assert families(["stacked bar chart with line overlay"]) == {"stacked", "line"}
    assert families([]) == set()


def test_equal_issuer_weights_and_holdout():
    groups = {"a": [{"table"}] * 9, "b": [{"line"}]}
    assert rates(groups, pairs=True)["with_table"]["line"] == 0
    assert rates(groups)["issuer"]["table"] == .5
    assert rates(groups)["page"]["table"] == .9
    folds = evaluate({"x": groups, "y": {"c": [{"line"}], "d": [{"line"}]}})
    assert folds["a"]["supported"] == 0
    assert folds["a"]["global"] == folds["a"]["question"]
    groups.update({"e": [{"table"}], "f": [{"table"}]})
    folds = evaluate({"x": groups, "y": {"c": [{"line"}], "d": [{"line"}]}})
    assert folds["a"]["supported"] == 9
    assert folds["a"]["question"] < folds["a"]["global"]


def test_repeated_deck(tmp_path):
    (tmp_path / "manifest.jsonl").write_text('{"accession":"one","cik":"123"}')
    for book in ("book1", "book2"):
        folder = tmp_path / "one" / book
        folder.mkdir(parents=True)
        (folder / "p.jpg").write_bytes(b"same page")
        (folder / "p.json").write_text('{"slide_type":"DCF","chart_types":[]}')
    assert census(tmp_path)["questions"]["DCF"]["pages"] == 1
