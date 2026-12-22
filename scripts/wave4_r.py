"""Wave 4 R: deck rhythm (docs/research/protocols/R-rhythm.md, write-up docs/research/2026-12-23-wave4-r-rhythm.md).

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave4_r.py books OUT   # step 1: real-book rhythm
    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave4_r.py decks OUT   # step 3: DP vs greedy
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from firm_memory import fidelity

ROOT = Path("<workspace>")
CORPUS = Path(__file__).resolve().parents[1] / "corpus"
if not (CORPUS / "edgar").exists():  # a worktree has no corpus; the main checkout does
    CORPUS = ROOT / "Firm_Memory_Verdalyze/corpus"
FORMS = ("table", "chart", "football_field", "bridge", "text", "mixed")
BANKS = ["Goldman Sachs", "Morgan Stanley", "Centerview", "Leerink", "GuideCap", "Evercore", "Moelis", "Macquarie",
         "Kroll", "Barclays", "Jefferies", "TD Cowen"]


# --- book selection and per-page measures (protocol part A) -----------------------------------------------------

def _bank(name):
    name = (name or "").lower()
    return next((b for b in BANKS if b.lower() in name), None)


def books():
    """[(bank, exhibit dir, [page stems in order])]: one book per bank, protocol part A."""
    edgar = CORPUS / "edgar"
    held = {l.strip()[:20] for l in (CORPUS / "bench/set-r.txt").read_text().splitlines() if l.strip()}
    order = {}
    for l in (edgar / "manifest.jsonl").read_text().splitlines():
        r = json.loads(l)
        order[(r["accession"], Path(r["exhibit"]).stem)] = [Path(i).stem for i in r.get("images", [])]
    best = {}
    for d in sorted(p for p in edgar.glob("*/*") if p.is_dir()):
        acc = d.parent.name
        jsons, jpgs = sorted(d.glob("*.json")), sorted(d.glob("*.jpg"))
        if acc in held or not 12 <= len(jpgs) <= 40 or len(jsons) != len(jpgs):
            continue
        bank = _bank(json.loads(jsons[0].read_text()).get("bank"))
        pages = order.get((acc, d.name)) or []
        if bank and sorted(pages) == sorted(p.stem for p in jpgs) and len(pages) > len(best.get(bank, (0, 0, []))[2]):
            best[bank] = (bank, d, pages)
    out = [best[b] for b in BANKS if b in best]
    assert [b for b, *_ in out] == BANKS, [b for b, *_ in out]
    return out


_FURN = re.compile(r"cover|disclaimer|agenda|table of contents|divider", re.I)


def entry_kind(t):
    t = t.lower()
    if re.search(r"football|floating bar|range bar|range band", t):
        return "football_field"
    if re.search(r"waterfall|bridge", t):
        return "bridge"
    if re.search(r"chart|plot|histogram|donut|pie|gantt", t):
        return "chart"
    if re.search(r"table|grid|matrix", t):
        return "table"
    return None


def form_of(ann):
    """Form class of an annotated page, or "furniture"."""
    if _FURN.search(ann.get("slide_type") or ""):
        return "furniture"
    kinds = {entry_kind(t) for t in ann.get("chart_types") or []} - {None}
    for f in ("football_field", "bridge"):
        if f in kinds:
            return f
    if {"chart", "table"} <= kinds:
        return "mixed"
    return "chart" if "chart" in kinds else "table" if "table" in kinds else "text"


def norm_title(t):
    t = " ".join((t or "").lower().replace("’", "'").split())
    t = re.sub(r"\(?\b(cont'?d|continued)\b\.?\)?", "", t)
    t = re.sub(r"\(\s*\d+\s*(/|of)\s*\d+\s*\)", "", t)
    t = re.sub(r"^\s*([ivx]+|[a-z]|\d+)[.)]\s+", "", t)  # section numbering "II." "A)" "3."
    return " ".join(re.sub(r"[^a-z0-9%$&/ ]+", " ", t).split())


def stem(t):
    """Title up to its first dash or colon (amendment A2): "Precedents – Insurance" and "Precedents – Fee" share it."""
    return norm_title(re.split(r"\s[-–—]\s|:", " ".join((t or "").split()))[0])


def is_cont(t):
    return bool(re.search(r"\bcont'?d\b|\bcontinued\b", (t or "").lower().replace("’", "'")))


def ink_mask(path, width=400):
    w, h, rows, n = fidelity._load(path, width)
    def ink(row, x):
        b, g, r = row[x * n], row[x * n + 1], row[x * n + 2]
        lo, hi = min(r, g, b), max(r, g, b)
        return lo < 215 or hi - lo > 60
    return w, h, [[ink(row, x) for x in range(w)] for row in rows]


def _runs(prof, lo, hi, gap):
    """Inked runs of prof[lo:hi] separated by empty runs of at least `gap`."""
    out, start, empty = [], None, 0
    for i in range(lo, hi):
        if prof[i]:
            if start is None:
                start = i
            elif empty >= gap:
                out.append((start, last + 1))
                start = i
            last, empty = i, 0
        else:
            empty += 1
    if start is not None:
        out.append((start, last + 1))
    return out


def xycut(mask, x0, y0, x1, y1, vgap, hgap, depth=0):
    """Recursive XY-cut of an ink mask: leaves as (x0, y0, x1, y1), trimmed to their ink."""
    rows = [any(mask[y][x0:x1]) for y in range(y0, y1)]
    bands = [(y0 + a, y0 + b) for a, b in _runs(rows, 0, len(rows), hgap)]
    out = []
    for a, b in bands:
        cols = [any(mask[y][x] for y in range(a, b)) for x in range(x0, x1)]
        parts = [(x0 + c, x0 + d) for c, d in _runs(cols, 0, len(cols), vgap)]
        if len(bands) == 1 and len(parts) == 1 or depth >= 6:
            out.append((parts[0][0], a, parts[-1][1], b))
            continue
        for c, d in parts:
            out += xycut(mask, c, a, d, b, vgap, hgap, depth + 1)
    return out


def boxes(path, width=400, top=0.14, bottom=0.10, vgap=0.025, hgap=0.03, min_area=0.015):
    """Panel boxes of a page image as (x, y, w, h) fractions of the body (the page less its top and bottom bands):
    an XY-cut on whitespace gutters of at least vgap of the width and hgap of the height."""
    w, h, mask = ink_mask(path, width)
    y0, y1 = int(top * h), int((1 - bottom) * h)
    leaves = xycut(mask, 0, y0, w, y1, max(2, int(vgap * w)), max(2, int(hgap * h)))
    bh = y1 - y0
    res = sorted(([a / w, (b - y0) / bh, c / w, d / bh] for a, b, c, d in leaves), key=lambda b: (b[1], b[0]))
    merged = True
    while merged:  # a stack of text paragraphs (same left edge, tight vertical gap) is one panel
        merged = False
        for i, a in enumerate(res):
            for j, b in enumerate(res):
                if i != j and abs(a[0] - b[0]) <= 0.05 and 0 <= b[1] - a[3] <= 0.04:
                    res[i] = [min(a[0], b[0]), a[1], max(a[2], b[2]), b[3]]
                    del res[j]
                    merged = True
                    break
            if merged:
                break
    res = [(a, b, c - a, d - b) for a, b, c, d in res]
    return sorted((b for b in res if b[2] * b[3] >= min_area), key=lambda b: (b[1], b[0]))


def footprint(path, width=400, top=0.14, bottom=0.10, nx=32, ny=24, min_ink=0.02):
    """Ink footprint of the body as a set of occupied cells of an nx x ny grid, dilated by one cell (exploratory,
    amendment A2)."""
    w, h, mask = ink_mask(path, width)
    y0, y1 = int(top * h), int((1 - bottom) * h)
    occ = set()
    for j in range(ny):
        ya, yb = y0 + j * (y1 - y0) // ny, y0 + (j + 1) * (y1 - y0) // ny
        for i in range(nx):
            xa, xb = i * w // nx, (i + 1) * w // nx
            n = sum(mask[y][x] for y in range(ya, yb) for x in range(xa, xb))
            if n >= min_ink * (yb - ya) * (xb - xa):
                occ.add((i, j))
    return sorted({(i + di, j + dj) for i, j in occ for di in (-1, 0, 1) for dj in (-1, 0, 1)
                   if 0 <= i + di < nx and 0 <= j + dj < ny})


def jaccard(a, b):
    a, b = set(map(tuple, a)), set(map(tuple, b))
    return len(a & b) / len(a | b) if a | b else 1.0


def _iou(a, b):
    ix = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    iy = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    inter = max(ix, 0) * max(iy, 0)
    return inter / (a[2] * a[3] + b[2] * b[3] - inter or 1)


def layout_iou(A, B):
    """Area-weighted IoU of best-matched boxes, averaged over both directions (1 = same boxes)."""
    if not A or not B:
        return float(A == B)
    one = lambda X, Y: sum(max(_iou(x, y) for y in Y) * x[2] * x[3] for x in X) / sum(x[2] * x[3] for x in X)
    return (one(A, B) + one(B, A)) / 2


REPEAT = 0.8


def _page(job):
    d, stem = job
    img = d / f"{stem}.jpg"
    ann = json.loads((d / f"{stem}.json").read_text())
    m = fidelity.measure(img)
    bx = boxes(img)
    return {"page": stem, "slide_type": ann.get("slide_type"), "title": (ann.get("title") or "").split("\n")[0][:120],
            "chart_types": ann.get("chart_types"), "form": form_of(ann), "ink": round(m["ink"], 4),
            "dark": round(m["dark"], 4), "panels": len(bx), "boxes": [[round(v, 3) for v in b] for b in bx],
            "foot": footprint(img)}


def measure_books(out: Path):
    import multiprocessing
    out.mkdir(parents=True, exist_ok=True)
    bks = books()
    jobs = [(d, s) for _, d, pages in bks for s in pages]
    with multiprocessing.Pool(8) as pool:
        res = pool.map(_page, jobs)
    it = iter(res)
    data = []
    for bank, d, pages in bks:
        rows = [next(it) for _ in pages]
        prev = None
        for i, r in enumerate(rows):
            r["i"] = i
            if r["form"] == "furniture":
                continue
            if prev is not None:
                r["iou_prev"] = round(layout_iou(prev["boxes"], r["boxes"]), 3)
                r["repeat"] = r["iou_prev"] >= REPEAT
                r["foot_prev"] = round(jaccard(prev["foot"], r["foot"]), 3)
                r["repeat2"] = r["foot_prev"] >= REPEAT
                r["parallel2"] = r["slide_type"] == prev["slide_type"] and stem(r["title"]) == stem(prev["title"])
                r["parallel"] = is_cont(r["title"]) or (norm_title(r["title"]) or 1) == (norm_title(prev["title"]) or 2)
            prev = r
        data.append({"bank": bank, "exhibit": f"{d.parent.name}/{d.name}", "pages": rows})
    (out / "books.json").write_text(json.dumps(data, indent=1))
    return data


# --- target statistics --------------------------------------------------------------------------------------------

def seqs(data):
    """Per book, its analysis pages (furniture dropped), in order."""
    return [[p for p in b["pages"] if p["form"] != "furniture"] for b in data]


def stats(data):
    ss = seqs(data)
    trans = Counter((a["form"], b["form"]) for s in ss for a, b in zip(s, s[1:]))
    runs = Counter()
    for s in ss:
        n = 1
        for a, b in zip(s, s[1:]):
            if a["form"] == b["form"]:
                n += 1
            else:
                runs[n] += 1
                n = 1
        if s:
            runs[n] += 1
    rep = {k: [p["repeat"] for s in ss for p in s[1:] if p["parallel"] == k] for k in (True, False)}
    rep2 = {k: [p["repeat2"] for s in ss for p in s[1:] if p["parallel2"] == k] for k in (True, False)}
    trs = [(a, b) for s in ss for a, b in zip(s, s[1:])]
    mono = lambda key: round(sum(a["form"] == b["form"] and b[key] for a, b in trs) / len(trs), 3)
    pages = [p for s in ss for p in s]
    n_t = sum(trans.values())
    return {"books": len(ss), "analysis_pages": len(pages),
            "furniture_pages": sum(len(b["pages"]) for b in data) - len(pages),
            "forms": dict(Counter(p["form"] for p in pages).most_common()),
            "transitions": {f"{a}>{b}": c for (a, b), c in sorted(trans.items(), key=lambda x: -x[1])},
            "same_form_rate": round(sum(c for (a, b), c in trans.items() if a == b) / n_t, 3),
            "run_lengths": dict(sorted(runs.items())),
            "mean_run": round(sum(k * v for k, v in runs.items()) / sum(runs.values()), 2),
            "repeat_rate": round(sum(rep[True] + rep[False]) / max(len(rep[True] + rep[False]), 1), 3),
            "repeat_parallel": [sum(rep[True]), len(rep[True])], "repeat_nonparallel": [sum(rep[False]), len(rep[False])],
            "repeat2_rate": round(sum(rep2[True] + rep2[False]) / max(len(rep2[True] + rep2[False]), 1), 3),
            "repeat2_parallel2": [sum(rep2[True]), len(rep2[True])],
            "repeat2_nonparallel2": [sum(rep2[False]), len(rep2[False])],
            "same_form_and_repeat": mono("repeat"), "same_form_and_repeat2": mono("repeat2"),
            "panels": dict(sorted(Counter(min(p["panels"], 6) for p in pages).items())),
            "ink_median": sorted(p["ink"] for p in pages)[len(pages) // 2]}


if __name__ == "__main__":
    cmd, out = sys.argv[1], Path(sys.argv[2])
    if cmd == "books":
        d = measure_books(out)
        st = {"all": stats(d), "fit": stats(d[0::2]), "held": stats(d[1::2])}
        (out / "stats.json").write_text(json.dumps(st, indent=1))
        print(json.dumps(st["all"], indent=1))


def sheet(items, png, cols=4, cell=420, top=0.14, bottom=0.10):
    """Contact sheet: items [(image path, caption, boxes or None)] tiled by Chrome into one PNG."""
    from firm_memory.generate import render
    ch = int(cell * 0.75) + 34
    divs = []
    for k, (img, cap, bx) in enumerate(items):
        x, y = (k % cols) * (cell + 8), (k // cols) * (ch + 8)
        over = "".join(f'<div style="position:absolute;left:{b[0]*100:.1f}%;top:{(top+b[1]*(1-top-bottom))*100:.1f}%;'
                       f'width:{b[2]*100:.1f}%;height:{b[3]*(1-top-bottom)*100:.1f}%;outline:2px solid #e0f;"></div>'
                       for b in bx or [])
        divs.append(f'<div style="position:absolute;left:{x}px;top:{y}px;width:{cell}px">'
                    f'<div style="position:relative;width:{cell}px;height:{int(cell*0.75)}px;border:1px solid #999">'
                    f'<img src="file://{img}" style="width:100%;height:100%;object-fit:fill">{over}</div>'
                    f'<div style="font:11px Arial;height:32px;overflow:hidden">{cap}</div></div>')
    W = cols * (cell + 8)
    H = ((len(items) + cols - 1) // cols) * (ch + 8)
    html = Path(png).with_suffix(".html")
    html.write_text(f'<!doctype html><body style="margin:0;background:#fff">{"".join(divs)}</body>')
    render(html, Path(png), (W, H))
