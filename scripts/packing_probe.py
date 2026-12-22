"""Open-reference development replay. Hold each hand-written spec fixed across 8 arms."""
import json
from itertools import product
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET

import numpy as np
from PIL import Image
from reference_book import prepare
from space_probe import metrics
from swarm_d import RUNS, rc, rp

OUT = Path("corpus/research/packing")
PAGES = {"MS18-rationale": 18, "MS19": 19, "GS6": 6, "CITI14": 14}


def distances(file):
    with ZipFile(file) as z:
        x = ET.fromstring(z.read("ppt/slides/slide1.xml"))
        size = ET.fromstring(z.read("ppt/presentation.xml")).find("{*}sldSz")
    boxes = []
    for t in x.findall(".//{*}tbl"):
        widths = [int(c.get("w")) for c in t.findall("{*}tblGrid/{*}gridCol")]
        heights = [int(r.get("h")) for r in t.findall("{*}tr")][1:]
        if heights:
            boxes.append([round(sum(widths)/int(size.get("cx"))*100, 2),
                          round(float(np.median(heights))/int(size.get("cy"))*100, 2)])
    return boxes, "".join("".join((t.text or "") for t in x.findall(".//{*}t")).split())


def measure(path):
    with Image.open(path) as img:
        v = metrics(img)
    return [round(v[i], 3) for i in [1, 7, 5]]


def replay(name, page):
    image, build, bank = RUNS[name]
    path = rc.CORPUS / image
    packet = prepare(path.parent / "exhibit.htm", [page])
    assert packet["pages"][page-1]["image"] == path.name
    (OUT / f"{name}.json").write_text(json.dumps(packet))
    spec = {"spec": 2, "deck": rc.DECK, "slides": [build()]}
    row = {"original": measure(path)}
    base = None
    for width, tight, small in product((0, 1), repeat=3):
        arm = f"{width}{tight}{small}"
        st = rp.load_style(bank)
        if width:
            st["table"]["max_stretch"] = 1.1
        if tight:
            st["body"].update(justify=0, air=0)
        if small:
            st["body"]["size"] *= .85
        ppt = OUT / f"{name}-{arm}.pptx"
        try:
            size = rc.size_of(path)
            rp.render(spec, ppt, size, style=st)
            png = rp.to_png(ppt, OUT, width=size[0])[0]
            geometry, texts = distances(ppt)
            if arm == "000":
                base = texts
            row[arm] = dict(metrics=measure(png), boxes=geometry,
                            preserved=texts == base)
        except ValueError as exc:
            row[arm] = {"error": str(exc)}
    return row


def divider_probe():
    """Post-hoc same-book transfer. Keep the boundary aligned in both rows."""
    results = {}
    for name in ("MS18-rationale", "MS19"):
        image, build, bank = RUNS[name]
        real = rc.CORPUS / image
        base = distances(OUT / f"{name}-000.pptx")[1]
        results[name] = row = {}
        for pct in (23, 27, 31):
            sl = build()
            for i, panel in enumerate(sl["panels"]):
                panel["width"] = pct if i % 2 == 0 else 100-pct
            ppt = OUT / f"{name}-split{pct}.pptx"
            try:
                size = rc.size_of(real)
                rp.render({"spec": 2, "deck": rc.DECK, "slides": [sl]}, ppt, size, style=bank)
                png = rp.to_png(ppt, OUT, width=size[0])[0]
                row[pct] = dict(metrics=measure(png), boxes=distances(ppt)[0], preserved=distances(ppt)[1] == base)
            except ValueError as exc:
                row[pct] = {"error": str(exc)}
    (OUT/"divider.json").write_text(json.dumps(results, indent=2))
    print(results)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    result = {}
    for name, page in PAGES.items():
        result[name] = replay(name, page)
        print(name, result[name]["original"], flush=True)
        (OUT / "results.json").write_text(json.dumps(result, indent=2))
    divider_probe()
