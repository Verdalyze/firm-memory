from scripts.visual_atlas import index, classify, choose, RULES
import json


def test_visual_role_and_data_requirements():
    assert 'Quartile table' not in classify(['callout boxes', 'summary statistics table'])
    assert 'Quartile plot' in classify(['box-and-whisker plot'])
    assert 'Time series' not in classify(['median reference lines'])
    assert 'Range chart' in classify(['football field'])
    assert 'Process flow' not in classify(['CAGR arrow annotations'])
    assert 'Growth annotation' in classify(['CAGR arrow annotations'])
    assert 'Quartile plot' not in choose('Spread', {'low','high'})
    assert 'Quartile plot' in choose('Spread', {'q1','median','q3','whiskers'})
    assert 'Waterfall' not in choose('Change', {'start','end'})
    assert set(classify(['stacked bar chart'])) == {'Stacked bars'}
    assert all(r['needs'] and r['check'] for r in RULES.values())


def test_dedup_and_sources(tmp_path):
    p = tmp_path/'edgar'/'sample'/'ex'
    p.mkdir(parents=True)
    doc = dict(accession='sample',exhibit='ex.htm',images=['a.jpg','b.jpg'],cik='11',company='A &amp; B',
               date='2026-10-01',url='https://www.sec.gov/Archives/edgar/data/x/ex.htm')
    (p.parent.parent/'manifest.jsonl').write_text(json.dumps(doc)+'\n'+json.dumps(doc))
    for stem in ('a','b'):
        (p/(stem+'.jpg')).write_bytes(b'identical')
        (p/(stem+'.json')).write_text(json.dumps(dict(chart_types=['bar chart'],slide_type='company forecast',title='Revenue',bank='Bank')))
    rows=index(tmp_path)
    assert len(rows)==1
    assert rows[0]['company']=='A & B'
    assert rows[0]['page']==1
    assert rows[0]['forms']==['Bars']
    assert 'text' not in rows[0]


def test_sensitivity_labels_do_not_imply_a_grid():
    assert classify(['sensitivity table']) == ['Sensitivity analysis']
    assert classify(['tornado sensitivity chart']) == ['Tornado chart']
    assert classify(['heatmap']) == []


def test_local_output(tmp_path):
    from scripts.visual_atlas import build
    folder = tmp_path/'edgar'
    folder.mkdir()
    (folder/'manifest.jsonl').write_text('')
    assert '__DATA__' not in build(tmp_path).read_text()
