"""Offline validation of an input-only H25 manifest. No model calls or score access."""
import json
import sys
from hashlib import sha256
from pathlib import Path

from firm_memory import judge
from scripts.h25_chatgpt import IDS, MODEL, PACK, ROOT, tasks


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def verify(root, rows, selected, generator):
    by_id = {task['id']: task for task in selected}
    runs = list(dict.fromkeys(row['run'] for row in rows))
    if len(runs) != 4 or len(by_id) != len(selected) or not by_id or not all(t['approved'] for t in selected):
        raise ValueError('Expected four runs and distinct approved tasks')
    frozen = []
    for run, route in zip(runs, ['html', 'native'] * 2, strict=True):
        if not run or Path(run).name != run or run in ('.', '..'):
            raise ValueError('Expected a run ID')
        folder = root/'bench'/'runs'/run
        block = [r for r in rows if r['run'] == run]
        metadata = json.loads((folder/'run.json').read_text())
        expected = sorted(by_id)
        if sorted(row['task'] for row in block) != expected or sorted(metadata['tasks']) != expected:
            raise ValueError('Changed task set')
        present = {r['task'] for r in block if r['image_sha256']}
        if present != {p.stem for p in folder.glob('*.jpg')}:
            raise ValueError('Image inventory differs')
        for record in [metadata, *block]:
            if (record['model'], record['route'], record['run']) != (generator, route, run):
                raise ValueError('Changed generation condition')
        for row in block:
            tid = row['task']
            task = by_id[tid]
            if row['accession'] != task['accession']:
                raise ValueError('Changed accession')
            if tid not in present:
                if not row['missing'] or row['html_sha256'] is not None or row['image_sha256'] is not None:
                    raise ValueError('Invalid missing output')
                continue
            if row['missing'] is not None:
                raise ValueError('Conflicting failure record')
            for ext, key in [('jpg', 'image_sha256'), ('html', 'html_sha256')]:
                if sha256((folder/f'{tid}.{ext}').read_bytes()).hexdigest() != row[key]:
                    raise ValueError('Changed candidate')
            jobs = judge.jobs(task, folder)
            if len(jobs) != 7:
                raise ValueError('Incomplete jobs')
            for job in jobs:
                images = [(name, sha256(path.read_bytes()).hexdigest()) for name, path in job['images'].items()]
                frozen.append((run, tid, job['kind'], job['subject'], job['order'], digest(job['prompt']), images))
    references = [(t['id'], sha256((root/t['slide']).read_bytes()).hexdigest(), digest(t['rubric']))
                  for t in selected]
    return dict(judge=MODEL, jobs_per_pass=len(frozen), manifest=digest(rows),
                references=digest(references), jobs=digest(frozen))


if __name__ == '__main__':
    root, manifest = map(Path, sys.argv[1:3])
    ids = set(IDS.read_text().splitlines())
    selected = [t for t in tasks.load_tasks(Path('corpus')) if t['id'] in ids]
    fingerprint = sha256((MODEL + PACK.read_text() + json.dumps(selected)).encode()).hexdigest()
    if len(selected) != 35 or fingerprint != (ROOT/'inputs.sha256').read_text():
        raise ValueError('Historical task or pack drift')
    print(json.dumps(verify(root, json.loads(manifest.read_text()), selected, sys.argv[3]), indent=2))
