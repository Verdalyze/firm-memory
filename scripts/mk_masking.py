"""MK: does erasing native text from mixed pages destroy chart discovery? (protocol docs/research/protocols/MK-masking.md)

  uv run --with pymupdf --with opencv-python-headless --with scikit-learn --with numpy \
      env PYTHONPATH=src python scripts/mk_masking.py select --corpus <checkout>/corpus
  ... mk_masking.py mask      # conditions (i)-(iv) for samples A and B
  ... mk_masking.py sheets    # contact sheets of G1 boxes on originals, for the chart-panel labels (labels.json)
  ... mk_masking.py score --corpus <checkout>/corpus

Outputs go to <workspace>/firm-memory-mk/. No model calls.
"""
import argparse
import json
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median

import cv2
import fitz
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "scripts")]
from firm_memory import style_extract as se  # noqa: E402
from scripts import atlas_pixels as ap  # noqa: E402
from scripts.visual_atlas import classify  # noqa: E402

OUT = ROOT.parents[0] / "firm-memory-mk"
SEED = 20261223
CHART_TAGS = {"bar chart", "line chart", "stacked bar chart", "clustered bar chart", "column chart", "waterfall chart"}
CONDS = ("i", "ii", "iii", "iv")
GREY = (191, 191, 191)
WIDTH = 1000


# ---------------------------------------------------------------- G3: atlas pixel classifier, retrained as in run()

def g3_models(corpus, exclude_ciks=frozenset()):
    npz = np.load(corpus / "research/atlas/pixel-features.npz")
    names, x = npz["paths"], npz["features"]
    issuers = {b["accession"]: b["cik"] for b in map(json.loads, (corpus / "edgar/manifest.jsonl").read_text().splitlines())}
    keep, y = [], []
    for i, n in enumerate(names):
        j = (corpus.parent / n).with_suffix(".json")
        if not j.exists() or issuers.get(Path(n).parts[-3]) in exclude_ciks:
            continue
        fs = classify(json.loads(j.read_text())["chart_types"])
        keep.append(i)
        y.append([f in fs for f in ap.FORMS])
    x, y = x[keep], np.array(y)
    return ap.model(x, y), ap.model(x[:, 64:], y), len(keep)


def g3_folds(corpus, full, smp, dirs, s, k=5):
    """Amendment 1: B pages are scored by a model that never saw their issuer (5 issuer folds); A by the full model."""
    if smp == "A":
        return [(full, dirs)]
    issuers = {r["accession"]: r["cik"] for r in map(json.loads, (corpus / "edgar/manifest.jsonl").read_text().splitlines())}
    cik = {d: issuers[Path(s["B"][int(d.name[1:])]).parts[1]] for d in dirs}
    groups = sorted(set(cik.values()))
    out = []
    for f in range(k):
        held = set(groups[f::k])
        ds = [d for d in dirs if cik[d] in held]
        if ds:
            out.append((g3_models(corpus, held), ds))
    return out


def g3_flags(models, imgs):
    both, shape = models[:2]
    x = np.stack([ap.features(cv2.imread(str(p))) for p in imgs])
    series = ap.scores(both, x)[:, 0]
    bars = ap.scores(shape, x[:, 64:])[:, 1]
    return [{"series": float(s), "bars": float(b), "flag_series": bool(s >= .5), "flag_bars": bool(b >= .7)}
            for s, b in zip(series, bars)]


# ---------------------------------------------------------------- selection

def render(pdf_page_doc, out, width=WIDTH):
    """pdftoppm render of a one-page PDF to `out` (PNG)."""
    subprocess.run(["pdftoppm", "-png", "-singlefile", "-scale-to-x", str(width), "-scale-to-y", "-1", str(pdf_page_doc),
                    str(out.with_suffix(""))], check=True, capture_output=True)


def one_page(doc, i, out):
    d = fitz.open()
    d.insert_pdf(doc, from_page=i, to_page=i)
    d.save(out)


