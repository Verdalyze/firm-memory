import json
from pathlib import Path

import pytest

from firm_memory import funding

SAMPLE = (Path(__file__).parents[1] / 'examples/funding.csv').read_text()


def run(tmp_path, capsys, data=SAMPLE, code=0):
    path = tmp_path / 'input.csv'
    path.write_text(data)
    assert funding.main([str(path), '--units', 'EUR millions']) == code
    return json.loads(capsys.readouterr().out)


def test_bridge(tmp_path, capsys):
    out = run(tmp_path, capsys)
    assert out['units'] == 'EUR millions'
    assert out['equity_change'] == '-9'
    assert out['effects'] == {'Purchase price':'10', 'Fees':'1', 'Term loan':'-12', 'Existing cash':'-8'}
    assert out['residual'] == '0'
    assert [v['implied_equity'] for v in out['scenarios']] == ['40', '31']


def test_identical_missing_use_cannot_cancel(tmp_path, capsys):
    out = run(tmp_path, capsys, SAMPLE.replace('95,105', '94,104'), 1)
    assert out['residual'] == '0'
    assert all(row['uses_minus_reported'] == '-1' for row in out['scenarios'])


def test_same_error_on_both_sides_still_fails(tmp_path, capsys):
    data = SAMPLE.replace('100,111', '100,112')
    out = run(tmp_path, capsys, data, 1)
    assert out['scenarios'][1]['sources_minus_reported'] == '-1'
    assert out['scenarios'][1]['sources_minus_uses'] == '0'


def test_one_sided_mismatch(tmp_path, capsys):
    out = run(tmp_path, capsys, SAMPLE.replace('40,31', '40,31.001'), 1)
    assert out['residual'] == '0.001'
    assert out['scenarios'][1]['sources_minus_uses'] == '0.001'


@pytest.mark.parametrize('old,new', [
    ('03-05','01-05'), ('03-05','02-30'), ('03-05','02-10'),
    ('Term loan','fees'), ('Fees',' '), ('Fees','Fees\x1b'),
    ('equity,','source,'), ('source,','equity,'), ('total_uses','total_sources'),
    ('5,6','5,NaN'), ('5,6','5,'), ('5,6','5,-1'), ('5,6','5,1,2'),
    ('5,6','5,0.0001'), ('kind','type'), ('source','foo'),
])
def test_bad_input(tmp_path, capsys, old, new):
    with pytest.raises(SystemExit) as err:
        run(tmp_path, capsys, SAMPLE.replace(old,new))
    assert err.value.code == 2
    assert not capsys.readouterr().out
