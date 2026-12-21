import json
from hashlib import sha256

import pytest

from scripts.h25_preflight import verify


@pytest.fixture
def bundle(tmp_path):
    task = dict(id='one', accession='deal', slide='file.jpg', approved=True, rubric=['Basis?'])
    (tmp_path/'file.jpg').write_bytes(b'filed')
    entries = []
    for i, route in enumerate(['html', 'native'] * 2):
        run = f'run{i}'
        d = tmp_path/'bench'/'runs'/run
        d.mkdir(parents=True)
        meta = dict(run=run, route=route, model='generator')
        (d/'run.json').write_text(json.dumps(dict(meta, tasks=['one'])))
        row = dict(meta, task='one', accession='deal', missing=None)
        for ext, key in [('jpg', 'image_sha256'), ('html', 'html_sha256')]:
            data = (run+ext).encode()
            (d/f'one.{ext}').write_bytes(data)
            row[key] = sha256(data).hexdigest()
        entries.append(row)
    return tmp_path, entries, [task], 'generator'


def test_preflight_freezes_reference_and_prompt(bundle):
    first = verify(*bundle)
    assert first == verify(*bundle)
    (bundle[0]/'file.jpg').write_bytes(b'other')
    changed = verify(*bundle)
    assert first != changed
    bundle[2][0]['rubric'] = ['different']
    assert verify(*bundle) != changed


@pytest.mark.parametrize('fault', ['duplicate', 'omitted', 'swapped', 'stale', 'wrong model', 'wrong route', 'unapproved'])
def test_preflight_rejects_bad_inputs(bundle, fault):
    root, rows, tasks, _ = bundle
    if fault == 'duplicate':
        rows.append(rows[0])
    if fault == 'omitted':
        rows.pop()
    if fault == 'swapped':
        rows[0]['image_sha256'] = rows[1]['image_sha256']
    if fault == 'stale':
        rows[0].update(image_sha256=None, html_sha256=None, missing='failed')
    if fault == 'wrong model':
        rows[0]['model'] = 'wrong'
    if fault == 'wrong route':
        rows[0]['route'] = 'native'
    if fault == 'unapproved':
        tasks[0]['approved'] = False
    with pytest.raises(ValueError):
        verify(*bundle)


def test_missing_render_excludes_orphan_word_list(bundle):
    folder = bundle[0]/'bench/runs/run1'
    (folder/'one.jpg').rename(folder/'unavailable.export')
    bundle[1][1].update(image_sha256=None, html_sha256=None, missing='export failed')
    assert verify(*bundle)['jobs_per_pass'] == 21
