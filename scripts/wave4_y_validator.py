"""Wave 4 Y: is the strict validator measuring quality? (docs/research/protocols/Y-validator.md). No model calls.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave4_y_validator.py pix        # R-pix pixel rules
    ... render      # R-render: Q's 20 specs, every rule value (before / after)
    ... seeded      # wave 4 S clean + seeded pages and the known misses, render + pixel rules
    ... sweep       # wave 3 K's 478 frames: every candidate's rule values
    ... calibrate   # thresholds by the registered procedure -> calibration.json
    ... stats       # sweep stats under STRICT and the new calibration (+ distinct picks)
    ... admitted    # newly admitted sample: PNGs and a contact sheet
Outputs: <workspace>/firm-memory-wave4-y/
"""
import copy
import hashlib
import json
import math
import multiprocessing
import random
import re
import sys
from pathlib import Path

from firm_memory import compose as cp
from firm_memory import render_pptx as rp
from firm_memory import style_extract as se

ROOT = Path(__file__).resolve().parents[2]
REPO = Path(__file__).resolve().parents[1]
CORPUS = Path(str(Path(__file__).resolve().parents[2]) + "/Firm_Memory_Verdalyze/corpus")
OUT = ROOT / "firm-memory-wave4-y"
Q = ROOT / "firm-memory-wave4-q"
P = ROOT / "firm-memory-wave4-p"
TYPES = re.compile(r"dcf|discounted|comps|compar|precedent|football|valuation summary|wacc|premium|sensitiv|lbo|"
                   r"projection|sum[- ]of[- ]the[- ]parts|dividend discount")
SLIDE_PT = rp.W / rp.PT   # slide width in pt (13.33 in): the unit of every font size we render


# --- pixel analogues -------------------------------------------------------------------------------------------
def pixel_rules(path):
    """Pixel analogues of band, hole, ragged and type on one page image (registered definitions)."""
    p = se.Page(path)
    m = se.measure_page(p)
    lay = se.measure_layout(p, m)
    W, H = p.w, p.h
    top, bottom = lay["content"]
    xa, xb = int(0.015 * W), int(0.985 * W)
    run = best = 0
    y0, y1 = int(top * H), int(bottom * H)
    for y in range(y0, y1):
        run = 0 if any(p.ink[y][xa:xb]) else run + 1
        best = max(best, run)
    band = best / max(y1 - y0, 1)
    blocks = [("sp", b["kind"], b["x"] * W, b["y"] * H, b["w"] * W, b["h"] * H) for b in lay["boxes"]]
    hole = rag = None
    if blocks:
        bx0, bx1 = min(b[2] for b in blocks), max(b[2] + b[4] for b in blocks)
        hole = cp._hole(blocks, bx0, bx1)
        rag = 0.0
        for i, a in enumerate(blocks):
            for b in blocks[i + 1:]:
                if cp._beside(a, b) and abs((a[3] + a[5]) - (b[3] + b[5])) > 0.02 * H:
                    rag = max(rag, abs((a[3] + a[5]) - (b[3] + b[5])) / max(y1 - y0, 1))
    body = m.get("body")
    pt = body["cap"] * H / se.CAP * SLIDE_PT / W if body else None
    return {"band": round(band, 4), "hole": None if hole is None else round(hole, 4),
            "ragged": None if rag is None else round(rag, 4), "type_pt": None if pt is None else round(pt, 2),
            "boxes": len(blocks), "content": [round(top, 3), round(bottom, 3)]}


def _pix_job(path):
    try:
        return str(path), pixel_rules(path), None
    except Exception as e:  # an unreadable page is reported, not dropped silently
        return str(path), None, f"{type(e).__name__}: {e}"


def real_pages():
    out = []
    for js in sorted((CORPUS / "edgar").glob("*/*/*.json")):
        try:
            d = json.loads(js.read_text())
        except ValueError:
            continue
        if isinstance(d, dict) and TYPES.search((d.get("slide_type") or "").lower()) and js.with_suffix(".jpg").exists():
            acc = js.parts[-3]
            half = "cal" if int(hashlib.sha1(acc.encode()).hexdigest()[-1], 16) % 2 == 0 else "hold"
            out.append((js.with_suffix(".jpg"), acc, d.get("bank"), d.get("slide_type"), half))
    return out


