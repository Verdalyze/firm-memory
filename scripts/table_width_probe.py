"""Exploratory numeric table spacing audit. Run from repo root with numpy and Pillow."""
import json
from pathlib import Path
from statistics import median
from xml.etree.ElementTree import fromstring
from zipfile import ZipFile

import numpy as np
from PIL import Image

# Manual annotations in a 486x340 contain-fit thumbnail, with origin at image top left.
# Filename, table edges, first and last sampled row centres, sampled rows, logical columns.
BANK = [
    ("g63318page100.jpg", 202, 416, 196, 211, 3, 4),
    ("tm2611660d2_ex99-cxiiiimg002.jpg", 18, 420, 148, 190, 5, 2),
    ("tm2630555d2_ex16-cxxviimg004.jpg", 32, 428, 168, 255, 7, 4),
    ("ny20080231x2_exc12-img07.jpg", 64, 386, 154, 209, 6, 3),
    ("ny20080231x2_exc12-img10.jpg", 50, 402, 72, 103, 5, 7),
    ("g10665dsp024.jpg", 18, 438, 134, 179, 9, 4),
    ("g123773g27q27.jpg", 16, 476, 81, 112, 5, 4),
    ("ea030984401_ex99-c2img4.jpg", 12, 428, 256, 295, 5, 21),
    ("ny20057455x1_exc3img02.jpg", 38, 422, 165, 260, 13, 11),
    ("tm2628180d1_ex99-ciiiimg006.jpg", 238, 440, 105, 230, 11, 3),
    ("g63318page082.jpg", 218, 410, 132, 152, 4, 2),
    ("g63318page085.jpg", 180, 414, 104, 264, 12, 5),
    ("tm2611054d2_ex99-c3img002.jpg", 24, 266, 72, 142, 10, 3),
    ("tm2534023d8_ex99-cviimg003.jpg", 32, 160, 98, 143, 6, 2),
    ("g847314g00g18.jpg", 30, 232, 130, 193, 5, 3),
    ("ny20069883x4_exc2img007.jpg", 12, 454, 248, 268, 3, 10),
]
SEAM = Path("corpus/research/seam")
EDGAR = Path("corpus/edgar")


def originals():
    manifest = [json.loads(line) for line in (EDGAR / "manifest.jsonl").read_text().splitlines()]
    for name, left, right, first, last, count, cols in BANK:
        source = next(r for r in manifest if name in r["images"])
        file = EDGAR / source["accession"] / Path(source["exhibit"]).stem / name
        with Image.open(file) as im:
            scale = min(486 / im.width, 340 / im.height)
            yield source["cik"], name, im.convert("L"), left / scale, right / scale, np.linspace(
                first / scale, last / scale, count), cols


def revised():
    with ZipFile(SEAM / "second-output/Project-Seam-Revised.pptx") as z:
        for p in [3, 13, 15, 17, 19, 21, 22, 23, 24, 26]:
            page = fromstring(z.read(f"ppt/slides/slide{p}.xml"))
            table, = [f for f in page.findall(".//{*}graphicFrame") if f.find(".//{*}tbl") is not None]
            start = table.find("{*}xfrm/{*}off")
            rows = table.findall(".//{*}tr")
            with Image.open(SEAM / f"second/final-{p:02}.png") as im:
                scale = im.width / 12192000
                left = int(start.get("x")) * scale
                right = left + int(table.find("{*}xfrm/{*}ext").get("cx")) * scale
                y = int(start.get("y")) * scale
                heights = np.array([int(r.get("h")) for r in rows]) * scale
                centers = y + heights.cumsum() - heights / 2
                yield "Seam", str(p), im.convert("L"), left, right, centers[2 if p == 19 else 1:], len(rows[0].findall("{*}tc"))


def measure(record, threshold=150):
    issuer, name, im, left, right, centers, cols = record
    pitch = np.median(np.diff(centers))
    gaps, fills, heights = [], [], []
    for y in centers:
        band = np.asarray(im.crop((left, y - .44*pitch, right, y + .44*pitch))) < threshold
        # Suppress horizontal rules and persistent vertical guides.
        band[band.mean(axis=1) > .65] = False
        band[:, band.mean(axis=0) > .85] = False
        active = np.flatnonzero(band.any(axis=0))
        if len(active) >= 2:
            gaps.append((np.diff(active).max()-1)/band.shape[1])
            fills.append(len(active)/band.shape[1])
            heights.append((band.mean(axis=1) > .018).sum() / pitch)
    return np.array([(right-left)/im.width, pitch/im.height, cols,
                     (right-left)/im.width/cols, median(gaps), median(fills), pitch/im.width, median(heights)]) * [100,100,1,100,100,100,100,100]


if __name__ == "__main__":
    print("name width% pitch%H columns mean-column% gap% occupancy% pitch%W vertical%")
    for group in (originals, revised):
        records = list(group())
        for row in records:
            print(row[1], measure(row).round(2))
        for t in (120, 150, 180):
            data = np.array([measure(row, t) for row in records])
            print(group.__name__, t, np.median(data, axis=0).round(2))
            if t == 150:
                print("3-5 columns", np.median(data[(data[:,2]>=3)&(data[:,2]<=5)], axis=0).round(2))
                print("issuers", len(set(r[0] for r in records)))
                print("widescreen", np.median(data[[r[2].width/r[2].height>1.6 for r in records]], axis=0).round(2))
