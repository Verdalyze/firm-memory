from scripts.mask_excel_study import profile, run


def test_excel_format_vocab_and_redacted_comparison():
    study = run()
    assert study['versions'] == 6 and study['format_edits'] == 3
    assert study['rules'] == ['format: number format changed']
    assert study['exemplars'] == 0
    assert study['typed_local'] == study['masked_aliases'] == {'decimal_1': 9, 'multiple_1': 9}
    assert study['text_mask_then_typed'] == {'other': 18}
    assert profile([{'formats': {'A1': '0.0%', 'A2': '0.0"Customer"'}}]) == {'percent_1': 1, 'other': 1}


def test_excel_profile_excludes_hidden_text_and_unknown_format_literals():
    study = run()['probe']
    views = study['retained']
    assert {'zirconsheet', 'zirconrow', 'zirconcol', 'zirconcache', 'zirconunit'} <= set(views['local'])
    assert {'ZIRCONCACHE', 'zirconalias'}.isdisjoint(views['local'])
    assert 'Orchidstone' in views['local'] and 'Orchidstone' not in views['prompt']
    assert study['formats'] == {'other': 3}
    assert not views['profile']
