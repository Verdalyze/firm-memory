"""CM-compactness study driver (protocol: docs/research/protocols/CM-compactness.md).

    uv run python scripts/cm_compactness.py calibrate   # DT pages: frame error, panel gap choice
    uv run python scripts/cm_compactness.py measure     # bank (corpus/edgar) and ours (AUTO-bench best) pages
    uv run python scripts/cm_compactness.py analyse     # strata, adjusted gaps, CIs, thresholds, flag rates

Outputs go to <workspace>/firm-memory-cmp/ (outside the repo).
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path
from statistics import median

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO.parent
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))
from firm_memory import compactness as cm  # noqa: E402

CORPUS = REPO / "corpus" if (REPO / "corpus" / "edgar").exists() else ROOT / "Firm_Memory_Verdalyze/corpus"
AUTO = ROOT / "firm-memory-auto/bench/best"
DT = ROOT / "firm-memory-dt"
OUT = ROOT / "firm-memory-cmp"
GAPS = (0.015, 0.025, 0.035, 0.05)
EXCLUDE = re.compile(r"goldman|william blair|houlihan|jefferies|lincoln|stifel|nexans|stealth|expro|kobe", re.I)
REDRAWN = re.compile(r"bumble|surgery partners|soho house", re.I)

# --- AUTO-bench data shape, copied verbatim (auto-synthesis: scripts/auto_bench.py) ------------------------------
_SHAPE_TITLE = [
    ("bridge", re.compile(r"\bbridge\b|waterfall|sources (?:and|&) uses|\bwalk\b", re.I)),
    ("range", re.compile(r"valuation summary|summary of .{0,40}analys|football|(?:price|value) range"
                         r"|valuation overview", re.I)),
    ("peer", re.compile(r"selected (?:public )?compan|comparable|\bpeers?\b|precedent|trading (?:multiples|comparables)"
                        r"|premi(?:a|um)", re.I)),
    ("time series", re.compile(r"projection|forecast|historical|share price|stock price|trading history|performance"
                               r"|financial (?:summary|overview|plan)|outlook|discounted cash flow|\bdcf\b", re.I)),
    ("composition", re.compile(r"ownership|shareholder|composition|\bmix\b|breakdown|pro forma|by segment"
                               r"|capitali[sz]ation table|cap table", re.I)),
]
NUM = re.compile(r"\d+(?:[.,]\d+)*")
PERIOD = re.compile(r"\b(?:FY|CY)\s?'?\d{2,4}[AEPB]?\b|\b(?:19|20)\d{2}[AEPB]?\b|\bQ[1-4]\s?'?\d{2,4}\b", re.I)


def data_shape(title, text):
    for name, rx in _SHAPE_TITLE:
        if rx.search(title or ""):
            return name
    n = len(NUM.findall(text or ""))
    if n <= 3:
        return "text"
    if n <= 8:
        return "single kpi"
    if len({p.upper().replace(" ", "") for p in PERIOD.findall(text or "")}) >= 4:
        return "time series"
    return "other"


_SKIP = {"style", "frame", "row", "col", "span", "w", "h", "size", "pt", "format", "kind", "layout", "emphasis"}


def strings(o):
    if isinstance(o, str):
        return [o]
    if isinstance(o, dict):
        return [s for k, v in o.items() if k not in _SKIP for s in strings(v)]
    if isinstance(o, list):
        return [s for v in o for s in strings(v)]
    if isinstance(o, (int, float)) and not isinstance(o, bool):
        return [str(o)]
    return []


def half(accession):
    return "fit" if int(hashlib.sha1(accession.encode()).hexdigest(), 16) % 2 == 0 else "check"


AS_OF = re.compile(r"as of\s+((?:January|February|March|April|May|June|July|August|September|October|November|"
                   r"December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\.? \d{1,2}, ?\d{4}|\d{1,2}/\d{1,2}/\d{2,4})",
                   re.I)


def as_of(*texts):
    for t in texts:
        m = AS_OF.search(t or "")
        if m:
            return m.group(1)
    return "not stated"


# --- page inputs ---------------------------------------------------------------------------------------------------
def bank_pages():
    sys.path.insert(0, str(REPO / "scripts"))
    from wave4_r import form_of
    man = {}
    for line in (CORPUS / "edgar/manifest.jsonl").read_text().splitlines():
        r = json.loads(line)
        man[(r["accession"], Path(r["exhibit"]).stem)] = r
    out, dropped = [], Counter()
    for f in sorted((CORPUS / "edgar").glob("*/*/*.json")):
        try:
            a = json.loads(f.read_text())
        except ValueError:
            continue
        if not isinstance(a, dict) or "slide_type" not in a or form_of(a) == "furniture":
            continue
        jpg = f.with_suffix(".jpg")
        acc = f.parent.parent.name
        r = man.get((acc, f.parent.name)) or next((v for k, v in man.items() if k[0] == acc), {})
        if not jpg.exists():
            dropped["no image"] += 1
            continue
        if EXCLUDE.search(r.get("company", "")):
            dropped["excluded document"] += 1
            continue
        out.append({"side": "bank", "id": f"{acc}/{f.parent.name}/{f.stem}", "img": str(jpg), "cluster": acc,
                    "issuer": r.get("company", ""), "bank": a.get("bank", ""), "filed": r.get("date", ""),
                    "as_of_text": as_of(a.get("text")), "slide_type": a["slide_type"], "form": form_of(a),
                    "role": data_shape(a.get("title", ""), a.get("text", "")), "half": half(acc),
                    "redrawn": bool(REDRAWN.search(r.get("company", "")))})
    return out, dropped


def _graph(p):
    k = p.get("kind")
    if k == "columns":
        return {"series": len(p.get("series", [])), "points": sum(len(s.get("values", [])) for s in p.get("series", []))}
    if k == "bridge":
        return {"series": 1, "points": len(p.get("steps", []))}
    return None


def our_pages():
    out = []
    for d in json.loads((AUTO / "plan-all.json").read_text()):
        deck = d["deck"]
        split = "dev"
        for pg in d["pages"]:
            png = Path(pg["out"])
            if not png.is_absolute():
                png = AUTO / pg["out"]
            if png.suffix != ".png":
                png = png.with_suffix(".png")
            if not png.exists():
                continue
            s = pg["slide"]
            rest = {k: v for k, v in s.items() if k != "title"}
            panels = s.get("panels", []) + [p for k in ("side", "below") for p in (s.get(k) or {}).get("panels", [])]
            graphs = [g for g in map(_graph, panels) if g]
            if s.get("layout") == "football_field":
                rows = [r for g in s.get("groups", []) for r in g.get("rows", [])]
                graphs.append({"series": 1, "points": len(rows) * 2 + len(s.get("lines", []))})
            txt = " ".join(strings(s))
            out.append({"side": "ours", "id": f"{deck}/{png.stem}", "img": str(png), "cluster": deck,
                        "deck": deck, "house": d["house"], "fallback": pg.get("fallback", False),
                        "role": data_shape(s.get("title", ""), " ".join(strings(rest))),
                        "layout": s.get("layout"), "spec numbers": len(NUM.findall(txt)),
                        "spec number tokens": [n.replace(",", "") for n in NUM.findall(txt)],
                        "graphs": graphs, "as_of_text": as_of(txt)})
    return out


# --- per-page measurement ------------------------------------------------------------------------------------------
def _sips(src, dst, *args):
    subprocess.run(["sips", *args, str(src), "--out", str(dst)], check=True, capture_output=True)


def rotation(img):
    """Degrees to rotate a portrait page (Tesseract OSD, confidence >= 2), else 0."""
    r = subprocess.run(["tesseract", str(img), "-", "--psm", "0"], capture_output=True, text=True)
    rot = re.search(r"Rotate: (\d+)", r.stdout)
    conf = re.search(r"Orientation confidence: ([\d.]+)", r.stdout)
    return int(rot.group(1)) if rot and conf and float(conf.group(1)) >= 2 and rot.group(1) in ("90", "270") else 0


def ocr(img):
    """Words [(text, x0, y0, x1, y1)] as page fractions; and line keys per word."""
    with tempfile.TemporaryDirectory() as td:
        g = Path(td) / "g.png"
        _sips(img, g, "-s", "format", "png", "--resampleHeight", "1440", "--matchTo",
              "/System/Library/ColorSync/Profiles/Generic Gray Profile.icc")
        w, h = _dims(g)
        r = subprocess.run(["tesseract", str(g), "-", "--psm", "11", "tsv"], capture_output=True, text=True)
    words = []
    for line in r.stdout.splitlines()[1:]:
        c = line.split("\t")
        if len(c) < 12 or c[0] != "5" or not c[11].strip() or float(c[10]) < 65:
            continue
        x, y, ww, hh = map(int, c[6:10])
        words.append((c[11].strip(), x / w, y / h, (x + ww) / w, (y + hh) / h, f"{c[2]}.{c[3]}.{c[4]}"))
    return words


def _dims(p):
    r = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(p)], capture_output=True, text=True)
    return int(re.search(r"pixelWidth: (\d+)", r.stdout).group(1)), int(re.search(r"pixelHeight: (\d+)", r.stdout).group(1))


def auto_space(mask):
    """AUTO-bench space() on a mask: fill, cover, largest band, mid gaps in the 15-90 % band."""
    h, w = len(mask), len(mask[0])
    y0, y1 = int(0.15 * h), int(0.90 * h)
    gx, gy = 32, 24
    rows = [any(mask[y]) for y in range(y0, y1)]
    cells = {(x * gx // w, (y - y0) * gy // max(y1 - y0, 1)) for y in range(y0, y1) for x in range(w) if mask[y][x]}
    runs = cm._runs(rows)
    mid = [c for s, c in runs if s > 0 and s + c < len(rows) and c >= 0.05 * h]
    return {"fill": sum(rows) / max(len(rows), 1), "cover": len(cells) / (gx * gy),
            "band": max((c for _, c in runs), default=0) / h, "mid_gaps": len(mid)}


def measure_page(p, gaps=(cm.GAP,), words=True):
    img = Path(p["img"])
    w, h = _dims(img)
    rot = rotation(img) if h > w else 0
    with tempfile.TemporaryDirectory() as td:
        src = img
        if rot:
            src = Path(td) / "r.png"
            _sips(img, src, "-s", "format", "png", "-r", str(rot))
            w, h = h, w
        mask = cm.load(src, 400)
        geo = {g: cm.measure(mask, gap=g) for g in gaps}
        wd = ocr(src) if words else []
    m = geo[gaps[0]]
    out = {**p, "w": w, "h": h, "aspect": w / h, "rotated": rot,
           "canvas": "wide" if w / h >= 1.6 else "standard" if w / h >= 1.2 else "portrait",
           **{k: v for k, v in m.items() if k != "panel boxes"}, "panel boxes": m["panel boxes"],
           "panels by gap": {str(g): geo[g]["panels"] for g in gaps}, **auto_space(mask)}
    if words:
        d = cm.detail([x[:5] for x in wd], m["frame"])
        fx0, fy0, fx1, fy1 = m["frame"]
        inside = [x for x in wd if fx0 <= (x[1] + x[3]) / 2 <= fx1 and fy0 <= (x[2] + x[4]) / 2 <= fy1]
        out.update(d)
        out["lines"] = len({x[5] for x in inside})
        out["numbers per panel"] = d["numbers"] / max(1, m["panels"])
        out["ocr number tokens"] = [n.replace(",", "") for x in wd for n in NUM.findall(x[0])]
        out["as_of"] = p.get("as_of_text") if p.get("as_of_text") != "not stated" else as_of(" ".join(x[0] for x in wd))
    return out


def _safe(args):
    p, gaps = args
    try:
        return measure_page(p, gaps)
    except Exception as e:  # noqa: BLE001 - counted as dropped
        return {**p, "error": repr(e)}


# --- commands ------------------------------------------------------------------------------------------------------
def calibrate():
    codes = json.loads((DT / "depth-codes.json").read_text())["pages"]
    jobs = [({"img": str(DT / "pages" / f"{c['page_id']}.png"), "id": c["page_id"]}, GAPS) for c in codes]
    with Pool(12) as pool:
        res = pool.map(_cal, jobs)
    by = {r["id"]: r for r in res}
    err = defaultdict(list)
    agree = {g: [] for g in GAPS}
    for c in codes:
        r = by[c["page_id"]]
        for i, k in enumerate(("left", "top", "right", "bottom")):
            err[k].append(abs(r["frame"][i] * 100 - c["content_bbox_pct"][i]))
        for g in GAPS:
            agree[g].append((r["panels by gap"][str(g)], c["n_exhibits"]))
    out = {"pages": len(codes), "frame median abs error (pts)": {k: median(v) for k, v in err.items()},
           "frame p75 abs error (pts)": {k: sorted(v)[int(0.75 * len(v))] for k, v in err.items()},
           "title found": sum(by[c["page_id"]]["title"] for c in codes),
           "footer found": sum(by[c["page_id"]]["footer"] for c in codes),
           "panel agreement": {str(g): {"exact": sum(a == b for a, b in v) / len(v),
                                        "within 1": sum(abs(a - b) <= 1 for a, b in v) / len(v),
                                        "spearman": spearman([a for a, _ in v], [b for _, b in v]),
                                        "mean predicted": sum(a for a, _ in v) / len(v)} for g, v in agree.items()},
           "mean coded exhibits": sum(c["n_exhibits"] for c in codes) / len(codes)}
    OUT.mkdir(exist_ok=True)
    (OUT / "calibration.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def _cal(args):
    p, gaps = args
    mask = cm.load(p["img"], 400)
    geo = {g: cm.measure(mask, gap=g) for g in gaps}
    m = geo[gaps[0]]
    return {"id": p["id"], "frame": m["frame"], "title": m["title"], "footer": m["footer"],
            "panels by gap": {str(g): geo[g]["panels"] for g in gaps}}


def measure():
    bank, dropped = bank_pages()
    ours = our_pages()
    print(f"bank {len(bank)} (dropped {dict(dropped)}), ours {len(ours)}")
    jobs = [(p, (cm.GAP,)) for p in bank + ours]
    OUT.mkdir(exist_ok=True)
    with Pool(14) as pool, (OUT / "pages.jsonl").open("w") as fh:
        for i, r in enumerate(pool.imap_unordered(_safe, jobs, chunksize=4)):
            fh.write(json.dumps(r) + "\n")
            if i % 200 == 0:
                print(i, flush=True)
    (OUT / "dropped.json").write_text(json.dumps(dict(dropped)))


# --- analysis ------------------------------------------------------------------------------------------------------
def spearman(a, b):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    ra, rb = rank(a), rank(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    va = sum((x - ma) ** 2 for x in ra) ** 0.5
    vb = sum((y - mb) ** 2 for y in rb) ** 0.5
    return cov / (va * vb) if va and vb else 0.0


def q(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(p * len(v)))] if v else None


SHARES = ("outer margin", "frame empty", "between", "inside empty", "frame cover", "fill", "cover", "band")
COUNTS = ("numbers per 10%", "words per 10%", "type scale", "type to room", "numbers", "panels",
          "numbers per panel", "lines")


def pbin(n):
    return "1" if n <= 1 else "2" if n == 2 else "3+"


def stratum(p):
    return (p["role"], p["canvas"])  # Amendment 1: panel count failed calibration (rho < 0.4)


def adjusted(bank, ours, key, min_n=5):
    """O-weighted mean over strata of median_O - median_B, strata with >= min_n pages each side."""
    b, o = defaultdict(list), defaultdict(list)
    for p in bank:
        b[stratum(p)].append(p[key])
    for p in ours:
        o[stratum(p)].append(p[key])
    num = den = 0
    for s, v in o.items():
        if len(v) >= min_n and len(b.get(s, ())) >= min_n:
            num += len(v) * (median(v) - median(b[s]))
            den += len(v)
    return (num / den if den else None), den


def boot(bank, ours, key, reps=2000, seed=0):
    rng = random.Random(seed)
    cb, co = defaultdict(list), defaultdict(list)
    for p in bank:
        cb[p["cluster"]].append(p)
    for p in ours:
        co[p["cluster"]].append(p)
    kb, ko = list(cb), list(co)
    est, n = adjusted(bank, ours, key)
    draws = []
    for _ in range(reps):
        bb = [p for k in (rng.choice(kb) for _ in kb) for p in cb[k]]
        oo = [p for k in (rng.choice(ko) for _ in ko) for p in co[k]]
        d, _ = adjusted(bb, oo, key)
        if d is not None:
            draws.append(d)
    draws.sort()
    return {"gap": est, "ci": [q(draws, 0.025), q(draws, 0.975)], "ours weighted": n}


def analyse():
    pages = [json.loads(line) for line in (OUT / "pages.jsonl").read_text().splitlines()]
    err = [p for p in pages if "error" in p]
    pages = [p for p in pages if "error" not in p]
    bank = [p for p in pages if p["side"] == "bank"]
    ours = [p for p in pages if p["side"] == "ours"]
    res = {"n": {"bank": len(bank), "ours": len(ours), "errors": len(err),
                 "bank filings": len({p["cluster"] for p in bank}), "our decks": len({p["cluster"] for p in ours}),
                 "bank filed range": [min(p["filed"] for p in bank), max(p["filed"] for p in bank)],
                 "bank as-of stated": sum(p["as_of"] != "not stated" for p in bank),
                 "ours as-of stated": sum(p["as_of"] != "not stated" for p in ours),
                 "rotated": sum(p["rotated"] != 0 for p in pages)},
           "canvas": {s: dict(Counter(p["canvas"] for p in g)) for s, g in (("bank", bank), ("ours", ours))},
           "roles": {s: dict(Counter(p["role"] for p in g)) for s, g in (("bank", bank), ("ours", ours))}}
    # OCR recall check on ours (seed 0, 20 pages)
    rng = random.Random(0)
    rec = []
    for p in rng.sample(ours, 20):
        want = Counter(p["spec number tokens"])
        got = Counter(p["ocr number tokens"])
        rec.append(sum((want & got).values()) / max(1, sum(want.values())))
    res["ocr recall on ours (20 pages)"] = {"median": median(rec), "mean": sum(rec) / len(rec)}
    # per role descriptives
    keys = SHARES + COUNTS
    roles = sorted({p["role"] for p in ours} | {p["role"] for p in bank})
    res["by role"] = {}
    for r in roles:
        row = {}
        for side, g in (("bank", bank), ("ours", ours)):
            v = [p for p in g if p["role"] == r]
            row[side] = {"n": len(v), **{k: [q([p[k] for p in v], .25), q([p[k] for p in v], .5),
                                             q([p[k] for p in v], .75)] for k in keys}} if v else {"n": 0}
        res["by role"][r] = row
    # adjusted gaps with CIs
    res["adjusted"] = {k: boot(bank, ours, k) for k in keys}
    res["adjusted by role"] = {r: {k: boot([p for p in bank if p["role"] == r], [p for p in ours if p["role"] == r], k,
                                           reps=1000) for k in ("frame empty", "inside empty", "outer margin",
                                                                "numbers per 10%", "type scale")}
                               for r in ("range", "peer", "time series")}
    res["ours spec numbers per page"] = [q([p["spec numbers"] for p in ours], x) for x in (.25, .5, .75)]
    nb = [p for p in bank if not p["redrawn"]]
    res["adjusted (bank without redrawn issuers)"] = {k: boot(nb, ours, k, reps=500) for k in
                                                      ("frame empty", "between", "inside empty", "numbers per 10%",
                                                       "type scale", "type to room", "outer margin")}
    res["adjusted (ours valid pages only)"] = {k: boot(bank, [p for p in ours if not p["fallback"]], k, reps=500) for k in
                                               ("frame empty", "between", "inside empty", "numbers per 10%",
                                                "type scale", "type to room")}
    # detail versus enlargement classes for ours
    bs = defaultdict(list)
    for p in bank:
        bs[stratum(p)].append(p)
    cls = Counter()
    cls_role = defaultdict(Counter)
    for p in ours:
        ref = bs.get(stratum(p))
        if not ref or len(ref) < 5:
            ref = [b for b in bank if b["role"] == p["role"]]
        if len(ref) < 5:
            cls["no reference"] += 1
            continue
        s75 = q([b["type scale"] for b in ref], .75)
        nmed = median([b["numbers per 10%"] for b in ref])
        e75 = q([b["frame empty"] for b in ref], .75)
        c = []
        if p["type scale"] > s75 and p["numbers per 10%"] < nmed:
            c.append("enlarged")
        if p["frame empty"] > e75:
            c.append("sparse")
        if p["numbers per 10%"] >= nmed and p["type scale"] <= s75:
            c.append("detailed")
        key = "+".join(c) or "other"
        cls[key] += 1
        cls_role[p["role"]][key] += 1
    res["ours classes"] = dict(cls)
    res["ours classes by role"] = {r: dict(v) for r, v in cls_role.items()}
    res["bank drivers of frame cover (spearman)"] = {
        "words per 10%": spearman([p["frame cover"] for p in bank], [p["words per 10%"] for p in bank]),
        "type scale": spearman([p["frame cover"] for p in bank], [p["type scale"] for p in bank]),
        "numbers per 10%": spearman([p["frame cover"] for p in bank], [p["numbers per 10%"] for p in bank])}
    res["ours drivers of frame cover (spearman)"] = {
        "words per 10%": spearman([p["frame cover"] for p in ours], [p["words per 10%"] for p in ours]),
        "type scale": spearman([p["frame cover"] for p in ours], [p["type scale"] for p in ours])}
    # panels: how bank pages add room (second panel vs larger type)
    res["bank by panel bin"] = {b: {k: q([p[k] for p in bank if pbin(p["panels"]) == b], .5) for k in
                                    ("type scale", "frame empty", "numbers per 10%", "numbers per panel", "words per 10%")}
                                | {"n": sum(pbin(p["panels"]) == b for p in bank)} for b in ("1", "2", "3+")}
    res["ours by panel bin"] = {b: {k: q([p[k] for p in ours if pbin(p["panels"]) == b], .5) for k in
                                    ("type scale", "frame empty", "numbers per 10%", "numbers per panel", "words per 10%")}
                                | {"n": sum(pbin(p["panels"]) == b for p in ours)} for b in ("1", "2", "3+")}
    res["arrangement"] = {s: dict(Counter(p["arrangement"] for p in g)) for s, g in (("bank", bank), ("ours", ours))}
    # chart data: bank numbers per panel on chart pages (forms chart, mixed, football_field, bridge) vs ours
    gforms = ("chart", "mixed", "football_field", "bridge")
    res["chart pages"] = {
        "bank numbers per panel": [q([p["numbers per panel"] for p in bank if p["form"] in gforms], x) for x in (.1, .25, .5)],
        "bank numbers per page": [q([p["numbers"] for p in bank if p["form"] in gforms], x) for x in (.1, .25, .5)],
        "ours chart points": [q([g["points"] for p in ours for g in p["graphs"]], x) for x in (.1, .25, .5)],
        "ours chart series": [q([g["series"] for p in ours for g in p["graphs"]], x) for x in (.1, .25, .5)],
        "ours graph pages numbers per page": [q([p["numbers"] for p in ours if p["graphs"]], x) for x in (.1, .25, .5)],
        "ours graph pages numbers per panel": [q([p["numbers per panel"] for p in ours if p["graphs"]], x)
                                               for x in (.1, .25, .5)]}
    # arm D thresholds: fit half per role, evaluated on check half and on ours
    fit = [p for p in bank if p["half"] == "fit"]
    chk = [p for p in bank if p["half"] == "check"]
    th = {}
    for r in roles:
        v = [p for p in fit if p["role"] == r]
        if len(v) < 20:
            continue
        th[r] = {"frame empty": round(q([p["frame empty"] for p in v], .9), 4),
                 "numbers per 10%": round(q([p["numbers per 10%"] for p in v], .1), 3),
                 "type scale": round(q([p["type scale"] for p in v], .9), 5)}
    res["thresholds"] = th

    def rates(g):
        out = {}
        for flag in ("too empty", "too little data", "enlarged type"):
            v = [flag in cm.check(p, th) for p in g if p["role"] in th]
            out[flag] = [sum(v), len(v), round(sum(v) / len(v), 3) if v else None]
        v = [bool(cm.check(p, th)) for p in g if p["role"] in th]
        out["any"] = [sum(v), len(v), round(sum(v) / len(v), 3) if v else None]
        return out
    # exploratory (not registered): "too empty" at the fit-half p95
    th95 = {r: {"frame empty": q([p["frame empty"] for p in fit if p["role"] == r], .95)} for r in th}
    res["exploratory too empty at p95"] = {
        "bank check half": sum(bool(cm.check(p, th95)) for p in chk if p["role"] in th95) / sum(p["role"] in th95 for p in chk),
        "ours": sum(bool(cm.check(p, th95)) for p in ours if p["role"] in th95) / sum(p["role"] in th95 for p in ours)}
    res["flag rates"] = {"bank check half": rates(chk), "bank fit half": rates(fit), "ours": rates(ours),
                         "ours valid pages": rates([p for p in ours if not p["fallback"]])}
    (OUT / "results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"calibrate": calibrate, "measure": measure, "analyse": analyse}[sys.argv[1]]()
