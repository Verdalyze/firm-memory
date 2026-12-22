"""Local exploratory extraction of directly labeled blue bars in public exhibits."""
import hashlib
import io
import os
import re
import subprocess
from itertools import groupby
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage

ROOT = Path('corpus/edgar')
COOL = ROOT / '0001140361-25-040576/ny20057455x1_exc8'
CITI = ROOT / '0001193125-26-362085/d75151dex9916cxxv/g75151ex16cxxvp18g1.jpg'
FILES = [*(COOL / f'ny20057455x1_exc10img{i}.jpg' for i in (28, 29, 30)), CITI]


def detect(im):
    red, green, blue = np.asarray(im.convert('RGB'), dtype=int).transpose(2, 0, 1)
    ink = (blue-red > 26) & (blue-green > 15)
    bars = []
    for shade in (red < 80, red >= 80):
        # Remove thin chart lines before joining bars split by a benchmark.
        mask = ndimage.binary_opening(ink & shade, structure=np.ones((5, 5)))
        mask = ndimage.binary_closing(mask, structure=np.ones((7, 1)))
        for y, x in ndimage.find_objects(ndimage.label(mask)[0]):
            if (.04*im.width <= x.stop-x.start <= .20*im.width
                    and y.stop-y.start >= .04*im.height and mask[y, x].mean() > .9):
                bars.append((x.start, y.start, x.stop, y.stop))
    return sorted(bars, key=lambda b: (round(b[3]/10), b[0]))


def ocr(crop):
    out = io.BytesIO()
    zoom = crop.convert('L').resize((crop.width*6, crop.height*6), Image.Resampling.LANCZOS)
    ImageOps.expand(zoom, border=20, fill='white').save(out, 'PNG')
    return subprocess.check_output(
        ['tesseract', 'stdin', 'stdout', '--psm', '7', '-c', 'tessedit_char_whitelist=0123456789.x'],
        input=out.getvalue(), stderr=subprocess.PIPE,
        env=dict(os.environ, OMP_THREAD_LIMIT='1')).decode().strip()


def read(im, bar):
    left, top, right, bottom = bar
    x = (left + right)//2
    r = round(.016*im.width)
    crop = im.crop((x-r, top-round(.02*im.width), x+r, top-1))
    raw = ocr(crop)
    if re.fullmatch(r'\d+\.\d+x', raw):
        return raw, raw
    # A floating label or superscript may fall outside the initial crop.
    tall = im.crop((x-r, top-round(.042*im.width), x+r, top-1))
    density = (np.asarray(tall.convert('L')) < 175).mean(axis=1)
    runs = ndimage.find_objects(ndimage.label((density > .09) & (density < .8))[0])
    if not runs:
        return raw, '?'
    y = max(runs, key=lambda pair: pair[0].stop-pair[0].start)[0]
    focus = tall.crop((0, y.start, tall.width, y.stop))
    candidates = {raw.rstrip('.'), ocr(focus), ocr(ImageOps.expand(focus, border=2, fill='white'))}
    valid = [s for s in candidates if re.fullmatch(r'\d+\.\d+x', s)]
    return raw, valid[0] if len(valid) == 1 else '?'


def suspect(bars, texts):
    if '?' in texts:
        return True
    h = np.array([b[3]-b[1] for b in bars])
    values = np.array([float(s[:-1]) for s in texts])
    if min(values) <= 0:
        return True
    return np.max(abs(h - np.median(h/values)*values)) > 4


def challenge(bars, texts):
    swaps = []
    for i in range(len(texts)-1):
        if texts[i] != texts[i+1]:
            swapped = list(texts)
            swapped[i:i+2] = texts[i:i+2][::-1]
            swaps.append(suspect(bars, swapped))
    return f'intact warning {suspect(bars, texts)}, swapped warnings {sum(swaps)}/{len(swaps)}'


def main():
    files = FILES + [COOL.parent / f'ny20057455x1_exc{i}/ny20057455x1_exc{i}img{p}.jpg'
                     for i, p in [(4, '32'), (2, '09')]]
    digest = hashlib.sha256(b''.join(hashlib.sha256(f.read_bytes()).digest() for f in files))
    if digest.hexdigest() != 'dca03e8db7b9da5a9857b5c43126e06219e0079334451ff9874186b8f23fd593':
        raise ValueError('Recheck input images')
    labels = []
    reference = []
    for path in files:
        with Image.open(path) as im:
            bars = detect(im)
            print(path.name, len(bars), 'bars')
            for panel, (_, group) in enumerate(groupby(bars, key=lambda b: round(b[3]/10))):
                row = list(group)
                raw, final = zip(*(read(im, b) for b in row))
                labels.extend(final)
                for b, a, v in zip(row, raw, final):
                    print(b, repr(a), '->', v)
                print(challenge(row, final))
                if path == FILES[1]:
                    reference.append((row, final))
                if path == files[4]:
                    current, values = reference[panel]
                    changes = []
                    for i, (a, b) in enumerate(zip(values, final, strict=True)):
                        if a != b:
                            stale = list(values)
                            stale[i] = b
                            changes.append(suspect(current, stale))
                    print('stale row warning', suspect(current, final),
                          'single substitutions', sum(changes), '/', len(changes))
    # Compare to a separate visual transcription only after extraction.
    digest = hashlib.sha256(' '.join(labels).encode())
    print('ordered values agree', digest.hexdigest() ==
          'fa2ecacddc7687f64a2782c996e8d3fbdda7188a84a3d07aa0a6523a964cbf12')


if __name__ == '__main__':
    main()
