import pytest

from firm_memory import cli, visual_review, office

HEADER = 'stage,count,weighted_contract,gross_contract,weighted_revenue,gross_revenue\n'
ROWS = 'Open,7,4.0,8.0,2.3,4.0\nDiligence,2,1.0,1.5,0.8,1.0\nFinal,1,1.0,1.0,0.8,0.8\n'
TOTAL = 'Total,10,6.0,10.5,4.0,5.8\n'


def render(tmp_path,body,target='5.0'):
    CSV = tmp_path/'book.csv'
    CSV.write_text(HEADER+body)
    out=tmp_path/'book.pptx'
    cli.main(['pipeline',str(CSV),'--target',target,'--title','New business','--period','2026E',
              '--units','EUR millions','--source','Sales ledger 30 June','--out',str(out)])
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