def pix():
    OUT.mkdir(parents=True, exist_ok=True)
    pages = real_pages()
    meta = {str(p): (a, b, t, h) for p, a, b, t, h in pages}
    print(len(pages), "pages")
    with multiprocessing.Pool(4) as pool, open(OUT / "real-pix.jsonl", "w") as f:
        for path, r, err in pool.imap_unordered(_pix_job, [p for p, *_ in pages]):
            a, b, t, h = meta[path]
            f.write(json.dumps({"page": path, "accession": a, "bank": b, "type": t, "half": h, "rules": r, "error": err}) + "\n")


# --- rule values of a rendered slide ----------------------------------------------------------------------------
def values(m, slide, tables=True, top=None):
    """Compact rule values (registered measures) of a measured slide; `top` as compose.rule_values (wave 5 AD)."""
    v = cp.rule_values(m, slide, None, tables, top)
    if v["error"] is not None:
        return {"fit": v["error"][:120]}
    st = [(fw / nat, t) for fw, nat, t in v["stretch"] if nat]
    rows = {p.get("title"): len(p.get("rows", [])) for k in ("panels",) for p in slide.get(k, [])} if slide else {}
    for k in ("side", "below"):
        for p in ((slide or {}).get(k) or {}).get("panels", []):
            rows[p.get("title")] = len(p.get("rows", []))
    worst = max(st, default=(None, None))
    return {"fit": None, "hits": [h[0] for h in v["hits"]], "hit_names": [list(h) for h in v["hits"][:3]],
            "stretch": None if worst[0] is None else round(worst[0], 3), "stretch_rows": rows.get(worst[1]),
            "stretch_all": [[round(r, 3), rows.get(t)] for r, t in st],
            "min_pt": v["min_pt"], "overlap": bool(v["overlaps"]),
            "hole": None if v["hole"] is None else round(v["hole"], 4),
            "band": None if v["band"] is None else round(v["band"], 4),
            "ragged": None if v["ragged"] is None else round(v["ragged"], 4)}


def fails(v, lim):
    """Rules a value record breaks under a calibration dict (STRICT-style keys plus min_type, tables)."""
    if v.get("fit"):
        return ["fit"]
    out = []
    hits = [h for h in v["hits"] if lim.get("tables") or h != "table"]
    if hits:
        out.append("collision")
    if v["stretch"] is not None and any(r > lim["max_stretch"] for r, _ in v["stretch_all"]):
        out.append("stretched")
    if v["min_pt"] is not None and v["min_pt"] < lim.get("min_type", 7.0):
        out.append("type")
    if v["overlap"]:
        out.append("overlap")
    if v["hole"] is not None and v["hole"] > lim["max_hole"]:
        out.append("orphan whitespace")
    if v["band"] is not None and v["band"] > lim["max_band"]:
        out.append("orphan band")
    if v["ragged"] is not None and v["ragged"] > lim["max_ragged"]:
        out.append("ragged")
    return out


STRICT = dict(cp.STRICT, min_type=7.0, tables=False)


# --- R-render ----------------------------------------------------------------------------------------------------
def render():
    rows = []
    for d in sorted(Q.iterdir()):
        if not (d / "spec.json").exists():
            continue
        slide = json.loads((d / "spec.json").read_text())["slides"][0]
        r = {"key": d.name, "layout": slide.get("layout")}
        for mode in ("before", "after"):
            log = json.loads((d / f"{mode}.json").read_text()) if (d / f"{mode}.json").exists() else {}
            r[mode + "_scale"] = log.get("scale")
            if log.get("scale") and (d / f"{mode}.pptx").exists():
                r[mode] = values(cp.read(d / f"{mode}.pptx"), slide)
                r[mode + "_png"] = str(d / f"{mode}.png")
            else:
                r[mode] = {"fit": (log.get("errors") or ["no render"])[0][:120]}
        r["real"] = pixel_rules(d / "real.jpg")
        rows.append(r)
        print(r["key"], r["after_scale"], fails(r["after"], STRICT), flush=True)
    (OUT / "real-render.json").write_text(json.dumps(rows, indent=1))


