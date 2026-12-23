"""Wave 3 N: before / after the house typefaces, on the swarm D / wave 2 H oracles and three wave 2 G specs.
No model calls. Before = the profile as committed before wave 3 N (Arial everywhere); after = the profile's `font`.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
        uv run python scripts/wave3_n_measure.py OUTDIR BEFORE_STYLES_DIR --corpus <checkout>/corpus

Per page: heading match (fidelity.heading_match), title ink width / height on the heading line (real, before, after),
the faces LibreOffice drew (pdffonts), text lines and their widths (pdftotext -bbox-layout), body and title sizes
the fitter settled on, and dark / gap. Style % comes separately from fidelity_validate.py folder on OUTDIR/<key>/.
"""
import copy
import json
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

import renderer_ceiling as rc
import swarm_d
import wave3_n_type as nt
from firm_memory import render_pptx as rp
from firm_memory.fidelity import heading, heading_match, measure
from _workspace import WORKSPACE

WAVE2G = Path(str(WORKSPACE) + "/firm-memory-wave2-g")
# wave 2 G banks whose face is not Arial: real family, substitute (None: the open face is the real one)
W2G = {"CV-FF": {"title": "Gill Sans MT", "body": "Gill Sans MT", "render_substitute": "Cabin", "width_scale": 1.03},
       "MQ-FF": {"title": "MCQ Global", "body": "MCQ Global", "render_substitute": "Lato"},
       "KR-PREC": {"title": "Nunito Sans", "body": "Nunito Sans"}}


def title_shape(img_path):
    """Ink width / ink height of the heading line (fidelity.heading's band), the run of ink around 30% of the width."""
    rows = nt.load(img_path)
    h, w = len(rows), len(rows[0])
    hd = heading(img_path)
    if hd["top"] is None:
        return None
    y0, y1 = int(hd["top"] * h), int((hd["top"] + hd["height"]) * h) + 1
    cols = [any(rows[y][x] < 160 for y in range(y0, y1)) for x in range(w)]
    gap_max, x = 2.5 * (y1 - y0), int(0.3 * w)
    while x < w and not cols[x]:
        x += 1
    a = b = x
    gap = 0
    while a > 0 and gap < gap_max:
        a -= 1
        gap = 0 if cols[a] else gap + 1
    gap = 0
    while b < w - 1 and gap < gap_max:
        b += 1
        gap = 0 if cols[b] else gap + 1
    xs = [i for i in range(a, b + 1) if cols[i]]
    return round((xs[-1] - xs[0] + 1) / (y1 - y0), 2) if xs else None


def pdf_report(pptx: Path, out: Path):
    pdf = rp.to_pdf(pptx, out)
    faces = subprocess.run(["pdffonts", str(pdf)], capture_output=True, text=True).stdout.splitlines()[2:]
    faces = sorted({ln.split()[0].split("+")[-1] for ln in faces if ln.strip()})
    bbox = subprocess.run(["pdftotext", "-bbox-layout", str(pdf), "-"], capture_output=True, text=True).stdout
    widths = [float(b) - float(a) for a, b in re.findall(r'<line xMin="([\d.]+)" yMin="[\d.]+" xMax="([\d.]+)"', bbox)]
    return {"faces": faces, "lines": len(widths),
            "line_w_pt": [round(statistics.quantiles(widths, n=4)[i], 1) for i in range(3)] if len(widths) > 3 else None}


def sizes(pptx: Path):
    with __import__("zipfile").ZipFile(pptx) as z:
        xml = z.read("ppt/slides/slide1.xml").decode()
    title = re.search(r'name="Title".*?</p:sp>', xml, re.S)
    t = sorted({int(v) / 100 for v in re.findall(r'sz="(\d+)"', title.group(0))}) if title else []
    body = [int(v) / 100 for v in re.findall(r'<a:rPr lang="en-US" sz="(\d+)"', xml.replace(title.group(0), "") if title
                                             else xml)]
    return {"title_pt": t, "body_pt_median": statistics.median(body) if body else None, "runs": len(body)}


def one(key, real, spec, size, style, out: Path, opts=()):
    out.mkdir(parents=True, exist_ok=True)
    pptx = out / f"{key}.pptx"
    err = None
    for o in ({}, *opts):
        try:
            rp.render(spec, pptx, size, style=style, **o)
            err = None
            break
        except ValueError as e:
            err = str(e)
    if err:
        return {"error": err}
    png = rp.to_png(pptx, out, width=size[0])[0]
    m = measure(png)
    return {"png": str(png), "dark": round(m["dark"], 3), "gap": round(m["gap"], 3),
            **{k: (round(v, 3) if isinstance(v, float) else v) for k, v in heading_match(real, png).items()},
            "title_w_h": title_shape(png), **sizes(pptx), **pdf_report(pptx, out / "pdf")}


def run(out: Path, before_dir: Path):
    res = {}
    for key, (page, build, slug) in swarm_d.RUNS.items():
        real = rc.CORPUS / page
        size = rc.size_of(real)
        spec = {"spec": 2, "deck": rc.DECK, "slides": [build()]}
        res[key] = {"real": {"title_w_h": title_shape(real)},
                    "before": one(key, real, spec, size, before_dir / f"{slug}.json", out / "before"),
                    "after": one(key, real, spec, size, slug, out / "after")}
        print(key, json.dumps({k: {a: v[a] for a in ("title_w_h", "height_ratio", "faces", "lines") if a in v}
                               for k, v in res[key].items()}), flush=True)
    for key, font in W2G.items():
        d = WAVE2G / key
        real = d / "real.jpg"
        size = rc.size_of(real)
        spec = json.loads((d / "spec.json").read_text())
        prof = json.loads((d / "profile.json").read_text())
        opts = ({"horizontal_bands": True}, {"column_fallback": True})
        res[key] = {"real": {"title_w_h": title_shape(real)},
                    "before": one(key, real, spec, size, prof, out / "before", opts),
                    "after": one(key, real, spec, size, dict(copy.deepcopy(prof), font=font), out / "after", opts)}
        print(key, json.dumps({k: {a: v.get(a) for a in ("title_w_h", "height_ratio", "faces", "lines", "error")}
                               for k, v in res[key].items()}), flush=True)
    return res


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--corpus" in args:
        i = args.index("--corpus")
        rc.CORPUS = Path(args[i + 1])
        del args[i:i + 2]
    out, before = Path(args[0]), Path(args[1])
    r = run(out, before)
    (out / "metrics.json").write_text(json.dumps(r, indent=1))
    for k in r:  # side-by-side copies for the eye: real | before | after
        for name in ("before", "after"):
            p = r[k][name].get("png")
            if p:
                shutil.copy(p, out / f"{k}-{name}.png")
