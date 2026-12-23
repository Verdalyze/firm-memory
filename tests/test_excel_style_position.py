from collections import Counter
from xml.etree import ElementTree as ET

from scripts.excel_style_position import cells, compare, controls, masked, XN


def test_only_occupied_visible_cells_keep_style_and_coordinates():
    sheet = ET.fromstring(f'''<worksheet xmlns="{XN[1:-1]}"><cols>
    <col min="2" max="3" hidden="1"/><col min="3" max="3" width="15"/></cols>
    <sheetData><row r="1">
    <c r="A1" s="1" t="s"><v>0</v></c><c r="B1"><v>0</v></c>
    <c r="C1"><f>not evaluated</f></c><c r="D1" s="1"/>
    <c r="E1" t="inlineStr"><is><t>hidden text</t></is></c>
    </row><row r="2" hidden="1"><c r="C2"><v>4</v></c></row></sheetData></worksheet>''')
    expected = {(1, 1): 'A', (1, 3): 'B', (1, 5): 'B'}
    assert cells(sheet, ['B', 'A']) == expected
    assert masked(sheet, ['B', 'A']) == expected
    assert "hidden text" not in ET.tostring(sheet, encoding='unicode')


def test_rank_agreement_tolerates_only_blank_spacers():
    before = {(2, 1): 'A', (4, 3): 'B'}
    after = {(2, 1): 'A', (5, 4): 'B'}
    assert compare(before, after) == {'bag': 100, 'exact': 50, 'rank': 100}
    after[3, 1] = 'C'
    assert compare(before, after)['rank'] == 40
    assert compare(after, before) == compare(before, after)


def test_permutations_preserve_style_margins_but_move_values():
    source = {(r, c): (r, c) for r in range(1, 9) for c in range(1, 4)}
    variants = controls(source, seed=5)
    assert variants == controls(source, seed=5)
    for k in ('blocks', 'shuffle'):
        assert Counter(variants[k].values()) == Counter(source.values())
        assert variants[k].keys() == source.keys()
        scores = compare(source, variants[k])
        assert scores['bag'] == 100 and scores['rank'] == scores['exact'] < 100
    for k in ('row', 'column', 'both'):
        scores = compare(source, variants[k])
        assert scores['exact'] < scores['rank'] == 100


def test_style_swap_is_not_a_change_when_all_styles_are_identical():
    source = {(r, 1): 'same' for r in range(1, 21)}
    assert controls(source, seed=1)['blocks'] == source


def test_mask_control_reports_any_occupancy_regression():
    # A blanked cell and an occupied marker are distinct to the extractor.
    xml = ET.fromstring(f'''<worksheet xmlns="{XN[1:-1]}"><sheetData><row r="1">
    <c r="A1"><f>1+1</f><v>2</v></c><c r="B1" s="1"/>
    </row></sheetData></worksheet>''')
    assert masked(xml, ['A', 'B']) == {(1, 1): 'A'}
    assert xml.find(f".//{XN}f") is None
    assert xml.find(f".//{XN}v").text == '0'


def test_sensitivity_excludes_real_revisions_and_noop_swaps_are_not_positives():
    from scripts.excel_style_position import sensitivity

    records = [dict(arm='year', rank=30, changed=True), dict(arm='blocks', rank=100, changed=False),
               dict(arm='shuffle', rank=90, changed=True), dict(arm='row', rank=94, changed=True),
               dict(arm='blocks', rank=95, changed=True)]
    assert sensitivity(records, 'rank', 95) == dict(positive=2, negative=2, flagged=2, detected=1)


def test_sparse_inserts_use_first_style_and_are_unlabeled():
    from scripts.excel_style_position import sensitivity

    source = {(1, 3): 'A', (2, 1): 'B', (3, 2): 'C'}
    variants = controls(source, seed=0)
    assert variants['sparse_row'] == {**variants['row'], (2, 1): 'A'}
    assert variants['sparse_column'] == {**variants['column'], (1, 2): 'A'}
    records = [dict(arm=arm, changed=True, **compare(source, variants[arm]))
               for arm in ('sparse_row', 'sparse_column')]
    assert all(row['rank'] < 95 for row in records)
    assert sensitivity(records, 'rank', 95) == dict(positive=0, negative=0, flagged=0, detected=0)


def test_replay_refuses_existing_output(tmp_path):
    import pytest
    from scripts.excel_style_position import run

    prior = tmp_path / "summary.json"
    prior.write_text("original results")
    with pytest.raises(FileExistsError):
        run([], tmp_path)
    assert prior.read_text() == "original results"