# --- seeded pages -------------------------------------------------------------------------------------------------
def seeded():
    import wave4_s_board3 as s
    S = ROOT / "firm-memory-wave4-s"
    man = json.loads((S / "manifest.json").read_text())
    rows = []
    for pid, base, defect, sev, prm in s.pages():
        slide, *_ = s.base_spec(s.BASES[base])
        slide = copy.deepcopy(slide)
        if defect in s.SPEC_SEEDS:
            slide = s.SPEC_SEEDS[defect](slide, sev, prm)
        pptx = S / "png" / f"{pid}.pptx"
        rows.append({"page": pid, "base": base, "defect": defect or "clean", "severity": sev,
                     "render": values(cp.read(pptx), slide), "pixel": pixel_rules(man[pid]), "png": man[pid]})
        print(pid, fails(rows[-1]["render"], STRICT), flush=True)
    for key, pages in (("KR-COMPS2", ["page-p1"]), ("EV-PREM", ["page-p1"]), ("CV-PREC", ["page-p1", "page-p2"])):
        d = P / "grid" / key
        spec = json.loads((d / "spec.json").read_text())
        for i, pg in enumerate(pages):
            m = _read_n(d / "page.pptx", i + 1)
            sl = spec["slides"][i] if i < len(spec["slides"]) else spec["slides"][0]
            rows.append({"page": f"P-{key}-{pg}", "base": "P", "defect": "known", "severity": "known",
                         "render": values(m, sl), "pixel": pixel_rules(d / f"{pg}.png"), "png": str(d / f"{pg}.png")})
            print(rows[-1]["page"], fails(rows[-1]["render"], STRICT), flush=True)
    (OUT / "seeded.json").write_text(json.dumps(rows, indent=1))


def _read_n(pptx, n):
    """compose.read for slide n of a deck."""
    import zipfile
    with zipfile.ZipFile(pptx) as z:
        xml = z.read(f"ppt/slides/slide{n}.xml").decode()
        pres = z.read("ppt/presentation.xml").decode()
    W, H = map(int, re.search(r'sldSz cx="(\d+)" cy="(\d+)"', pres).groups())
    els = cp.elements(xml)
    body = [e for e in els if not cp._FURNITURE.match(e[1]) and e[1]]
    floor = [e[3] for e in els if e[1].startswith(("Notes", "Footer rule", "Page number"))]
    return {"W": W, "H": H, "body": body, "xml": xml, "floor": min(floor) if floor else H}


# --- the K sweep ----------------------------------------------------------------------------------------------------
def _frames():
    import wave3_k as k
    jobs = []
    for sid, fam, frames, sl in k.contents():
        for i, (st, z) in enumerate(frames):
            jobs.append((sid, fam, i, st, tuple(z), sl))
    return jobs


def _fid(job):
    sid, fam, i, st, z, sl = job
    name = st if isinstance(st, str) or st is None else "auto"
    return f"{sid}@{z[0]}_{name or 'default'}"


def _sweep_one(job):
    sid, fam, i, st, z, sl = job
    bank = st if isinstance(st, str) else None
    splits = cp.BANKS.get(bank, cp.BANKS[None])["splits"]
    seen, cands = set(), []
    for fi, (form, base) in enumerate([("as written", sl)] + cp.redrawn(sl)):
        for ci, (fam_, cand) in enumerate(cp.candidates(base, tuple(splits))):
            key = repr(cand)
            if key in seen:
                continue
            seen.add(key)
            v = values(cp.measure(cand, st, z), cand)
            cands.append({"form": form, "fi": fi, "ci": ci, "fam": fam_, **v})
    return {"frame": _fid(job), "content": sid, "family": fam, "i": i, "size": list(z), "cands": cands}


def sweep():
    jobs = _frames()
    print(len(jobs), "frames", flush=True)
    with multiprocessing.Pool(8) as pool, open(OUT / "sweep.jsonl", "w") as f:
        for n, r in enumerate(pool.imap_unordered(_sweep_one, jobs), 1):
            f.write(json.dumps(r) + "\n")
            f.flush()
            print(n, r["frame"], len(r["cands"]), flush=True)


