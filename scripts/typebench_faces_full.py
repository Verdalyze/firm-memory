"""Check type substitutions against all editable text boxes in the local editorial exhibit."""
from zipfile import ZipFile
import hashlib
import json
import os
import re
from collections import Counter
import subprocess

from scripts.typebench_faces import STUDIO, family

PAIRS = {'baseline':('Georgia','Arial'), 'tight':('Liberation Serif','Liberation Sans'),
         'editorial':('Noto Serif','Rubik'), 'sans':('Rubik','Rubik'),
         'noto':('Noto Serif','Noto Sans'), 'mixed':('Noto Serif','Liberation Sans')}


def audit(path):
    import pdfplumber
    from pptx import Presentation
    with pdfplumber.open(path.with_suffix('.pdf')) as pdf:
        page, = pdf.pages
        chars = [dict(c, text=t) for c in page.chars for t in c['text'] if t.strip()]
    overflow, vertical, spans, collisions, n = [], [], [], [], 0
    for shape in Presentation(path).slides[0].shapes:
        if not shape.has_text_frame or not shape.text:
            continue
        text = ''.join(shape.text.split())
        run = chars[n:n+len(text)]
        if ''.join(c['text'] for c in run) != text:
            raise ValueError("PDF text or order mismatch at "+shape.name)
        n += len(text)
        x = shape.left / 12700
        excess = max(x-min(c['x0'] for c in run),max(c['x1'] for c in run)-x-shape.width/12700)
        y = shape.top / 12700
        top, bottom = min(c['top'] for c in run), max(c['bottom'] for c in run)
        left, right = min(c['x0'] for c in run), max(c['x1'] for c in run)
        dy = max(y-top, bottom-y-shape.height/12700)
        if dy > .5:
            vertical.append((shape.name, round(dy,2)))
        for other, x1,y1,x2,y2 in spans:
            if min(x2,right)-max(x1,left) > .5 and min(y2,bottom)-max(y1,top) > .5:
                collisions.append((other,shape.name))
        spans.append((shape.name,left,top,right,bottom))
        if excess > .5:
            overflow.append((shape.name,round(excess,2)))
    if len(chars) != n:
        raise ValueError('Unexpected characters')
    return dict(fonts=sorted({family(c['fontname']) for c in chars}), characters=n, overflow=overflow, vertical=vertical, collisions=collisions)


def main():
    folder = STUDIO/'typebench/faces'
    folder.mkdir(exist_ok=True, parents=True)
    original = STUDIO/'modern/Personalis.pptx'
    paths = []
    with ZipFile(original) as src:
        for key,(title,body) in PAIRS.items():
            path = folder/(key+'.pptx')
            paths.append(path)
            with ZipFile(path,'w') as out:
                for name in src.namelist():
                    data = src.read(name)
                    if name == 'ppt/slides/slide1.xml':
                        (b, count), (t, titles) = Counter(re.findall(rb'typeface="[^"]+"', data)).most_common()
                        if titles != 1 or count < 50:
                            raise ValueError('Unexpected source font settings')
                        data = re.sub(rb'typeface="[^"]+"', lambda m: (f'typeface="{title if m[0]==t else body}"').encode(),data)
                    out.writestr(name,data)
    subprocess.run(['soffice','-env:UserInstallation='+(folder/f'office-{os.getpid()}').resolve().as_uri(),
                    '--headless','--convert-to','pdf','--outdir',str(folder),*paths],check=True)
    results = {'input_sha256':hashlib.sha256(original.read_bytes()).hexdigest()}
    for path in [*paths, original, original.with_name('Personalis-Alt.pptx')]:
        if not path.with_suffix('.pdf').exists():
            continue
        results[path.stem] = audit(path)
        print(path.stem,results[path.stem])
    (folder/'full.json').write_text(json.dumps(results,indent=2))


if __name__ == '__main__':
    main()
