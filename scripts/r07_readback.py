"""Read local R07 schedules using native cells, PDF positions and fixed-width OCR."""
import csv
import io
import json
import os
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile


ROOT = Path("corpus/research/seam")
CONTROL = ROOT / "second-output/Project-Seam-Revised"
STUDY = ROOT / "second/r07"
OUT = ROOT / "second/readback"


def cells(path, page, *, include_labels=False):
    with ZipFile(path.with_suffix(".pptx")) as z:
        tree = ET.fromstring(z.read(f"ppt/slides/slide{page}.xml"))
        size = ET.fromstring(z.read("ppt/presentation.xml")).find("{*}sldSz")
    w, h = int(size.get("cx")), int(size.get("cy"))
    for frame in tree.findall(".//{*}graphicFrame"):
        t = frame.find(".//{*}tbl")
        if t is None:
            continue
        offset = frame.find("{*}xfrm/{*}off")
        y = int(offset.get("y"))
        widths = [int(c.get("w")) for c in t.findall("{*}tblGrid/{*}gridCol")]
        for i, row in enumerate(t.findall("{*}tr")):
            height = int(row.get("h"))
            x = int(offset.get("x"))
            values = ["".join(t.text or "" for t in c.findall(".//{*}t")) for c in row.findall("{*}tc")]
            if not i:
                years = values
            for j, (v, width) in enumerate(zip(values, widths, strict=True)):
                if j or include_labels:
                    kind = "year" if not i else "missing" if v == "n/a" else "value"
                    if not j:
                        kind = "label"
                    yield (kind, values[0], years[j], v, (x/w, y/h, (x+width)/w, (y+height)/h))
                x += width
            y += height


def ledger(items):
    return Counter((r, y, v) for kind, r, y, v, _ in items if kind == "value")


def words(path, page, width):
    opts = ["-f", str(page), "-l", str(page)]
    if not width:
        xml = subprocess.check_output(["pdftotext", *opts, "-bbox", str(path.with_suffix(".pdf")), "-"])
        pg = ET.fromstring(xml).find(".//{*}page")
        for word in pg.findall(".//{*}word"):
            x, y = [(float(word.get(k+"Min")) + float(word.get(k+"Max"))) / (2*float(pg.get(d)))
                    for k, d in [("x", "width"), ("y", "height")]]
            yield x, y, word.text
        return
    stem = OUT / f"{path.stem}-{page}-{width}"
    subprocess.run(["pdftoppm", *opts, "-singlefile", "-scale-to", str(width), "-png",
                    str(path.with_suffix(".pdf")), str(stem)], check=True)
    png = stem.with_suffix(".png")
    from PIL import Image
    with Image.open(png) as image:
        w, h = image.size
    tsv = subprocess.check_output(["tesseract", str(png), "stdout", "-l", "eng", "--psm", "6", "tsv"],
                                  env=dict(os.environ, OMP_THREAD_LIMIT="1"), text=True)
    for r in csv.DictReader(io.StringIO(tsv), delimiter="\t", quoting=csv.QUOTE_NONE):
        if r["level"] == "5":
            yield ((int(r["left"])+int(r["width"])/2)/w, (int(r["top"])+int(r["height"])/2)/h, r["text"])


def read(job):
    path, page, width = job
    tokens = list(words(path, page, width))
    return assign(cells(path, page), tokens)


def assign(entries, tokens):
    results = []
    for kind, row, year, value, (a,b,c,d) in entries:
        seen = "".join(text for x,y,text in tokens if a <= x < c and b <= y < d)
        results.append([kind,row,year,value,seen])
    return results


def run(path=STUDY):
    OUT.mkdir(exist_ok=True)
    separate = [(CONTROL,24),(CONTROL,26)]
    arms = {"separate":separate, **{str(n):[(path,n)] for n in range(1,5)}}
    base = ledger(v for f,p in separate for v in cells(f,p))
    assert sum(base.values()) == 91
    jobs = [(f,p,w) for arm in arms.values() for f,p in arm for w in [0,960,1280,1920]]
    with ThreadPoolExecutor(5) as pool:
        data = dict(zip(jobs,pool.map(read,jobs)))
    report = {}
    for name, arm in arms.items():
        assert ledger(v for f,p in arm for v in cells(f,p)) == base
        report[name] = {}
        for w in [0,960,1280,1920]:
            rows = [r for f,p in arm for r in data[f,p,w]]
            counts = {k:sum(r[0]==k and r[3]==r[4] for r in rows) for k in ("value","year","missing")}
            print(name,w,counts)
            report[name][w] = rows
    (OUT / (path.stem+".json")).write_text(json.dumps(report,indent=1))


if __name__ == "__main__":
    run()


def check_transcription(path, page, prefix="blind"):
    """Exploratory comparison of one independent reader with the exact native cells."""
    expected = Counter((r, y, v) for kind,r,y,v,_ in cells(path, page) if kind != "year")
    actual = Counter()
    for header, *rows in json.loads((OUT / f"{prefix}{page}.json").read_text()):
        for label, *values in rows:
            for year, value in zip(header[1:], values, strict=True):
                actual[label, year, value] += 1
    return expected - actual, actual - expected