def select(corpus):
    OUT.mkdir(exist_ok=True)
    rnd = random.Random(SEED)
    # B first: its issuers are held out of G3 training
    pages = []
    for j in sorted(corpus.glob("edgar/*/*/*.json")):
        try:
            d = json.loads(j.read_text())
        except ValueError:
            continue
        if isinstance(d, dict) and j.with_suffix(".jpg").exists() and \
                CHART_TAGS & {t.lower() for t in d.get("chart_types") or []}:
            pages.append(j.with_suffix(".jpg"))
    rnd.shuffle(pages)
    per, b = Counter(), []
    for p in pages:
        if per[p.parent] < 2:
            per[p.parent] += 1
            b.append(str(p.relative_to(corpus)))
        if len(b) == 40:  # 30 registered + 10 reserve for the >=20 chart-panel rule
            break
    issuers = {r["accession"]: r["cik"] for r in map(json.loads, (corpus / "edgar/manifest.jsonl").read_text().splitlines())}
    ciks = sorted({issuers[Path(p).parts[1]] for p in b})
    models = g3_models(corpus)  # amendment 1: A (decks) uses every tagged EDGAR page
    print("G3 trained on", models[2], "tagged pages")
    decks = sorted((corpus / "research/vintage-panel/raw").glob("*-deck-*.pdf"))
    rnd.shuffle(decks)
    tmp = OUT / "cand"
    tmp.mkdir(exist_ok=True)
    a, bank_n = [], Counter()
    for pdf in decks:
        bank = pdf.stem.split("-")[0]
        if bank_n[bank] >= 4:
            continue
        doc = fitz.open(pdf)
        cands = [i for i, pg in enumerate(doc) if
                 sum(len(bl.get("lines", [])) for bl in pg.get_text("dict")["blocks"]) >= 20 and len(pg.get_drawings()) >= 30]
        for i in cands:
            one_page(doc, i, tmp / "p.pdf")
            render(tmp / "p.pdf", tmp / "p.png")
            f = g3_flags(models, [tmp / "p.png"])[0]
            if f["flag_series"] or f["flag_bars"]:
                a.append({"pdf": str(pdf.relative_to(corpus)), "page": i + 1})
                bank_n[bank] += 1
                break
        if len(a) == 40:
            break
    (OUT / "sample.json").write_text(json.dumps({"A": a, "B": b, "b_ciks": ciks}, indent=1))
    print(len(a), "A pages;", len(b), "B pages")


# ---------------------------------------------------------------- conditions

def tess_words(img):
    out = subprocess.run(["tesseract", str(img), "-", "--psm", "11", "tsv"], capture_output=True, text=True).stdout
    boxes = []
    for ln in out.splitlines()[1:]:
        c = ln.split("\t")
        if len(c) == 12 and c[0] == "5" and c[11].strip():
            boxes.append(tuple(map(int, c[6:10])))  # left, top, width, height
    return boxes


def mask_a(corpus, rec, d):
    doc = fitz.open(corpus / rec["pdf"])
    one_page(doc, rec["page"] - 1, d / "i.pdf")
    render(d / "i.pdf", d / "i.png")
    src = fitz.open(d / "i.pdf")
    spans = [s["bbox"] for bl in src[0].get_text("dict")["blocks"] for ln in bl.get("lines", []) for s in ln["spans"]
             if s["text"].strip()]
    e = fitz.open(d / "i.pdf")
    pg = e[0]
    pg.add_redact_annot(pg.rect, fill=False)
    pg.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE, graphics=fitz.PDF_REDACT_LINE_ART_NONE,
                        text=fitz.PDF_REDACT_TEXT_REMOVE)
    e.save(d / "ii.pdf", garbage=3, deflate=True)
    render(d / "ii.pdf", d / "ii.png")
    g = fitz.open(d / "ii.pdf")
    for r in spans:
        g[0].draw_rect(fitz.Rect(r), color=None, fill=[c / 255 for c in GREY], overlay=True)
    g.save(d / "iii.pdf")
    render(d / "iii.pdf", d / "iii.png")
    m = fitz.open(d / "ii.pdf")[0]
    m.get_pixmap(matrix=fitz.Matrix(WIDTH / m.rect.width, WIDTH / m.rect.width)).save(d / "iv.png")
    # text boxes in pixels of the (i) render, for G0
    z = WIDTH / src[0].rect.width
    rot = src[0].rotation_matrix
    boxes = []
    for r in spans:
        q = fitz.Rect(r) * rot * z
        boxes.append((int(q.x0), int(q.y0), int(q.width) + 1, int(q.height) + 1))
    (d / "boxes.json").write_text(json.dumps(boxes))


