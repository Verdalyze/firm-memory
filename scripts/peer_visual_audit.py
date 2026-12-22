"""Verify bar-value associations against visual readings of two public originals."""
import io
import re
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
from PIL import Image
from scipy.ndimage import binary_opening, find_objects, label

ROOT = Path('corpus/research/export-check')
# Independent visual transcriptions, in baseline and then horizontal order.
WILLIAM = ('g75849dsp129.jpg', [
    '22.4% 17.4% 17.3% 12.5% 12.0% 8.1% 6.7% 8.6%',
    '22.8% 17.6% 16.8% 12.7% 12.6% 7.5% 6.8% 9.4% 8.7%',
])
COOL = ('ny20057455x1_exc10img29.jpg', [
    '7.8x 9.0x 7.5x 8.2x 10.5x 9.2x 10.7x 10.3x',
    '0.51x 0.60x 0.91x 1.04x',
])


def panels(im):
    red, _, blue = np.asarray(im.convert('RGB'), dtype='int16').transpose(2, 0, 1)
    rows = [[], []]
    for mask in (red < 90, (red >= 90) & (red < 140) & (blue-red > 55)):
        seg = binary_opening(mask, structure=np.ones((8, 8)))
        for y, x in find_objects(label(seg)[0]):
            w, h = x.stop-x.start, y.stop-y.start
            if .035*im.width <= w < .16*im.width and h >= im.height*.032 and seg[y, x].mean() > .88:
                rows[int(y.stop > .6*im.height)].append(((x.start+x.stop)/2, y.start, w, h))
    return [np.array(sorted(row)).T for row in rows]


def words(pdf, im):
    data = subprocess.check_output(['pdftotext', '-bbox', pdf, '-'])
    page = ElementTree.fromstring(data).find('.//{*}page')
    sx, sy = im.width/float(page.get('width')), im.height/float(page.get('height'))
    for node in page.findall('.//{*}word'):
        if re.fullmatch(r'\d+\.\d+[%x]', node.text):
            x1, y1, x2, y2 = [float(node.get(k)) for k in ('xMin','yMin','xMax','yMax')]
            yield (x1+x2)/2*sx, (y1+y2)/2*sy, node.text


def audit(name):
    file, expected = COOL if name.startswith('cool') else WILLIAM
    source, = Path('corpus/edgar').glob('*/*/'+file)
    pdf = ROOT / (name+'.pdf')
    raster = subprocess.check_output(['pdftoppm', '-singlefile', '-scale-to', '1320', '-png', pdf])
    with Image.open(source) as original, Image.open(io.BytesIO(raster)) as export:
        values = list(words(pdf, export))
        for before, after, row in zip(panels(original), panels(export), expected, strict=True):
            centers, tops, widths, heights = after
            offsets = []
            for x, top, value, _ in zip(centers, tops, row.split(), before[0], strict=True):
                hit, = [p for p in values if abs(p[0]-x) < 8 and 0 < top-p[1] < 28]
                if hit[2] != value:
                    raise ValueError((name, hit, value))
                values.remove(hit)
                offsets.append(abs(x-hit[0]))
            scale = export.width/original.width
            numbers = np.array([float(s[:-1]) for s in row.split()])
            residual = abs(heights-numbers*max(heights)/max(numbers))
            print(name, len(centers), 'max label dx, x shift, width shift, height shift, scale error',
                  [round(float(x), 2) for x in (max(offsets), max(abs(centers-before[0]*scale)),
                   max(abs(widths-before[2]*scale)), max(abs(heights-before[3]*scale)), max(residual))])
        medians = [p[2] for p in sorted(values, key=lambda p: p[1])]
        if medians != ([] if name.startswith('cool') else ['12.5%', '12.7%']):
            raise ValueError(('unmatched values', medians))


if __name__ == '__main__':
    for name in sys.argv[1:] or ('william1', 'william2', 'william3', 'cool2'):
        audit(name)
