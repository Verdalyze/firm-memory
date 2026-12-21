"""Open-reference logo retrieval experiment. Run python -m scripts.markaudit."""
from hashlib import sha256
from io import BytesIO
import json

import numpy as np
from PIL import Image, ImageFilter, ImageOps
from pptx import Presentation
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from scripts.studio_finish import CASES, STUDIO, TRIALS, assets
from scripts.studio_modern_review import ROOT

OUT = STUDIO / 'markaudit'

# Visual review of the original packet crops against the local candidate set.
REVERT = {
    'Caris Life Sciences': 'Boxed horizontal mark became stacked.',
    'Abbott': 'New case, typeface and symbol color.',
}
CHECK = {
    'Danaher': 'Brighter gradient in the symbol.',
    'GRAIL': 'Check purple hue and stripe detail.',
    'GeneDx': 'Blue is lighter in the new artwork.',
    'Veracyte': 'Blue wing appears darker.',
    'Roche': 'Blue shifts in the word and outline.',
    'Guardant': 'Check stroke weight at final size.',
}


def read(blob):
    im = Image.open(BytesIO(blob)).convert('RGBA')
    white = Image.new('RGB', im.size, 'white')
    white.paste(im, mask=im.getchannel('A'))
    return white


def feature(im, color, radius):
    # White gutters and alpha differ between the local filing crops and the site artwork.
    ink = ImageOps.invert(im)
    box = ink.convert('L').point(lambda v: 255 if v > 65 else 0).getbbox()
    if not box:
        raise ValueError('Blank image')
    grid = ImageOps.pad(ink.crop(box), (96, 40), method=Image.Resampling.LANCZOS)
    if radius:
        grid = grid.filter(ImageFilter.GaussianBlur(radius))
    data = np.asarray(grid if color else grid.convert('L'), dtype=float).ravel()
    return data / np.linalg.norm(data)


def samples():
    marks = assets()
    for idx, src, _ in TRIALS:
        company, sub, page, folder, *_ = CASES[idx]
        rec = json.loads((STUDIO/sub/'packet.json').read_text())['pages'][page-1]
        image = ROOT / 'corpus/edgar' / folder / rec['image']
        if rec['number'] != page or sha256(image.read_bytes()).hexdigest() != rec['sha256']:
            raise ValueError(company)
        for shape in Presentation(STUDIO/(src+'.pptx')).slides[0].shapes:
            if shape.shape_type == 13 and shape.name in marks:
                old = read(shape.image.blob)
                new = read(marks[shape.name].read_bytes())
                if new.width >= 1.2 * old.width:
                    yield company, page, shape.name, old, new


def score(rows, color, radius=0):
    candidates = {name: feature(new, color, radius) for _, _, name, _, new in rows}
    results = []
    for company, page, name, old, new in rows:
        query = feature(old, color, radius)
        scores = {key: float(query @ vec) for key, vec in candidates.items()}
        match = scores.pop(name)
        other = max(scores, key=scores.get)
        results.append(dict(company=company, page=page, name=name, similarity=match,
                            closest_other=other, margin=match-scores[other],
                            crop_width=old.width, replacement_width=new.width))
    return results


def render(rows, scores):
    c = Canvas(str(OUT/'Review.pdf'), pagesize=(940, 760))
    navy, green, red = '#15334B', '#006D65', '#9D3417'

    def text(x, y, s, size=11, color=navy, bold=False):
        c.setFillColor(color)
        c.setFont('Helvetica-Bold' if bold else 'Helvetica', size)
        c.drawString(x, y, s)

    for i, (company, page, name, old, new) in enumerate(rows):
        r = i % 11
        if not r:
            text(30, 718, 'Historical logo review', 24)
            text(864, 718, f'{i//11+1} / 3', 12)
            text(30, 694, 'The two marks are enlarged to fit the same area. A high visual match can still hide a change of artwork.', 12)
            for x, title in zip([30, 210, 401, 590, 665], ['Company and image', 'Filing crop', 'Replacement', 'Match', 'Recommendation']):
                text(x, 664, title, 11, navy, True)
        y = 656 - r*54
        c.setStrokeColor('#BFCFD6')
        c.setLineWidth(.55)
        c.line(30, y, 910, y)
        text(30, y-23, name, 11, navy, True)
        text(30, y-39, f'{company}   /   {page}', 10)
        for x, im in [(210, old), (401, new)]:
            c.drawImage(ImageReader(im), x, y-47, 146, 40, preserveAspectRatio=True, anchor='w')
        text(590, y-30, f"{scores[i]['similarity']:.3f}")
        if name in REVERT or name in CHECK:
            text(665, y-23, 'Restore crop' if name in REVERT else 'Review', 11, red, True)
            text(665, y-39, REVERT.get(name) or CHECK[name], 10)
        else:
            text(665, y-30, 'Keep', 11, green, True)
        if r == 10:
            text(30, 34, 'Match is the cosine similarity of aligned RGB ink at 96 × 40 pixels. The recommendation uses visual review. Local research only.', 10)
            c.showPage()
    c.save()


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    rows = list(samples())
    if len(rows) != 33 or len({r[2] for r in rows}) != 32:
        raise ValueError('Review the candidate set again')
    for mode, color, radius in [('gray', False, 0), ('rgb', True, 0)] + [
            (f'blur{r}', True, r) for r in range(1, 5)]:
        scores = score(rows, color, radius)
        (OUT/(mode+'.json')).write_text(json.dumps(scores, indent=2))
        print(mode, sum(r['margin'] > 0 for r in scores), 'of', len(rows))
        for r in sorted(scores, key=lambda r: r['similarity'])[:9]:
            print(r['name'], round(r['similarity'],3), round(r['margin'],3), r['closest_other'])
    render(rows, score(rows, True))