def mask_b(corpus, rel, d):
    img = cv2.imread(str(corpus / rel))
    cv2.imwrite(str(d / "i.png"), img)
    boxes = [(x - 2, y - 2, w + 4, h + 4) for x, y, w, h in tess_words(d / "i.png")]
    H, W = img.shape[:2]
    er, gr = img.copy(), img.copy()
    for x, y, w, h in boxes:
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
        if x1 <= x0 or y1 <= y0:
            continue
        ring = np.concatenate([img[max(y0 - 1, 0), x0:x1], img[min(y1, H - 1), x0:x1],
                               img[y0:y1, max(x0 - 1, 0)], img[y0:y1, min(x1, W - 1)]])
        er[y0:y1, x0:x1] = np.median(ring, axis=0)
        gr[y0:y1, x0:x1] = GREY
    cv2.imwrite(str(d / "ii.png"), er)
    cv2.imwrite(str(d / "iii.png"), gr)
    small = cv2.resize(er, (int(W * .8), int(H * .8)), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 60])
    cv2.imwrite(str(d / "iv.png"), cv2.resize(cv2.imdecode(buf, 1), (W, H), interpolation=cv2.INTER_CUBIC))
    (d / "boxes.json").write_text(json.dumps(boxes))


def mask(corpus, n=30):
    """The first n selected pages of each sample (the rest is the registered reserve)."""
    s = json.loads((OUT / "sample.json").read_text())
    for k, rec in enumerate(s["A"][:n]):
        d = OUT / "A" / f"a{k:02d}"
        d.mkdir(parents=True, exist_ok=True)
        mask_a(corpus, rec, d)
    for k, rel in enumerate(s["B"][:n]):
        d = OUT / "B" / f"b{k:02d}"
        d.mkdir(parents=True, exist_ok=True)
        mask_b(corpus, rel, d)


# ---------------------------------------------------------------- G1 / G2 per image

def geom(path):
    p = se.Page(path)
    lay = se.measure_layout(p)
    slabs = se._slabs(p)
    return {"boxes": lay["boxes"], "slabs": [s for s in slabs if s["kind"] in ("rule", "bar")]}


