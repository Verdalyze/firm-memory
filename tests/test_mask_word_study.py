import pytest

from scripts.mask_word_study import MARKERS, run


@pytest.fixture(scope='module')
def study():
    return run()


def test_word_controls_enter_the_expected_local_channels(study):
    word = study['probe']
    assert set(word['package']) == set(MARKERS)
    assert set(word['local']) == MARKERS.keys() - {'account', 'field_code'}
    assert {'hidden_body', 'inserted', 'split_client'} <= set(word['accepted'])
    assert 'deleted' not in word['accepted']
    assert 'split_client' not in word['text_mask']
    assert 'split_client' in word['separate_runs']


def test_word_local_style_and_structure_survive_text_masking(study):
    for result in study.values():
        assert result['profile'] == result['text_mask_profile']
    probe = study['probe']
    assert not probe['profile_markers']
    assert probe['profile'] == dict(sections=4, headings=4, tables=2, cells=8, revisions=2,
                                    comments=4, replies=2, runs=22, bold=4, color=2, arial=4,
                                    other_face=2, small=4, large=2)
    assert study['demo']['files'] == 6
    assert study['demo']['profile']['revisions'] == 6


def test_word_prompt_keeps_rules_without_document_text(study):
    word = study['probe']
    assert len(word['legacy_raw']) == 11
    assert word['legacy_masked'] == ['deleted', 'hidden_comment', 'inserted', 'reply', 'resolved']
    assert word['legacy_oracle'] == []
    for result in study.values():
        captured = result['boundary']
        assert captured['markers'] == []
        assert result['rules'] and captured['rules_present'] == result['rules']
    # Two raw examples become the same pair after masking. Preserve the other rule.
    assert (study['demo']['raw_examples'], study['demo']['boundary']['local_examples']) == (3, 2)
    assert (word['raw_examples'], word['boundary']['local_examples']) == (1, 1)
    assert word['boundary']['local_markers'] == ['deleted', 'inserted']
