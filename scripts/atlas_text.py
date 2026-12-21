"""Local search text only. Always check the original exhibit before quoting a number.

Run python3 scripts/atlas_text.py for the HTML layer. For missing pages on macOS,
compile scripts/atlas_ocr.swift and supply the binary path with --vision.
"""
import argparse
import json
from pathlib import Path
import subprocess

if __package__:
    from .reference_book import filing
else:
    from reference_book import filing


def extract(root):
    paths, texts, seen = set(), {}, set()
    for line in (root/'manifest.jsonl').read_text().splitlines():
        row = json.loads(line)
        folder = root/row['accession']/Path(row['exhibit']).stem
        if not folder.resolve().is_relative_to(root.resolve()):
            continue
        for name in row['images']:
            path = folder/name
            if name == Path(name).name and path.is_file() and not path.is_symlink():
                paths.add(str(path))
        source = folder/'exhibit.htm'
        if source in seen or not source.is_file() or source.is_symlink():
            continue
        seen.add(source)
        try:
            pages = filing(source)
        except ValueError:
            continue
        for page in pages:
            key = str(folder/page['image'])
            if key in paths:
                texts[key] = page['text'].strip()
    return texts, sorted(paths - texts.keys())


def save(out, texts, sources):
    for name, data in [('sources', sources), ('text', texts)]:
        temp = out/(name+'.tmp')
        temp.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True))
        temp.replace(out/(name+'.json'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vision', type=Path)
    args = parser.parse_args()
    out = Path('corpus/research/atlas')
    out.mkdir(parents=True, exist_ok=True)
    texts, missing = extract(Path('corpus/edgar'))
    sources = dict.fromkeys(texts, 'html')
    print(len(texts), 'HTML,', len(missing), 'missing', flush=True)
    if args.vision and missing:
        process = subprocess.run([args.vision.resolve()], input=json.dumps(missing),
                                 stdout=subprocess.PIPE, text=True, check=True)
        for line in process.stdout.split('\n'):
            if line:
                key, text = json.loads(line)
                if text.strip():
                    texts[key] = text
                    sources[key] = 'vision'
    save(out, texts, sources)
    print(len(texts), 'searchable images')


if __name__ == '__main__':
    main()
