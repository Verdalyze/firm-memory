"""Offline controlled title changes. Run from the repository root with PYTHONPATH=src."""
import ast
import csv
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
import pypdfium2 as pdf
from firm_memory import render_pptx as r

OUT = Path("corpus/research/pptx-fidelity") / sys.argv[1]
PALETTES = {
    "pine": ("173E37", "347662", "CAEDE2"),
    "wine": ("522335", "A95239", "F8E5D7"),
    "slate": ("242F39", "546D85", "D9E4E9"),
}
TITLES = {
    "short": "The $9 offer",
    "medium": "The $9 offer exceeds the top of the comparable companies range",
    "long": "The $9 offer exceeds the $7.23 high from comparable companies but sits below the $9.47 midpoint of discounted cash flow estimates",
}
fixture = ast.parse(Path("tests/test_render_pptx.py").read_text())
example = ast.literal_eval(next(n.value for n in fixture.body if isinstance(n, ast.Assign)
                                and n.targets[0].id == "EXAMPLE"))
mode = sys.argv[2].removeprefix("compact-")
if sys.argv[2].startswith("compact-"):
    TITLES["long"] = "The $9 offer tops the $7.23 comps high but trails the $9.47 DCF midpoint"
cases = [(sl, length, title) for sl in example["slides"] for length, title in TITLES.items()]


def parts(path):
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n) for n in z.namelist()}


def replace(data, old, new):
    before, after = [f"<a:t>{escape(t)}</a:t>".encode() for t in (old, new)]
    assert data.count(before) == 1
    return data.replace(before, after)


def generate():
    base = r.THEME.copy()
    OUT.mkdir(parents=True, exist_ok=True)
    assert not list(OUT.glob("*.pdf")), "Use a fresh directory"
    for height in (900, 1200):
        for palette, colors in PALETTES.items():
            prefix = OUT / f"{height}-{palette}"
            for method in ("source", "default", "aware"):
                r.THEME.update(base)
                if method != "default":
                    r.THEME.update(zip(("primary", "accent", "tint"), colors))
                slides = [sl if method == "source" else dict(sl, title=t) for sl, _, t in cases]
                r.render(dict(example, slides=slides), Path(f"{prefix}-{method}.pptx"), (1600, height))
            data = parts(f"{prefix}-source.pptx")
            for i, (sl, _, title) in enumerate(cases, 1):
                name = f"ppt/slides/slide{i}.xml"
                data[name] = replace(data[name], sl["title"], title)
            with zipfile.ZipFile(f"{prefix}-patch.pptx", "w", zipfile.ZIP_DEFLATED) as z:
                for name, blob in data.items():
                    z.writestr(name, blob)
    r.THEME.update(base)


def measure(path):
    tree = ET.fromstring(subprocess.check_output(["pdftotext", "-bbox", path, "-"]))
    pages = tree.findall(".//{*}page")
    assert len(pages) == len(cases)
    results = []
    with pdf.PdfDocument(path) as doc:
        for i, page in enumerate(pages):
            words = page.findall("{*}word")
            end = next(j for j, w in enumerate(words) if w.text == "Implied")
            subtitle = float(words[end].get("yMin"))
            title = words[:end]
            valid = all(0 <= float(w.get("xMin")) < float(w.get("xMax")) <= float(page.get("width"))
                        and 0 <= float(w.get("yMin")) < float(w.get("yMax")) <= subtitle for w in title)
            top = min(float(w.get("yMin")) for w in title)
            pixels = np.array(doc[i].render(scale=1).to_pil().convert("RGB"))
            results.append((" ".join(w.text for w in title), valid, top, pixels[len(pixels)//5:]))
    return results


def run():
    rows = []
    for path in sorted(OUT.glob("*-source.pdf")):
        prefix = path.stem.removesuffix("-source")
        source = measure(path)
        original = parts(path.with_suffix(".pptx"))
        for method in ("patch", "default", "aware"):
            stem = OUT / f"{prefix}-{method}"
            data = parts(stem.with_suffix(".pptx"))
            edits = measure(stem.with_suffix(".pdf"))
            for i, (sl, length, title) in enumerate(cases):
                text, valid, top, pixels = edits[i]
                before, ok, y0, base = source[i]
                assert ok and before == sl["title"]
                name = f"ppt/slides/slide{i+1}.xml"
                reversible = (data[name].count(f"<a:t>{title}</a:t>".encode()) == 1
                              and replace(data[name], title, before) == original[name]
                              and all(data.get(k) == v for k, v in original.items()
                                      if not re.fullmatch(r"ppt/slides/slide\d+.xml", k))
                              and data.keys() == original.keys())
                row = dict(deck=prefix, page=i+1, layout=sl["layout"], length=length,
                           method=method, complete=int(valid and text == title),
                           delta_top_pt=round(top-y0, 2),
                           changed_pct=round(100*np.any(pixels != base, axis=2).mean(), 4),
                           reversible=int(reversible))
                rows.append(row)
                if method == ("patch" if r.text_w(title, r.TITLE_PT, True) <= r.CW else "aware"):
                    rows.append(dict(row, method="guard"))
    assert len(rows) == 144
    with (OUT / "results.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    for length in TITLES:
        for method in ("patch", "default", "aware", "guard"):
            group = [x for x in rows if x["length"] == length and x["method"] == method]
            print(length, method, sum(x["complete"] for x in group),
                  sum(x["reversible"] for x in group),
                  np.mean([x["changed_pct"] for x in group]),
                  set(x["delta_top_pt"] for x in group))


if mode == "generate":
    generate()
elif mode == "measure":
    run()
elif mode == "compare":
    from PIL import Image, ImageDraw, ImageFont
    sheet = Image.new("RGB", (960, 4*205), "#e7e9ec")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=16)
    for i, (folder, method, label) in enumerate([
        (OUT, "source", "Original template"),
        (OUT, "patch", "Direct replacement moves the headline up 24 pt"),
        (OUT, "aware", "Rebuilding with the original palette moves the chart down"),
        (OUT.parent / sys.argv[3], "patch", "Shorter wording keeps all three figures and the original layout"),
    ]):
        with pdf.PdfDocument(folder / f"900-pine-{method}.pdf") as doc:
            header = doc[2].render(scale=1).to_pil().crop((0, 0, 960, 172))
            draw.text((20, 205*i+7), label, fill="#14252d", font=font)
            sheet.paste(header, (0, 205*i+33))
    sheet.save(OUT / "comparison.png")
else:
    raise ValueError("Use generate, measure, compact-generate, compact-measure or compare")
