"""Recover reviewed logo regions from a local SEC reference page on macOS."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess


def regions(folder, page, marks, size):
    name = page['image']
    source = folder / name
    if name != Path(name).name or source.is_symlink() or sha256(source.read_bytes()).hexdigest() != page['sha256']:
        raise ValueError('Image does not match the approved reference')
    ids = set()
    result = []
    for mark in marks:
        key = mark['id']
        if not re.fullmatch('[a-z0-9_-]+', key) or key in ids or not mark['name'].strip():
            raise ValueError('Each mark needs a unique safe id and a company name')
        ids.add(key)
        x, y, right, bottom = mark['box']
        if not all(type(v) is int for v in mark['box']) or not (0 <= x < right <= size[0] and 0 <= y < bottom <= size[1]):
            raise ValueError('Logo outside source image')
        result.append(dict(mark, size=[right-x, bottom-y], image=key+'.png'))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ['packet', 'folder', 'mapping', 'output']:
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    mapping = json.loads(args.mapping.read_text())
    page = next(p for p in json.loads(args.packet.read_text())['pages'] if p['number'] == mapping['page'])
    source = args.folder / page['image']
    if source.is_symlink() or source.name != page['image']:
        raise ValueError('Expected a direct local image')
    info = subprocess.check_output(['/usr/bin/sips', '-g', 'pixelWidth', '-g', 'pixelHeight', str(source.resolve())], text=True)
    size = tuple(int(re.search(rf'pixel{axis}: (\d+)', info)[1]) for axis in ('Width','Height'))
    marks = regions(args.folder, page, mapping['marks'], size)
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    for mark in marks:
        w, h = mark['size']
        x, y = mark['box'][:2]
        subprocess.run(['/usr/bin/sips', '-c', str(h), str(w), '--cropOffset', str(y), str(x),
                        '-s', 'format', 'png', str(source.resolve()), '--out', str((args.output/mark['image']).resolve())],
                       check=True, stdout=subprocess.DEVNULL)
    (args.output/'index.json').write_text(json.dumps(dict(source=page['sha256'], marks=marks), indent=2))


if __name__ == '__main__':
    main()
