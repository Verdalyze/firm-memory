"""Controlled native table stress test. Run from repo root with PYTHONPATH=src."""
import ast
import copy
import csv
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np
import pypdfium2 as pdf
from firm_memory import render_pptx as r

OUT = Path("corpus/research/body") / sys.argv[1]
DEMO = Path("corpus/demos/codex-native-sample")
fixture = ast.parse(Path("tests/test_render_pptx.py").read_text())
example = ast.literal_eval(next(n.value for n in fixture.body if isinstance(n, ast.Assign)
                                and n.targets[0].id == "EXAMPLE"))
names = ["Aster", "Aster International Hospitality", "Aster International Hospitality Holdings",
         "Aster International Hospitality Holdings and North American Leisure Management Corporation"]
methods = ["patch", "shrink", "rebuild"]


def rows(slide):
    return slide["panels"][0]["rows"]


def grid(xml):
    table = ET.fromstring(xml).find(".//{*}graphicFrame")
    left = int(table.find(".//{*}off").get("x"))
    widths = [int(col.get("w")) for col in table.findall(".//{*}gridCol")]
    return np.cumsum([left, *widths])/r.PT


def cases(spec):
    slide = spec["slides"][-1]
    for j in (0, 2, 4):
        for name in names:
            updated = copy.deepcopy(slide)
            rows(updated)[j]["cells"][:2] = [name, "108.3x" if len(rows(slide)[j]["cells"]) == 2 else "108.3"]
            yield j, slide, updated


def generate(prefix, spec):
    original = []
    rebuilt = []
    for j, slide, updated in cases(spec):
        original.append(slide)
        rebuilt.append(updated)
    for method, slides in (("source", original), ("rebuild", rebuilt)):
        deck = dict(spec["deck"], firm="SYNTHETIC TEST", date="Invented names and values")
        r.render(dict(spec, deck=deck, slides=slides), OUT / f"{prefix}-{method}.pptx")
    with zipfile.ZipFile(OUT / f"{prefix}-source.pptx") as z:
        parts = {n: z.read(n) for n in z.namelist()}
    if prefix == "demo":
        with zipfile.ZipFile(DEMO / "soho-house-comparables.pptx") as z:
            assert np.array_equal(grid(z.read("ppt/slides/slide1.xml")), grid(parts["ppt/slides/slide1.xml"]))
    for method in methods[:2]:
        with zipfile.ZipFile(OUT / f"{prefix}-{method}.pptx", "w", zipfile.ZIP_DEFLATED) as z:
            output = parts.copy()
            for i, (j, source, target) in enumerate(cases(spec), 1):
                key = f"ppt/slides/slide{i}.xml"
                xml = parts[key].decode()
                widths = np.diff(grid(parts[key]))
                for c in range(2):
                    old = rows(source)[j]["cells"][c]
                    new = rows(target)[j]["cells"][c]
                    cell = next(b for b in re.findall(r"<a:tc>.*?</a:tc>", xml) if f"<a:t>{old}</a:t>" in b)
                    assert xml.count(cell) == 1
                    edit = cell.replace(f"<a:t>{old}</a:t>", f"<a:t>{new}</a:t>")
                    if method == "shrink":
                        pt = 9
                        while pt > 7 and r.text_w(new, pt) > widths[c]*r.PT - 2*r.CELL_MX:
                            pt -= .5
                        edit = edit.replace('sz="900"', f'sz="{int(100*pt)}"')
                    xml = xml.replace(cell, edit)
                output[key] = xml.encode()
            for name, data in output.items():
                z.writestr(name, data)


specs = {"demo": json.loads((DEMO / "slide.spec.json").read_text()), "fixture": example}
if sys.argv[2] == "generate":
    OUT.mkdir(parents=True, exist_ok=False)
    for key, spec in specs.items():
        generate(key, spec)
