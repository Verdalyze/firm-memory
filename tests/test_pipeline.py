import pytest

from firm_memory import cli, visual_review, office

HEADER = 'stage,count,weighted_contract,gross_contract,weighted_revenue,gross_revenue\n'
ROWS = 'Open,7,4.0,8.0,2.3,4.0\nDiligence,2,1.0,1.5,0.8,1.0\nFinal,1,1.0,1.0,0.8,0.8\n'
TOTAL = 'Total,10,6.0,10.5,4.0,5.8\n'


def render(tmp_path,body,target='5.0',full_from=None):
    CSV = tmp_path/'book.csv'
    CSV.write_text(HEADER+body)
    out=tmp_path/'book.pptx'
    cli.main(['pipeline',str(CSV),'--target',target,'--title','New business','--period','2026E',
              '--units','EUR millions','--source','Sales ledger 30 June','--out',str(out)]+(['--full-from',full_from] if full_from else []))
    return out


def test_pipeline_rounded_total(tmp_path):
    path=render(tmp_path,ROWS+TOTAL)
    page=office.read_pptx(path)['slides'][0]
    assert visual_review.inspect(path)[0]['funnel_steps']==3
    for t in ['80%','1.0 gap','86%','69%','Weighted revenue sums to 3.9','4.0','Sales ledger','2026E','EUR millions']:
        assert t in page['text']
    assert not path.stat().st_mode & 0o077
    with pytest.raises(SystemExit):
        render(tmp_path,ROWS+TOTAL)


@pytest.mark.parametrize('body,target',[
    (ROWS.replace('Final','Open'),'5'),(ROWS.replace('2.3','4.1'),'4'),(ROWS,'0'),
    (ROWS.replace('7,','7.5,'),'5'),(ROWS.replace('4.0','NaN'),'3'),
    (ROWS+TOTAL.replace('10,','11,'),'5'),(ROWS+TOTAL.replace('4.0','5.0'),'4'),
    (ROWS+TOTAL+ROWS,'5'),(ROWS.replace('Open','O\x01pen'),'4')])
def test_invalid_fails_without_file(tmp_path,body,target):
    with pytest.raises(SystemExit):
        render(tmp_path,body,target)
    assert not (tmp_path/'book.pptx').exists()


@pytest.mark.parametrize("target,term",[('2.5','surplus'),('9.0','insufficient'),('3.9','on target')])
def test_target_cases(tmp_path,target,term):
    page=office.read_pptx(render(tmp_path,ROWS,target))['slides'][0]
    assert term in page['text']


@pytest.mark.parametrize('target,expected',[
    ('5.0','Earlier stages must supply 3.2 of 4.0 gross (80%)'),
    ('1.5','Later stages alone cover the target'),
    ('7.0','Even full conversion leaves 1.2 uncovered'),
])
def test_stage_scenario(tmp_path,target,expected):
    page=office.read_pptx(render(tmp_path,ROWS+TOTAL,target,'Diligence'))['slides'][0]
    assert expected in page['text']
    assert 'Weighted revenue sums to 3.9' in page['text']


@pytest.mark.parametrize('stage',['Open','Missing','Total'])
def test_unknown_or_empty_group(tmp_path,stage):
    with pytest.raises(SystemExit):
        render(tmp_path,ROWS,full_from=stage)
    assert not (tmp_path/'book.pptx').exists()
