"""Flag sparse SEC transcription layers by comparing local OCR with the frozen packet.

No OCR content is merged into the reference. Only counts and page numbers leave this script.
"""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess


def tsv_words(text):
    rows = csv.DictReader(io.StringIO(text), delimiter="\t", quoting=csv.QUOTE_NONE)
    return ' '.join(r['text'] for r in rows if r['level']=='5' and float(r['conf'])>=65)


def coverage(source, ocr):
    def count(t):
        return len({s.replace(',', '') for s in re.findall(r'\d+(?:,\d{3})*(?:\.\d+)?', t)})
    original, recognized = count(source), count(ocr)
    status = ('insufficient_ocr' if recognized < 8 else
              'check_image' if 2*original < recognized else 'no_count_warning')
    return dict(status=status, source_distinct=original, ocr_distinct=recognized)


def scan(image):
    from PIL import Image
    with Image.open(io.BytesIO(image)) as im:
        data = io.BytesIO()
        im.convert("L").resize((round(1440*im.width/im.height),1440),
                               Image.Resampling.LANCZOS).save(data, "PNG")
    result = subprocess.run(["tesseract", "stdin", "stdout", "--psm", "11", "tsv"],
                            input=data.getvalue(), capture_output=True, check=True,
                            env=dict(os.environ, OMP_THREAD_LIMIT="1"), timeout=60)
    return tsv_words(result.stdout.decode())


def audit(folder, packet):
    for page in packet['pages']:
        if page['number'] not in packet['targets']:
            continue
        name = page['image']
        path = folder / name
        if name != Path(name).name or path.is_symlink() or not path.is_file():
            raise ValueError('Expected local page image')
        image = path.read_bytes()
        if hashlib.sha256(image).hexdigest() != page['sha256']:
            raise ValueError('Image changed since the packet was frozen')
        yield dict(page=page['number'], **coverage(page['text'], scan(image)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image_folder', type=Path)
    parser.add_argument('packet', type=Path)
    args = parser.parse_args()
    print(json.dumps(list(audit(args.image_folder, json.loads(args.packet.read_text()))), indent=2))
