"""From repo root run python -m scripts.research_coverage. Tesseract is local."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import re
import subprocess

from scripts.reference_book import Exhibit, filing

ROOT = Path('corpus')
OUT = ROOT/'research/coverage'


def audit(path):
    try:
        pages = filing(path)
    except ValueError as error:
        return str(error).split('.')[0], []
    # The previous parser only accepted explicit frames. Check they still match.
    source = path.read_text()
    if 'slideTextFrame' in source:
        old = Exhibit(path.parent)
        old.feed(source)
        old.close()
        assert old.pages == pages
        return 'frame', pages
    return 'print', pages


def words(s):
    return set(re.findall(r'[a-z]{4,}|\d+\.\d+', s.lower()))


def ocr(task):
    dst = OUT / (task['id']+'.txt')
    if not dst.exists():
        data = subprocess.check_output(['tesseract', str(ROOT/task['slide']), 'stdout', '--psm', '11'],
                                       stderr=subprocess.DEVNULL)
        dst.write_bytes(data)
    return words(dst.read_text())


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    manifest = [json.loads(line) for line in (ROOT/'edgar/manifest.jsonl').read_text().splitlines()]
    paths = {ROOT/'edgar'/r['accession']/Path(r['exhibit']).stem/'exhibit.htm' for r in manifest}
    books = {p: audit(p) for p in sorted(paths) if p.exists()}
    print('manifest rows, unique, present', len(manifest), len(paths), len(books))
    print(Counter(status for status, _ in books.values()))
    for mode in ('frame', 'print'):
        print(mode, 'pages', sum(len(pp) for status, pp in books.values() if status == mode))
    for split in 'ra':
        tasks = [json.loads((ROOT/'bench/tasks'/(tid+'.json')).read_text())
                 for tid in (ROOT/'bench'/f'set-{split}.txt').read_text().splitlines()]
        counts = Counter()
        with ThreadPoolExecutor(3) as pool:
            for task, observed in zip(tasks, pool.map(ocr, tasks)):
                image = ROOT/task['slide']
                mode, pages = books[image.parent/'exhibit.htm']
                if not pages:
                    counts['blocked'] += 1
                    continue
                counts[mode] += 1
                scores = [len(words(p['text']) & observed) / max(1,len(observed)) for p in pages]
                i = next(j for j, p in enumerate(pages) if p['image'] == image.name)
                runner = max(scores[:i]+scores[i+1:], default=0)
                if scores[i] > runner:
                    counts['first'] += 1
                if scores[i] < .5 or scores[i] - runner < .10:
                    counts['inspect'] += 1
                    print('inspect',task['company'],i+1,round(scores[i],2),round(runner,2))
        print(split,counts)


if __name__ == '__main__':
    main()