def sheets():
    """Originals with their G1 boxes numbered, 6 per sheet, for labelling chart panels by eye."""
    for smp in ("A", "B"):
        dirs = sorted((OUT / smp).iterdir())
        with ProcessPoolExecutor(8) as ex:
            gs = list(ex.map(geom, [d / "i.png" for d in dirs]))
        cache = {}
        tiles = []
        for d, g in zip(dirs, gs):
            img = cv2.imread(str(d / "i.png"))
            H, W = img.shape[:2]
            big = [i for i, b in enumerate(g["boxes"]) if b["w"] * b["h"] >= .03]
            cache[d.name] = {"geom": g, "big": big}
            for i in big:
                b = g["boxes"][i]
                cv2.rectangle(img, (int(b["x"] * W), int(b["y"] * H)), (int((b["x"] + b["w"]) * W), int((b["y"] + b["h"]) * H)),
                              (0, 0, 255), 3)
                cv2.putText(img, str(i), (int(b["x"] * W) + 5, int(b["y"] * H) + 30), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 0, 255), 3)
            cv2.putText(img, d.name, (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (255, 0, 0), 3)
            tiles.append(cv2.resize(img, (800, int(800 * H / W))))
        (OUT / f"orig-geom-{smp}.json").write_text(json.dumps(cache))
        for k in range(0, len(tiles), 6):
            grp = tiles[k:k + 6]
            h = max(t.shape[0] for t in grp)
            grp = [cv2.copyMakeBorder(t, 0, h - t.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for t in grp]
            grp += [np.full_like(grp[0], 255)] * (6 - len(grp))
            cv2.imwrite(str(OUT / f"sheet-{smp}-{k // 6}.jpg"), np.vstack([np.hstack(grp[:3]), np.hstack(grp[3:])]))


# ---------------------------------------------------------------- scoring

def iou(a, b):
    x0, y0 = max(a["x"], b["x"]), max(a["y"], b["y"])
    x1, y1 = min(a["x"] + a["w"], b["x"] + b["w"]), min(a["y"] + a["h"], b["y"] + b["h"])
    inter = max(0, x1 - x0) * max(0, y1 - y0)
    return inter / (a["w"] * a["h"] + b["w"] * b["h"] - inter)


def slab_recall(orig, cond, kind):
    o = [s for s in orig if s["kind"] == kind]
    c = [s for s in cond if s["kind"] == kind]
    hit = sum(any(abs(s["y"] - t["y"]) <= .005 and min(s["x1"], t["x1"]) - max(s["x0"], t["x0"]) >= .5 * (s["x1"] - s["x0"])
                  for t in c) for s in o)
    return hit, len(o)


def ink(img):
    L = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(int)
    S = img.max(2).astype(int) - img.min(2)
    return (L < 180) | ((S > 80) & (L < 210))


def g0(d, cond):
    a, b = cv2.imread(str(d / "i.png")), cv2.imread(str(d / f"{cond}.png"))
    if b.shape != a.shape:
        b = cv2.resize(b, (a.shape[1], a.shape[0]))
    text = np.zeros(a.shape[:2], bool)
    for x, y, w, h in json.loads((d / "boxes.json").read_text()):
        text[max(y - 2, 0):y + h + 2, max(x - 2, 0):x + w + 2] = True
    base = ink(a) & ~text
    return float((base & ink(b)).sum() / max(base.sum(), 1))


TOK = re.compile(r"[a-z0-9]{2,}")


def ocr_tokens(paths, vision_bin):
    tess = {}
    for p in paths:
        tess[p] = Counter(TOK.findall(subprocess.run(["tesseract", p, "-", "--psm", "11"], capture_output=True,
                                                     text=True).stdout.lower()))
    out = subprocess.run([str(vision_bin)], input=json.dumps(paths), capture_output=True, text=True).stdout
    vis = {p: Counter(TOK.findall(t.lower())) for p, t in map(json.loads, out.splitlines())}
    return {p: tess[p] | vis.get(p, Counter()) for p in paths}, tess, vis


def recovered(orig, cond):
    both = orig & cond
    num = sum(v for k, v in both.items() if any(ch.isdigit() for ch in k))
    return sum(both.values()), num


def score(corpus):
    vision_bin = OUT / "atlas_ocr"
    if not vision_bin.exists():
        subprocess.run(["swiftc", "-O", str(ROOT / "scripts/atlas_ocr.swift"), "-o", str(vision_bin)], check=True)
    s = json.loads((OUT / "sample.json").read_text())
    labels = json.loads((OUT / "labels.json").read_text())  # {page dir: [chart box indices on the original]}
    full = g3_models(corpus)
    res = {}
    for smp in ("A", "B"):
        dirs = sorted((OUT / smp).iterdir())
        orig = json.loads((OUT / f"orig-geom-{smp}.json").read_text())
        jobs = [d / f"{c}.png" for d in dirs for c in CONDS[1:]]
        with ProcessPoolExecutor(8) as ex:
            gs = dict(zip(map(str, jobs), ex.map(geom, jobs)))
        flags = {}
        for models, ds in g3_folds(corpus, full, smp, dirs, s):
            imgs = [d / f"{c}.png" for d in ds for c in CONDS]
            flags.update(zip(map(str, imgs), g3_flags(models, imgs)))
        toks, tess, vis = ocr_tokens([str(d / f"{c}.png") for d in dirs for c in CONDS], vision_bin)
        rows = []
        for d in dirs:
            og = orig[d.name]["geom"]
            ot = toks[str(d / "i.png")]
            of = flags[str(d / "i.png")]
            row = {"page": d.name, "panels": len(labels.get(d.name, [])), "orig_tokens": sum(ot.values()),
                   "orig_num": sum(v for k, v in ot.items() if any(ch.isdigit() for ch in k)), "orig_flags": of}
            if smp == "A":
                row["orig_pdftext"] = len(subprocess.run(["pdftotext", str(d / "i.pdf"), "-"], capture_output=True,
                                                         text=True).stdout.split())
            for c in CONDS[1:]:
                g = gs[str(d / f"{c}.png")]
                ious = [max([iou(og["boxes"][i], b) for b in g["boxes"]] or [0]) for i in labels.get(d.name, [])]
                f = flags[str(d / f"{c}.png")]
                rec, num = recovered(ot, toks[str(d / f"{c}.png")])
                rv, nv = recovered(ot, vis.get(str(d / f"{c}.png"), Counter()))
                r = {"ious": ious, "rules": slab_recall(og["slabs"], g["slabs"], "rule"),
                     "bars": slab_recall(og["slabs"], g["slabs"], "bar"), "flags": f,
                     "agree": f["flag_series"] == of["flag_series"] and f["flag_bars"] == of["flag_bars"],
                     "g0": g0(d, c), "rec_tokens": rec, "rec_num": num, "rec_tokens_vision": rv, "rec_num_vision": nv}
                if smp == "A" and c in ("ii", "iii"):
                    r["pdftext"] = len(subprocess.run(["pdftotext", str(d / f"{c}.pdf"), "-"], capture_output=True,
                                                      text=True).stdout.split())
                row[c] = r
            rows.append(row)
        res[smp] = {"rows": rows, "summary": summarise(rows, smp)}
    (OUT / "results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v["summary"] for k, v in res.items()}, indent=1))


def summarise(rows, smp):
    out = {"pages": len(rows), "chart_panels": sum(r["panels"] for r in rows),
           "orig_tokens": sum(r["orig_tokens"] for r in rows), "orig_num": sum(r["orig_num"] for r in rows),
           "orig_flag_pages": sum(r["orig_flags"]["flag_series"] or r["orig_flags"]["flag_bars"] for r in rows)}
    for c in CONDS[1:]:
        rs = [r[c] for r in rows]
        ious = [v for r in rs for v in r["ious"]]
        rh, rn = map(sum, zip(*(r["rules"] for r in rs)))
        bh, bn = map(sum, zip(*(r["bars"] for r in rs)))
        pos = [(r, x) for r, x in zip(rows, rs)]
        keep_s = sum(x["flags"]["flag_series"] for r, x in pos if r["orig_flags"]["flag_series"])
        keep_b = sum(x["flags"]["flag_bars"] for r, x in pos if r["orig_flags"]["flag_bars"])
        out[c] = {"panel_recall_iou50": round(sum(v >= .5 for v in ious) / max(len(ious), 1), 3),
                  "panel_iou_median": round(median(ious), 3) if ious else None,
                  "rule_recall": round(rh / max(rn, 1), 3), "rules": rn, "bar_recall": round(bh / max(bn, 1), 3), "bars": bn,
                  "form_agreement": round(sum(x["agree"] for x in rs) / len(rs), 3),
                  "series_kept": f"{keep_s}/{sum(r['orig_flags']['flag_series'] for r in rows)}",
                  "bars_kept": f"{keep_b}/{sum(r['orig_flags']['flag_bars'] for r in rows)}",
                  "g0_median": round(median(x["g0"] for x in rs), 3),
                  "tokens_recovered": round(sum(x["rec_tokens"] for x in rs) / max(out["orig_tokens"], 1), 3),
                  "num_recovered": round(sum(x["rec_num"] for x in rs) / max(out["orig_num"], 1), 3),
                  "pages_with_num_leak": sum(x["rec_num"] > 0 for x in rs),
                  "pages_with_num_leak_vision": sum(x["rec_num_vision"] > 0 for x in rs)}
        if smp == "A" and c in ("ii", "iii"):
            out[c]["pdftext_pages_nonempty"] = sum(x["pdftext"] > 0 for x in rs)
            out[c]["pdftext_tokens"] = sum(x["pdftext"] for x in rs)
    return out


def inside(b, a):
    """Share of box b's area that lies inside box a."""
    x0, y0 = max(a["x"], b["x"]), max(a["y"], b["y"])
    x1, y1 = min(a["x"] + a["w"], b["x"] + b["w"]), min(a["y"] + a["h"], b["y"] + b["h"])
    return max(0, x1 - x0) * max(0, y1 - y0) / (b["w"] * b["h"])


def coverage(panel, boxes, W=200, H=200):
    """Share of the panel's area covered by condition boxes lying >=80% inside it (a split panel still counts)."""
    m = np.zeros((H, W), bool)
    for b in boxes:
        if inside(b, panel) >= .8:
            m[int(b["y"] * H):int((b["y"] + b["h"]) * H) + 1, int(b["x"] * W):int((b["x"] + b["w"]) * W) + 1] = True
    p = m[int(panel["y"] * H):int((panel["y"] + panel["h"]) * H) + 1, int(panel["x"] * W):int((panel["x"] + panel["w"]) * W) + 1]
    return float(p.mean()) if p.size else 0.0


def explore(corpus):
    """Exploratory (not registered): split-tolerant panel coverage, a renderer-only baseline for A (the original page
    rendered by MuPDF instead of Poppler), total ink kept, and the residual OCR tokens."""
    labels = json.loads((OUT / "labels.json").read_text())
    res = json.loads((OUT / "results.json").read_text())
    out = {}
    for smp in ("A", "B"):
        dirs = sorted((OUT / smp).iterdir())
        orig = json.loads((OUT / f"orig-geom-{smp}.json").read_text())
        if smp == "A":
            for d in dirs:
                m = fitz.open(d / "i.pdf")[0]
                m.get_pixmap(matrix=fitz.Matrix(WIDTH / m.rect.width, WIDTH / m.rect.width)).save(d / "i_mupdf.png")
        conds = CONDS[1:] + (("i_mupdf",) if smp == "A" else ())
        jobs = [d / f"{c}.png" for d in dirs for c in conds]
        with ProcessPoolExecutor(8) as ex:
            gs = dict(zip(map(str, jobs), ex.map(geom, jobs)))
        o = {}
        for c in conds:
            cov, nbox, rules, ink_kept = [], [], [0, 0], []
            for d in dirs:
                og, g = orig[d.name]["geom"], gs[str(d / f"{c}.png")]
                for i in labels.get(d.name, []):
                    cov.append(coverage(og["boxes"][i], g["boxes"]))
                    nbox.append(sum(inside(b, og["boxes"][i]) >= .8 for b in g["boxes"]))
                h, n = slab_recall(og["slabs"], g["slabs"], "rule")
                rules[0] += h
                rules[1] += n
                a, b = cv2.imread(str(d / "i.png")), cv2.imread(str(d / f"{c}.png"))
                b = cv2.resize(b, (a.shape[1], a.shape[0])) if b.shape != a.shape else b
                ink_kept.append(float((ink(a) & ink(b)).sum() / max(ink(a).sum(), 1)))
            o[c] = {"panel_coverage_median": round(median(cov), 3), "panels_covered_80": round(sum(v >= .8 for v in cov) / len(cov), 3),
                    "boxes_per_panel_median": median(nbox), "rule_recall": round(rules[0] / max(rules[1], 1), 3),
                    "all_ink_kept_median": round(median(ink_kept), 3)}
        rows = res[smp]["rows"]
        o["orig_boxes_per_panel"] = 1
        out[smp] = o
    # which original tokens survive in A (ii)
    vision_bin = OUT / "atlas_ocr"
    left = Counter()
    paths = [str(d / f"{c}.png") for d in sorted((OUT / "A").iterdir()) for c in ("i", "ii")]
    toks, _, _ = ocr_tokens(paths, vision_bin)
    for d in sorted((OUT / "A").iterdir()):
        left.update(toks[str(d / "i.png")] & toks[str(d / "ii.png")])
    out["A_residual_tokens_ii"] = dict(left.most_common())
    (OUT / "explore.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def _selftest():
    assert iou({"x": 0, "y": 0, "w": 1, "h": 1}, {"x": 0, "y": 0, "w": 1, "h": 1}) == 1
    assert abs(iou({"x": 0, "y": 0, "w": 2, "h": 1}, {"x": 1, "y": 0, "w": 2, "h": 1}) - 1 / 3) < 1e-9
    assert inside({"x": .1, "y": .1, "w": .1, "h": .1}, {"x": 0, "y": 0, "w": 1, "h": 1}) == 1
    assert abs(coverage({"x": 0, "y": 0, "w": .5, "h": .5}, [{"x": 0, "y": 0, "w": .25, "h": .5}]) - .5) < .05
    assert recovered(Counter({"12": 2, "ab": 1}), Counter({"12": 1, "zz": 3})) == (1, 1)
    assert slab_recall([{"kind": "rule", "y": .5, "x0": 0, "x1": 1}], [{"kind": "rule", "y": .503, "x0": .2, "x1": 1}],
                       "rule") == (1, 1)


if __name__ == "__main__":
    _selftest()
    a = argparse.ArgumentParser()
    a.add_argument("cmd", choices=["select", "mask", "sheets", "score", "explore"])
    a.add_argument("--corpus", type=Path)
    a.add_argument("-n", type=int, default=30)
    ns = a.parse_args()
    {"select": lambda: select(ns.corpus), "mask": lambda: mask(ns.corpus, ns.n), "sheets": sheets,
     "score": lambda: score(ns.corpus), "explore": lambda: explore(ns.corpus)}[ns.cmd]()
