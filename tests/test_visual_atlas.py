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


def test_unlabelled_search_and_dedup(tmp_path):
    from scripts.visual_atlas import build
    p = tmp_path/'edgar'/'sample'/'ex'
    p.mkdir(parents=True)
    doc = dict(accession='sample',exhibit='ex.htm',images=['a.jpg','b.jpg','c.jpg','../escape.jpg'],
               cik='11',company='A',date='2026-10-01',url='https://invalid.test')
    (p.parent.parent/'manifest.jsonl').write_text(json.dumps(doc))
    for name in doc['images']:
        (p/name).write_bytes(b'repeat' if name in ('a.jpg','b.jpg') else b'other')
    (p/'b.json').write_text(json.dumps(dict(chart_types=['bar chart'],slide_type='forecast')))
    a=tmp_path/'research'/'atlas'
    a.mkdir(parents=True)
    (a/'text.json').write_text(json.dumps({'corpus/edgar/sample/ex/c.jpg':'DCF Analysis </script> Example'}))
    rows=index(tmp_path)
    assert len(rows)==2
    assert rows[0]['forms']==['Bars']
    assert rows[1]['subject']=='DCF'
    output=build(tmp_path).read_text()
    assert 'Analysis </script>' not in output
    assert 'invalid.test' not in output


def test_review_sets_do_not_repeat_paths():
    from scripts.business_examples import EXAMPLES as business
    from scripts.valuation_examples import EXAMPLES as valuation
    from scripts.investor_examples import EXAMPLES as investor
    from scripts.discovery_examples import EXAMPLES as discovery
    notes=business+valuation+investor+discovery
    assert len({n['image'] for n in notes})==len(notes)
    for note in notes:
        assert all(note[k] for k in ('image','form','question','reason','caution'))


def test_investor_collection_is_separate(tmp_path):
    (tmp_path/'edgar').mkdir()
    (tmp_path/'edgar'/'manifest.jsonl').write_text('')
    folder=tmp_path/'research'/'investor'
    folder.mkdir(parents=True)
    (folder/'1.jpg').write_bytes(b'page')
    item=dict(company='Example',date='2026',page=1,url='https://www.citigroup.com/example.pdf',
              image='1.jpg',text='Capital allocation strategy')
    (folder/'pages.json').write_text(json.dumps([item,item]))
    row,=index(tmp_path)
    assert row['collection']=='Investor days' and row['source']=='PDF'
    assert row['subject']=='Capital allocation' and row['estimated']


def test_numeric_variants_ignore_layout_and_page_number_only():
    from scripts.atlas_variants import amounts, materially_different
    one = amounts("Slide 24   $12.00   8.1x    7.3%    (3.5%)   4.5%  6.0x")
    two = amounts("Slide 12   $12.00   8.1x    7.3%    (3.5%)   4.5%  6.0x")
    assert not materially_different(one,two)
    assert not materially_different(one,amounts("12.00"))
    assert materially_different(one,amounts("$14.00  8.1x  8.3%  (3.5%)  5.5%  6.0x"))


def test_filing_party_cannot_be_its_own_peer(tmp_path):
    folder=tmp_path/'edgar'
    accession='0001193125-26-398221'
    books=[]
    for cik in ['1283718','1848763']:
        p=folder/accession/cik
        p.mkdir(parents=True)
        (p/'page.jpg').write_bytes(cik.encode())
        books.append(dict(company='Filer',cik=cik,date='2026',url='',accession=accession,
                          exhibit=cik+'.htm',images=['page.jpg']))
    (folder/'manifest.jsonl').write_text('\n'.join(map(json.dumps,books)))
    assert {x['cik'] for x in index(tmp_path)}=={'1848763'}


def test_comparison_pair_requires_unique_images_and_one_issuer():
    from scripts.atlas_cases import comparisons
    rows=[dict(image='x/a.jpg',cik='1'),dict(image='y/b.jpg',cik='1')]
    cases=[('a.jpg','b.jpg','What moved?','A rate')]
    assert comparisons(rows,cases)[0]['right']==1
    assert not comparisons(rows+rows,cases)
    rows[1]['cik']='2'
    assert not comparisons(rows,cases)


def test_unit_spacing_is_not_new_information():
    from scripts.atlas_variants import amounts
    assert amounts('4.6 %  9.6 x  $ 15.07  $ 13  22 %') == amounts('4.6% 9.6x $15.07 $13 22%')


def test_front_matter_filter_preserves_sparse_evidence():
    from scripts.visual_atlas import front_matter
    assert front_matter(dict(kind="section divider", body='Valuation analysis'))
    assert front_matter(dict(kind="", body="Our franchise"))
    assert front_matter(dict(kind="", body='Cautionary Note on Forward-Looking Statements '+('word '*100)))
    assert not front_matter(dict(kind="",body='Brief',forms=['Waterfall']))
    assert not front_matter(dict(kind="",body='Only one word',note={'form':'logo grid'}))
    assert not front_matter(dict(kind="",body='Category',table=True))


def test_independent_votes_allow_abstention():
    from scripts.atlas_consensus import vote
    assert vote(['A','B','X'])=='split'
    assert vote(['A','B','A'])=='A'
    assert vote(['T','X','X'])=='X'


def test_followup_blinding_keeps_initial_key_separate(tmp_path,monkeypatch):
    from scripts import atlas_evidence_test as study
    monkeypatch.setattr(study,'FOLDER',tmp_path)
    monkeypatch.setattr(study,'index',lambda _:[])
    monkeypatch.setattr(study,'comparisons',lambda _:[{'question':'q','answer':'anchor'}])
    arms=('repeat','footnotes','check')
    for arm in arms:
        (tmp_path/(arm+'.out')).write_text('1 '+arm+' answer')
    study.blind(arms,'followup-')
    key=json.loads((tmp_path/'followup-decode.json').read_text())
    data=json.loads((tmp_path/'followup-blind.json').read_text())
    assert data[0][3:]==[arm+' answer' for arm in key[0]]
    assert not (tmp_path/'decode.json').exists()
