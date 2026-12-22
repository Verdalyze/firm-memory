"""Check signed percentages and bar geometry on the public Moelis PTS grid."""
import io
import subprocess
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
from PIL import Image
from scipy.ndimage import binary_opening, find_objects, label

from logo_order_probe import classify, load

ROOT = Path('corpus/research/export-check')
SOURCE = Path('corpus/edgar/0001140361-26-045394/ny20083135x2_exc7/ny20083135x2_exc7img57.jpg')

# Visual reading in panel order. Herc and United change places in the lower row.
EXPECTED = [
    [-1.6, 3.7, 15.5, 6.0, 3.2],
    [2.7, 5.3, 10.7, 9.5, 4.5],
    [29.2, 21.8, 45.3, 42.1, 28.6],
    [5.2, 4.3, 17.2, 4.7, 3.1],
]


def panels(im):
    rows = [[], [], [], []]
    pixels = np.asarray(im.convert('RGB'), dtype='int16')
    for group, color in enumerate(((79, 167, 143), (90, 130, 171), (117, 122, 135))):
        ink = np.max(abs(pixels-color), axis=2) < 24
        mask = binary_opening(ink, structure=np.ones((4, 4)))
        for y, x in find_objects(label(mask)[0]):
            w = x.stop-x.start
            if not .036*im.width <= w <= .05*im.width or mask[y, x].mean() < .9:
                continue
            panel = int(x.start > im.width/2) + 2*int(y.start > im.height/2)
            rows[panel].append(((x.start+x.stop)/2, y.start, y.stop, w, group))
    for row in rows:
        row.sort()
        if [b[4] for b in row] != [0, 1, 2, 2, 2]:
            raise ValueError(('bar groups', row))
    return rows


def audit(pdf):
    data = subprocess.check_output(['pdftoppm', '-singlefile', '-scale-to', '1500', '-png', pdf])
    im = Image.open(io.BytesIO(data))
    original = Image.open(SOURCE)
    factor = im.width/original.width
    xml = subprocess.check_output(['pdftotext', '-bbox', pdf, '-'])
    page = ElementTree.fromstring(xml).find('.//{*}page')
    words = []
    for word in page.findall('.//{*}word'):
        if '%' in word.text:
            x, y = [size*(float(word.get(k+'Min'))+float(word.get(k+'Max')))/2/float(page.get(dim))
                    for k, size, dim in [('x', im.width, 'width'), ('y', im.height, 'height')]]
            words.append((x, y, word.text))
    errors = []
    reference = load('Penske')[0]
    for j, (before, after, values) in enumerate(zip(panels(original), panels(im), EXPECTED, strict=True)):
        base = np.median([b[2] for b in after])
        # Leave out the next header and the footer rule.
        limit = round(im.height*(.55 if j < 2 else .93))
        crops = [im.crop((round(x)-44, round(base)+5, round(x)+44, limit)) for x, *_ in after[1:]]
        order = classify(reference, crops)
        if order != ((1, 2, 3, 4) if j < 2 else (1, 3, 2, 4)):
            raise ValueError(('check logo order', j, order))
        for ref, (center, top, bottom, width, _), v in zip(before, after, values, strict=True):
            negative = top >= base-1
            if negative != (v < 0):
                raise ValueError(('bar sign', j, v))
            hit, = [p for p in words if abs(p[0]-center) < 6 and
                    (0 < p[1]-bottom < 30 if negative else 0 < top-p[1] < 30)]
            if hit[2] != (f'({-v:.1f}%)' if negative else f'{v:.1f}%'):
                raise ValueError(('label', j, v, hit))
            words.remove(hit)
            errors.append([center-hit[0], center-ref[0]*factor, top-ref[1]*factor,
                           bottom-ref[2]*factor, width-ref[3]*factor,
                           (bottom-top)-(ref[2]-ref[1])*factor])
        if j != 1:
            scale = max(b[2]-b[1] for b in after)/max(values)
        error = max(abs(bottom-top-scale*abs(v)) for (_, top, bottom, _, _), v in zip(after, values))
        print(pdf.name, j, order, 'baseline', base, 'px per point', round(scale, 3), 'max error', round(error, 2))
    if words:
        raise ValueError(('extra percentages', words))
    print('max label offset, center shift, top shift, bottom shift, width change, height change',
          np.max(np.abs(errors), axis=0).round(2))


if __name__ == '__main__':
    audit(ROOT/'pts2.pdf')
    if (ROOT/'pts3.pdf').is_file():
        audit(ROOT/'pts3.pdf')
