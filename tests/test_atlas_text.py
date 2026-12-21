import json
from scripts.atlas_text import extract


def test_discovery_uses_exact_book_paths_and_sends_only_uncovered_pages_to_ocr(tmp_path):
    rows = []
    for stem in ['one', 'two']:
        folder = tmp_path/'a'/stem
        folder.mkdir(parents=True)
        (folder/'page.jpg').write_bytes(b'slide')
        rows.append(json.dumps(dict(accession='a',exhibit=stem+'.htm',images=['page.jpg'])))
    (tmp_path/'manifest.jsonl').write_text('\n'.join(rows))
    (tmp_path/'a/one/exhibit.htm').write_text('<img src="page.jpg"><div class="slideTextFrame">Valuation &amp; Pricing</div>')
    texts, missing = extract(tmp_path)
    assert texts == {str(tmp_path/'a/one/page.jpg'): 'Valuation & Pricing'}
    assert missing == [str(tmp_path/'a/two/page.jpg')]


def test_local_binary_overlay_skips_blank_pages(tmp_path, monkeypatch):
    from scripts import atlas_text
    import sys

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, 'argv', ['atlas_text.py', '--vision', 'vision'])
    monkeypatch.setattr(atlas_text, 'extract', lambda _: ({'a': 'from filing'}, ['b', 'c']))

    def recognize(command, *, input, **kwargs):
        assert json.loads(input) == ['b', 'c']
        return atlas_text.subprocess.CompletedProcess(command, 0, '["b", "Price $20"]\n["c"," "]\n')

    monkeypatch.setattr(atlas_text.subprocess, 'run', recognize)
    atlas_text.main()
    out = tmp_path/'corpus/research/atlas'
    assert json.loads((out/'text.json').read_text()) == {'a': 'from filing', 'b': 'Price $20'}
    assert json.loads((out/'sources.json').read_text()) == {'a': 'html', 'b': 'vision'}