# --- calibration (registered procedure) --------------------------------------------------------------------------
def _p95(xs):
    xs = sorted(xs)
    return xs[math.ceil(0.95 * len(xs)) - 1]


def _p5(xs):
    xs = sorted(xs)
    return xs[math.floor(0.05 * len(xs))]


def _pix_rows():
    return [json.loads(l) for l in (OUT / "real-pix.jsonl").read_text().splitlines()]


def calibrate():
    rows = [r for r in _pix_rows() if r["rules"]]
    cal = [r["rules"] for r in rows if r["half"] == "cal"]
    up = lambda x, q: math.ceil(round(x / q, 6)) * q
    col = lambda k: [r[k] for r in cal if r[k] is not None]
    rr = json.loads((OUT / "real-render.json").read_text())
    st = sorted((r["after"]["stretch"] for r in rr if not r["after"].get("fit") and r["after"]["stretch"] is not None),
                reverse=True)
    lim = {"max_band": round(up(_p95(col("band")), 0.01), 2),
           "max_hole": round(max(cp.STRICT["max_hole"], up(_p95(col("hole")), 0.01)), 2),
           "max_ragged": round(max(cp.STRICT["max_ragged"], up(_p95(col("ragged")), 0.01)), 2),
           "min_type": min(7.0, math.floor(_p5(col("type_pt")) * 2) / 2),
           "max_stretch": round(max(cp.STRICT["max_stretch"], up(st[1], 0.1)), 1) if len(st) >= 10 else 2.2,
           "tables": True}
    raw = {"band_p95": _p95(col("band")), "hole_p95": _p95(col("hole")), "ragged_p95": _p95(col("ragged")),
           "type_p5": _p5(col("type_pt")), "stretch_render_sorted": st, "n_cal": len(cal),
           "n_type": len(col("type_pt"))}
    print(json.dumps({"limits": lim, "raw": raw}, indent=1))
    (OUT / "calibration.json").write_text(json.dumps({"limits": lim, "raw": raw}, indent=1))
    return lim


def _limits(name):
    return STRICT if name == "strict" else dict(json.loads((OUT / "calibration.json").read_text())["limits"])


def pix_fails(r, lim):
    """Rules a real page's pixel analogues break."""
    out = []
    if r["band"] is not None and r["band"] > lim["max_band"]:
        out.append("orphan band")
    if r["hole"] is not None and r["hole"] > lim["max_hole"]:
        out.append("orphan whitespace")
    if r["ragged"] is not None and r["ragged"] > lim["max_ragged"]:
        out.append("ragged")
    if r["type_pt"] is not None and r["type_pt"] < lim.get("min_type", 7.0):
        out.append("type")
    return out


RULES = ["fit", "collision", "stretched", "type", "overlap", "orphan whitespace", "orphan band", "ragged"]


