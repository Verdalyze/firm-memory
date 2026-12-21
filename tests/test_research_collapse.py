from scripts.research_collapse import matched_pairs, balanced


def test_different_known_banks_and_deals_same_type_only():
    rows = [("a", "x", "T"), ("a", "y", "T"), ("b", "x", "T"),
            ("b", "", "T"), ("c", "z", "R")]
    assert list(matched_pairs(rows)) == [(1, 2)]


def test_deal_pair_weight_is_independent_of_slide_count():
    assert balanced({("a", "b"): [0, 2, 1], ("b", "c"): [5]}) == 3


def test_repeat_columns_skip_filed_baseline():
    from scripts.research_collapse import routes
    columns = ["bank", "html1", "native1", "html2", "native2"]
    assert {name: columns[s] for name, s in routes(len(columns))} == {
        "HTML": ["html1", "html2"], "native": ["native1", "native2"]}
    assert list(routes(3)) == [("HTML", slice(1, None, 2))]
