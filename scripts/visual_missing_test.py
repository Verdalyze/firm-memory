from scripts.visual_missing import candidates


def test_exclusions():
    def select(tags, kind='company overview', body=''):
        return list(candidates(dict(tags=[tags], kind=kind, body=body, title='')))
    assert 'Flow' not in select('cash flow table')
    assert 'Flow' in select('process flow diagram')
    assert not select('logo axis','valuation analysis')
    assert 'Map' not in select('heatmap table')
    assert 'Ring' in select('donut chart')


def test_review_links_use_stable_ids(tmp_path):
    from scripts.visual_missing_review import build, PLAYBOOK
    ids = [item[0] for items in PLAYBOOK.values() for item in items]
    assert len(set(ids)) == len(ids) == 29
    build([], tmp_path)
    result = (tmp_path/'Worklist.html').read_text()
    assert result.count('Reference unavailable') == len(ids)
    assert '<img' not in result
