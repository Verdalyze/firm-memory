"""Offline, closed-set typeface recovery experiment. Run with PYTHONPATH=src."""
import csv
import xml.etree.ElementTree as ET
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pypdfium2 as pdf
from PIL import Image, ImageDraw, ImageFont

from firm_memory import render_pptx as r
from research_fonts import export

OUT = Path("corpus/research/face") / sys.argv[1]
FACES = ["Arial", "Arial Narrow", "Courier New", "Georgia", "Tahoma",
         "Times New Roman", "Trebuchet MS", "Verdana", "Comic Sans MS", "DIN Condensed"]
POSTSCRIPT = ["Arial-BoldMT", "ArialNarrow-Bold", "CourierNewPS-BoldMT", "Georgia-Bold",
              "Tahoma-Bold", "TimesNewRomanPS-BoldMT", "TrebuchetMS-Bold", "Verdana-Bold",
              "ComicSansMS-Bold", "DINCondensed-Bold"]
SIZES = [12, 16, 20, 28]
WORDS = ["Offer", "Valuation", "Multiples", "EBITDA", "2026E"]
TITLE = "Cash flow estimates exceed the share price"
FOLDER = Path("/System/Library/Fonts/Supplemental")
PAGES = [(face, size) for size in SIZES for face in FACES]


def specimen(sl, deck, page, h):
    face, pt = sl
    s = r._Slide(h)
    with patch.dict(r.THEME, font=face):
        for i, word in enumerate(WORDS+[TITLE]):
            r.text(s, f"Sample {i}", 25*r.PT, (25+i*85)*r.PT, 915*r.PT,
                   65*r.PT, [word], pt, "000000", bold=True)
    return (f'<p:sld {r.NS}><p:cSld><p:spTree><p:nvGrpSpPr>'
            '<p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'
            f'{"".join(s.parts)}</p:spTree></p:cSld></p:sld>')


def generate():
    OUT.mkdir(parents=True, exist_ok=False)
    with patch.object(r, "_slide_xml", specimen):
        r.render(dict(spec=1, deck={}, slides=PAGES), OUT / "default.pptx")
    shutil.copyfile(OUT / "default.pptx", OUT / "enabled.pptx")


def render():
    export(r._soffice(), OUT / "default.pptx")
    export(r._soffice(), OUT / "enabled.pptx", POSTSCRIPT)


if sys.argv[2] == "generate":
    generate()
elif sys.argv[2] == "render":
    render()


def features(image):
    ink = image.point(lambda x: 255 if x > 127 else 0)
    box = ink.getbbox()
    assert box
    crop = image.crop(box)
    shape = np.asarray(crop.resize((120, 32), Image.Resampling.LANCZOS), dtype=float)/255
    return shape, np.log(crop.width/crop.height)


def prototype(face, word):
    font = ImageFont.truetype(str(FOLDER / f"{face} Bold.ttf"), 80)
    image = Image.new("L", (800, 180))
    ImageDraw.Draw(image).text((15, 15), word, fill=255, font=font)
    return features(image)


def predict(image, scale, library):
    errors = []
    for i, candidates in enumerate(library):
        offset = (10+85*i)*scale
        pixels, ratio = features(image.crop((0, offset, 350*scale, offset+80*scale)))
        errors.append([np.abs(pixels-p).mean() + .25*abs(ratio-a) for p, a in candidates])
    votes = np.argmin(errors, axis=1)
    majority = Counter(votes).most_common(1)[0][0]
    return {"single": FACES[votes[0]], "majority": FACES[majority],
            "ensemble": FACES[np.argmin(np.mean(errors, axis=0))]}


def measure(scale, reduction=1):
    library = [[prototype(f, w) for f in FACES] for w in WORDS]
    titles = {}
    predictions = {}
    for mode in ["enabled", "default"]:
        file = OUT / f"{mode}.pdf"
        with pdf.PdfDocument(file) as doc:
            assert len(doc) == len(PAGES)
            for i, (face, pt) in enumerate(PAGES):
                image = doc[i].render(scale=scale).to_pil().convert("L").point(lambda x: 255-x)
                titles[mode, face, pt] = np.asarray(image)[435*scale:520*scale].copy()
                if reduction > 1:
                    reduced = (image.width//reduction, image.height//reduction)
                    image = image.resize(reduced, Image.Resampling.LANCZOS).resize(
                        image.size, Image.Resampling.BILINEAR)
                predictions[mode, face, pt] = predict(image, scale, library)
    data = []
    for face, pt in PAGES:
        target = titles["enabled", face, pt]
        choices = dict(default=face, arial="Arial", **predictions["enabled", face, pt],
                       fallback_only=predictions["default", face, pt]["ensemble"])
        for method, choice in choices.items():
            replay = titles["default" if method == "default" else "enabled", choice, pt]
            diff = target != replay
            data.append(dict(face=face, size=pt, method=method, prediction=choice,
                             correct=int(method != "default" and choice == face),
                             changed_pct=100*diff.mean(),
                             ink_diff_pct=100*diff.sum()/np.count_nonzero(target | replay)))
    with (OUT / f"results-{scale}x-{reduction}.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=data[0])
        writer.writeheader()
        writer.writerows(data)
    for method in choices:
        group = [x for x in data if x["method"] == method]
        print(scale, reduction, method, sum(x["correct"] for x in group),
              [sum(x["correct"] for x in group if x["size"] == pt) for pt in SIZES],
              *(round(np.mean([x[k] for x in group]), 3) for k in ("changed_pct", "ink_diff_pct")))


def verify_fonts():
    used = {}
    for mode in ["default", "enabled"]:
        root = ET.fromstring(subprocess.check_output(
            ["pdftohtml", "-xml", "-stdout", OUT / f"{mode}.pdf"]))
        families = {e.get("id"): e.get("family").split("+")[-1] for e in root.iter("fontspec")}
        used[mode] = []
        for page in root.iter("page"):
            found = {families[e.get("font")] for e in page.findall("text")}
            assert len(found) == 1
            used[mode].append(found.pop())
    with (OUT / "fonts.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["page", "family", "pt", "default", "enabled"])
        for i, (face, size) in enumerate(PAGES):
            default, enabled = used["default"][i], used["enabled"][i]
            writer.writerow([i+1, face, size, default, enabled])
            assert default != enabled and POSTSCRIPT[FACES.index(face)].startswith(enabled)


if sys.argv[2] == "measure":
    verify_fonts()
    for scale in [1, 2]:
        measure(scale)
    for reduction in [2, 3]:
        measure(1, reduction)
