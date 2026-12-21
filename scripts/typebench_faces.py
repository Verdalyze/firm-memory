"""Measure actual LibreOffice PDF faces against requested names and local FreeType advances."""
from pathlib import Path
from functools import lru_cache
import json
import re
import subprocess
import os

STUDIO = Path('corpus/research/studio')
FACES = ['Helvetica Neue','Helvetica','Arial','Arial Narrow','Calibri','Aptos','Aptos Display',
         'Avenir Next','Inter','Roboto','SF Pro Display','Segoe UI','Source Sans 3','Georgia',
         'Times New Roman','Cambria','Baskerville','Liberation Sans','Liberation Serif',
         'DejaVu Sans','DejaVu Serif','Noto Sans','Noto Serif','Rubik','Carlito','Caladea',
         'Linux Libertine G','Linux Biolinum G']


def family(name):
    return re.sub(r'^[A-Z]{6}\+', '', name)


def exact(request, faces):
    key = lambda s: s.replace(" ","").lower()
    allowed = {key(request)}
    if request in ('Linux Libertine G', 'Linux Biolinum G'):
        allowed.add(key(request)+'b')
    return bool(faces) and all(key(re.sub(r'-(Bold|Regular)$','', face)) in allowed for face in faces)


@lru_cache(None)
def installed(name, bold):
    from PIL import ImageFont
    # macOS fontconfig and LibreOffice have different search paths.
    cmd = ['fc-match', '-f', '%{file}|%{index}', name + (':bold' if bold else '')]
    filename, index = subprocess.check_output(cmd, text=True).split('|')
    for file, idx in [(filename, int(index))] + bundled():
        try:
            font = ImageFont.truetype(str(file), 100, index=idx)
        except OSError:
            continue
        face, style = font.getname()
        if face == name and style.lower() in (('bold',) if bold else ('regular','normal','roman','book')):
            return font


@lru_cache(None)
def bundled():
    return [(p,0) for p in Path('/Applications/LibreOffice.app/Contents/Resources/fonts/truetype').glob('*.ttf')]


def samples():
    from pptx import Presentation
    source = Presentation(STUDIO/'modern/Personalis.pptx').slides[0]
    shapes = {s.name:s for s in source.shapes if s.has_text_frame}
    for n in [1,2,19,138]:
        s = shapes[f'TextBox {n}']
        font = s.text_frame.paragraphs[0].font
        yield s.text, font.size.pt, font.bold, s.width/12700
    yield '$287.7   +27%   3.0×   2026E   ¹²³⁴⁵   naïve   –', 11.5, False, None


def build(folder, rows):
    from pptx import Presentation
    from pptx.util import Pt
    from pptx.enum.text import MSO_AUTO_SIZE
    d = Presentation()
    d.slide_width, d.slide_height = Pt(1200), Pt(450)
    for face in FACES:
        slide = d.slides.add_slide(d.slide_layouts[6])
        for i, (text, size, bold, _) in enumerate(rows):
            tf = slide.shapes.add_textbox(Pt(20),Pt(10+85*i),Pt(1160),Pt(65)).text_frame
            tf.auto_size = MSO_AUTO_SIZE.NONE
            tf.word_wrap = False
            p = tf.paragraphs[0]
            p.text = text
            p.font.name, p.font.size, p.font.bold = face, Pt(size), bold
    path = folder/'faces.pptx'
    d.save(path)
    subprocess.run(['soffice', '-env:UserInstallation='+(folder/f'office-{os.getpid()}').resolve().as_uri(),
                    '--headless','--convert-to','pdf','--outdir',str(folder),str(path)],check=True)
    return path.with_suffix('.pdf')


def measure(face, row, chars):
    text, size, bold, box = row
    faces = sorted({family(c['fontname']) for c in chars})
    rendered = ''.join(c['text'] for c in chars)
    visual = ''.join(c['text'] for c in sorted(chars,key=lambda c:c['x0']))
    width = max(c['x1'] for c in chars) - min(c['x0'] for c in chars)
    font = installed(face,bold)
    predicted = font.getlength(text) * size/100 if font else None
    return dict(fonts=faces, exact=exact(face,faces), chars=''.join(rendered.split()) == ''.join(text.split()),
                visual=''.join(visual.split()) == ''.join(text.split()), requested=size, actual=sorted({round(c['size'],3) for c in chars}),
                width=round(width,2), box=box, overflow=box is not None and width>box+.5,
                delta=round(100*(width/predicted-1),2) if predicted else None)


def main():
    import pdfplumber
    folder = STUDIO/'typebench/faces'
    folder.mkdir(parents=True,exist_ok=True)
    rows = list(samples())
    data = {}
    with pdfplumber.open(build(folder,rows)) as pdf:
        for face, page in zip(FACES, pdf.pages, strict=True):
            data[face] = result = [measure(face,row,[c for c in page.chars if int(c['top']//85)==i])
                                  for i,row in enumerate(rows)]
            print(face,sorted({f for r in result for f in r['fonts']}), [r['delta'] for r in result],
                  'stream drift', sum(not r['chars'] for r in result),'over',sum(r['overflow'] for r in result))
    (folder/'measured.json').write_text(json.dumps(data,indent=2))


if __name__ == '__main__':
    main()
