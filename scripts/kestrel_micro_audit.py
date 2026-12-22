"""Exploratory local text geometry checks for the seven mapped interior exhibits.

Measures OCR token boxes, not actual font sizes, annotation quality or human
preference. JPEG compression, vocabulary, mixed axes and table gridlines can
alter detection. The lower band can include body text or miss long notes.
No recognized strings leave the worker. Requires Pillow, tesseract, pdftoppm.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import subprocess

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]/'corpus'
BRUCE = ROOT/'edgar/0001140361-25-035726/ny20055352x2_ex16-cii'
CHERRY = ROOT/'edgar/0001104659-26-120740/tm2628180d1_ex99-cvii'
PAIRS = [(2, BRUCE, 2), (10, BRUCE, 6), (13, CHERRY, 17), (16, BRUCE, 9),
         (17, BRUCE, 14), (19, CHERRY, 7), (20, BRUCE, 7)]


def ocr(image):
    buf = BytesIO()
    image.save(buf, format='PNG')
    data = subprocess.check_output(['tesseract', 'stdin', 'stdout', '--psm', '11', 'tsv'],
                                   input=buf.getvalue(), stderr=subprocess.DEVNULL)
    boxes = []
    for line in data.decode().splitlines()[1:]:
        fields = line.split('\t', 11)
        if len(fields) != 12 or not any(c.isalnum() for c in fields[-1]):
            continue
        x,y,w,h = map(int,fields[6:10])
        boxes.append(((x+w/2)/image.width,(y+h/2)/image.height,1200*h/image.width,float(fields[10]),
                      any(c.isdigit() for c in fields[-1])))
    return boxes


def measure(boxes, confidence):
    body = [h for _,y,h,c,_ in boxes if .23 <= y < .865 and c >= confidence]
    numbers = [h for _,y,h,c,num in boxes if .23 <= y < .865 and c >= confidence and num]
    lower = [h for _,y,h,c,_ in boxes if .865 <= y < .925 and c >= confidence]
    return dict(body_height=round(median(body),2) if body else None, body_tokens=len(body),
                numeric_height=round(median(numbers),2) if len(numbers) >= 10 else None,
                lower_tokens=len(lower), lower_height=round(median(lower),2) if lower else None)


def paired(job):
    (target, book, n), pdf = job
    pattern = f'*slide{n}.jpg' if book == BRUCE else f'*img{n:03d}.jpg'
    ref = Image.open(next(book.glob(pattern))).convert('L')
    raw = subprocess.check_output(['pdftoppm','-singlefile','-f',str(target),'-scale-to','1200','-png',pdf])
    candidate = Image.open(BytesIO(raw)).convert('L')
    # Match the effective source resolution before common OCR upsampling.
    size = (ref.width, round(candidate.height*ref.width/candidate.width))
    return [ocr(im.resize((2400,round(2400*im.height/im.width)), Image.Resampling.LANCZOS))
            for im in (ref, candidate.resize(size,Image.Resampling.LANCZOS))]


def main(pdf):
    control = Image.new('L',(2400,1854),255)
    draw = ImageDraw.Draw(control)
    for y in range(450,1700,35):
        draw.line((130,y,2270,y),fill=0,width=6)
    print('rule-only control',measure(ocr(control),45))
    with ThreadPoolExecutor(3) as pool:
        records = list(pool.map(paired,[(pair,pdf) for pair in PAIRS]))
    for threshold in (45,75):
        rows = {page:[measure(boxes,threshold) for boxes in record]
                for (page,_,_),record in zip(PAIRS,records)}
        print('confidence',threshold,json.dumps(rows))
        for key in rows[2][0]:
            pairs = [(r[key],c[key]) for r,c in rows.values() if None not in (r[key],c[key])]
            if pairs:
                print(key, 'bank, candidate medians',*[median(v) for v in zip(*pairs)],
                      'candidate higher', sum(c>r for r,c in pairs),'of',len(pairs))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf',type=Path,nargs='?',default=ROOT/'research/kestrel-v2/final/Kestrel-Board.pdf')
    main(parser.parse_args().pdf)
