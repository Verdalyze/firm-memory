from scripts.atlas_tables import text_features, table_paths


def test_number_features_ignore_dates_but_count_entries():
    assert text_features("2024E US sales $25.00, growth 13%")[0] == 2
    assert text_features("Closing 2025E 2024A")[0] == 0


def test_table_candidates_must_be_unannotated_and_confident():
    rows = [dict(image=str(i), annotated=i==1, collection='Deal books') for i in range(3)]
    assert table_paths(rows, [0.95, 0.98, 0.2], 0.9) == ['0']