def false_rejects():
    """Per-rule firing rates on real pages under STRICT and the new calibration (report table)."""
    new = _limits("y1")
    rows = [r for r in _pix_rows() if r["rules"]]
    rr = json.loads((OUT / "real-render.json").read_text())
    out = {"pix_errors": sum(1 for r in _pix_rows() if not r["rules"])}
    for name, lim in (("strict", STRICT), ("y1", new)):
        for half in ("cal", "hold"):
            rs = [r["rules"] for r in rows if r["half"] == half]
            out[f"pix {half} {name}"] = {k: sum(k in pix_fails(r, lim) for r in rs) for k in
                                         ("orphan band", "orphan whitespace", "ragged", "type")} | {"n": len(rs),
                                         "any": sum(bool(pix_fails(r, lim)) for r in rs)}
        for mode in ("before", "after"):
            out[f"render {mode} {name}"] = {k: sum(k in fails(r[mode], lim) for r in rr) for k in RULES} | {
                "n": len(rr), "any": sum(bool(fails(r[mode], lim)) for r in rr)}
    sd = json.loads((OUT / "seeded.json").read_text())
    out["seeded"] = {r["page"]: {"strict": fails(r["render"], STRICT), "y1": fails(r["render"], new),
                                 "pix strict": pix_fails(r["pixel"], STRICT), "pix y1": pix_fails(r["pixel"], new)}
                     for r in sd}
    by_type = {}
    for r in rows:
        t = r["type"].lower()
        t = next((k for k in ("comps", "precedent", "football", "dcf", "wacc", "projection", "premium", "summary")
                  if k in t), "other")
        b = by_type.setdefault(t, {"n": 0, "strict": 0, "y1": 0})
        b["n"] += 1
        b["strict"] += bool(pix_fails(r["rules"], STRICT))
        b["y1"] += bool(pix_fails(r["rules"], new))
    out["pix by type"] = by_type
    (OUT / "false-rejects.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "seeded"}, indent=1))
    for k, v in out["seeded"].items():
        print(k, v)


# --- re-run of the sweep -------------------------------------------------------------------------------------------
def _sweep_rows():
    return [json.loads(l) for l in (OUT / "sweep.jsonl").read_text().splitlines()]


def _job_by_frame():
    return {_fid(j): j for j in _frames()}


def _distinct_job(a):
    job, name, lim = a
    sid, fam, i, st, z, sl = job
    kw = {k: lim[k] for k in ("max_hole", "max_band", "max_ragged", "max_stretch")}
    kw.update({k: lim[k] for k in ("min_type", "tables") if k in lim})
    r = cp.distinct(sl, style=st, size=z, k=4, limits=kw)
    return _fid(job), name, len(r["picked"]), [{"slide": p["slide"], "score": p["score"], "form": p["form"],
                                                "opts": p["opts"]} for p in r["picked"]]


def stats():
    new = _limits("y1")
    rows = _sweep_rows()
    out, first = {}, {}
    for name, lim in (("strict", STRICT), ("y1", new)):
        valid = {r["frame"]: sum(not fails(c, lim) for c in r["cands"]) for r in rows}
        out[name] = {"frames": len(rows), ">=1 valid": sum(v >= 1 for v in valid.values()),
                     ">=2 valid": sum(v >= 2 for v in valid.values()), "zero valid": sum(v == 0 for v in valid.values()),
                     "candidates": sum(len(r["cands"]) for r in rows), "valid candidates": sum(valid.values())}
        rej = {}
        for r in rows:
            for c in r["cands"]:
                for k in fails(c, lim)[:1]:   # the first rule score would name
                    rej[k] = rej.get(k, 0) + 1
        out[name]["rejections (first rule)"] = rej
        first[name] = valid
    zero = [f for f, v in first["strict"].items() if v == 0]
    gained = [f for f in zero if first["y1"][f] > 0]
    lost = [f for f, v in first["strict"].items() if v > 0 and first["y1"][f] == 0]
    # why each gained frame was zero under STRICT: rules that blocked its candidates now valid under y1
    why = {}
    by = {r["frame"]: r for r in rows}
    for f in gained:
        blocked = set()
        for c in by[f]["cands"]:
            if not fails(c, new):
                blocked |= set(fails(c, STRICT))
        for k in blocked:
            why[k] = why.get(k, 0) + 1
    out["zero under strict"] = len(zero)
    out["false rejects (zero strict, >=1 y1)"] = len(gained)
    out["rules that blocked them (frames)"] = why
    out["lost (>=1 strict, zero y1)"] = len(lost)
    out["gained frames"] = gained
    out["lost frames"] = lost
    # clearly different picks with each calibration, on frames with >= 2 valid candidates under it
    jobs = _job_by_frame()
    todo = [(jobs[f], name, STRICT if name == "strict" else new) for name in ("strict", "y1")
            for f, v in first[name].items() if v >= 2]
    picks = {}
    with multiprocessing.Pool(8) as pool:
        for f, name, n, ps in pool.imap_unordered(_distinct_job, todo):
            picks.setdefault(name, {})[f] = {"n": n, "picks": ps}
    for name in ("strict", "y1"):
        p = picks.get(name, {})
        out[name][">=2 clearly different"] = sum(v["n"] >= 2 for v in p.values())
        out[name][">=3 clearly different"] = sum(v["n"] >= 3 for v in p.values())
    (OUT / "stats.json").write_text(json.dumps(out, indent=1))
    (OUT / "picks.json").write_text(json.dumps(picks))
    print(json.dumps({k: v for k, v in out.items() if "frames" not in k or "rules" in k}, indent=1))


# --- eye check of newly admitted pages ----------------------------------------------------------------------------
DECK = {"company": "", "firm": "Kestrel Lane Advisory", "date": "", "status": ""}


def _admit_job(a):
    job, lim, d = a
    sid, fam, i, st, z, sl = job
    kw = {k: lim[k] for k in ("max_hole", "max_band", "max_ragged", "max_stretch", "min_type", "tables")}
    best = cp.distinct(sl, style=st, size=z, k=1, limits=kw)["picked"][0]
    fid = _fid(job).replace(":", "-")
    pptx = Path(d) / f"{fid}.pptx"
    rp.render({"spec": 2, "deck": DECK, "slides": [best["slide"]]}, pptx, z, style=st, **best["opts"])
    png = rp.to_png(pptx, d, width=1600)[0]
    v = values(cp.read(pptx), best["slide"])
    return _fid(job), str(png), fails(v, STRICT), v


def sheet(pngs, labels, out, cols=3, w=760):
    from PIL import Image, ImageDraw, ImageFont
    ims = [Image.open(p).convert("RGB") for p in pngs]
    ims = [im.resize((w, round(im.height * w / im.width))) for im in ims]
    h = max(im.height for im in ims) + 28
    rows = math.ceil(len(ims) / cols)
    S = Image.new("RGB", (cols * (w + 12), rows * h), "white")
    dr = ImageDraw.Draw(S)
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 16)
    for i, (im, lab) in enumerate(zip(ims, labels)):
        x, y = (i % cols) * (w + 12), (i // cols) * h
        dr.text((x + 4, y + 4), lab[:95], fill="black", font=font)
        S.paste(im, (x, y + 26))
        dr.rectangle([x, y + 26, x + w - 1, y + 26 + im.height - 1], outline="#999999")
    S.save(out)


def admitted(n="12"):
    st = json.loads((OUT / "stats.json").read_text())
    pick = sorted(random.Random(20261226).sample(sorted(st["gained frames"]), min(int(n), len(st["gained frames"]))))
    d = OUT / "admitted"
    d.mkdir(exist_ok=True)
    jobs = _job_by_frame()
    lim = _limits("y1")
    res = []
    with multiprocessing.Pool(6) as pool:
        for f, png, why, v in pool.imap_unordered(_admit_job, [(jobs[f], lim, str(d)) for f in pick]):
            res.append({"frame": f, "png": png, "strict": why, "band": v["band"]})
            print(f, why, flush=True)
    res.sort(key=lambda r: r["frame"])
    (d / "admitted.json").write_text(json.dumps(res, indent=1))
    sheet([r["png"] for r in res], [f"{i + 1}. {r['frame']}  band {r['band']:.2f}" for i, r in enumerate(res)],
          OUT / "sheet-admitted.png")


def real_bands(n="12"):
    """Contact sheet: real pages whose pixel band breaks STRICT's 0.15 (seeded draw)."""
    rows = [r for r in _pix_rows() if r["rules"] and r["rules"]["band"] > cp.STRICT["max_band"]]
    pick = sorted(random.Random(20261226).sample(rows, int(n)), key=lambda r: -r["rules"]["band"])
    sheet([r["page"] for r in pick], [f"{r['bank']} | {r['type']} | band {r['rules']['band']:.2f}" for r in pick],
          OUT / "sheet-real-bands.png")
    (OUT / "sheet-real-bands.json").write_text(json.dumps([{k: r[k] for k in ("page", "bank", "type", "rules")}
                                                            for r in pick], indent=1))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    {"pix": pix, "render": render, "seeded": seeded, "sweep": sweep, "calibrate": calibrate,
     "false-rejects": false_rejects, "stats": stats, "admitted": admitted, "real-bands": real_bands}[sys.argv[1]](*sys.argv[2:])
