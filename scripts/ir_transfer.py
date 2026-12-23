"""IR: which style fields carry over from a bank's earnings deck to its fairness books (protocol
docs/research/protocols/IR-transfer.md). Pixels and OCR only, the same pipeline for both roles; native PDF fonts only
label earnings titles to calibrate the serif test. No model calls.

  env -u VIRTUAL_ENV PYTHONPATH=src uv run --with pymupdf python scripts/ir_transfer.py measure --corpus <checkout>/corpus
  env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/ir_transfer.py furniture   # post-hoc page-number read
  env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/ir_transfer.py analyse

Needs the 1000 px deck renders of scripts/template_change.py (`extract`) in <workspace>/firm-memory-tc/png/.
Outputs go to <workspace>/firm-memory-tc/ir/ (pages.json, results.json).
"""
import argparse
import itertools
import json
import re
import statistics
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fidelity_validate import SKIP_TYPES, norm_bank  # noqa: E402
from firm_memory import fidelity as fd  # noqa: E402
from firm_memory import style_extract as se  # noqa: E402
from _workspace import WORKSPACE

TC = WORKSPACE / "firm-memory-tc"
OUT = TC / "ir"
CACHE = OUT / "bmp"
D3 = {"gs": "goldman sachs", "citi": "citi", "bac": "bank of america", "jpm": "j.p. morgan", "bar": "barclays"}
SERIF = re.compile(r"times|tiempos|georgia|garamond|minion|caslon|baskerville|palatino|cambria|century|bodoni|didot|"
                   r"charter|sabon|mercury|publico", re.I)
NUM = re.compile(r"^\(?[-−–]?[$€£]?\d[\d,]*(\.\d+)?[%xX]?\)?[,;]?$")
CONF = re.compile(r"confidential|for discussion|draft|preliminary|privileged|not for distribution", re.I)


def is_serif(font):
    f = re.sub(r"^[A-Z]{6}\+", "", font or "")
    return bool(SERIF.search(f)) or ("serif" in f.lower() and "sans" not in f.lower())


# ---------------------------------------------------------------- per page

def _runs(bits, a, b):
    """[(start, length)] of truthy runs in bits[a:b]."""
    out, s = [], None
    for x in range(a, b):
        if bits[x] and s is None:
            s = x
        elif not bits[x] and s is not None:
            out.append((s, x - s))
            s = None
    if s is not None:
        out.append((s, b - s))
    return out


def serif_features(p, t):
    """Foot ratio and stroke contrast of the first title line (t: measure_page title, fractions)."""
    W, H = p.w, p.h
    y0, cap = round(t["top"] * H), round(t["cap"] * H)
    x0, x1 = round(t["x"] * W), int(0.95 * W)
    if cap < 8 or y0 + cap > H:
        return None, None
    lim = 0.35 * cap
    mid = [r for r in _runs(p.ink[y0 + cap // 2], x0, x1) if r[1] <= lim]
    foot = _runs(p.ink[y0 + cap - 1], x0, x1)
    ratios = []
    for s, w in mid:
        c = s + w / 2
        hit = next((f for f in foot if f[0] <= c < f[0] + f[1]), None)
        if hit and hit[1] <= 3 * cap:
            ratios.append(hit[1] / w)
    stems = [w for y in range(y0 + int(0.4 * cap), y0 + int(0.6 * cap) + 1)
             for _, w in _runs(p.ink[y], x0, x1) if w <= lim]
    col = lambda x: bytes(p.ink[y][x] for y in range(y0, y0 + cap))
    horiz = [w for x in range(x0, x1, 2) for _, w in _runs(col(x), 0, cap) if w <= lim]
    foot_r = statistics.median(ratios) if len(ratios) >= 5 else None
    contrast = statistics.median(stems) / statistics.median(horiz) if stems and horiz else None
    return foot_r, contrast


def edge_pos(cx, top, bottom):
    side = "right" if cx >= 0.85 else "left" if cx <= 0.15 else "centre" if 0.4 <= cx <= 0.6 else None
    if side and top >= 0.90:
        return f"bottom-{side}"
    return "top-right" if side == "right" and bottom <= 0.09 else "none"


def blob_pos(p):
    """Position of an isolated small ink blob (<=3% wide, 0.8-3% tall) in any text row of the bottom 10% or the first
    text row of the top 6%, else none."""
    W, H = p.w, p.h
    for y0, y1, last in ((int(0.90 * H), H, True), (0, int(0.06 * H), False)):
        inked = [y for y in range(y0, y1) if any(p.ink[y])]
        if not inked:
            continue
        runs, cur = [], [inked[0]]
        for y in inked[1:]:
            if y - cur[-1] > 2:
                runs.append(cur)
                cur = []
            cur.append(y)
        runs.append(cur)
        for run in (runs if last else runs[:1]):
            pos = _blob_in(p, min(run), max(run) + 1)
            if pos != "none":
                return pos
    return "none"


def _blob_in(p, y0, y1):
    W, H = p.w, p.h
    col = [any(p.ink[y][x] for y in range(y0, y1)) for x in range(W)]
    blocks, x, gap = [], 0, max(2, int(0.006 * W))
    while x < W:
        if col[x]:
            e = x
            while e < W and (col[e] or any(col[e:e + gap])):
                e += 1
            blocks.append((x, e))
            x = e
        else:
            x += 1
    for i, (a, b) in enumerate(blocks):
        iso = (i == 0 or a - blocks[i - 1][1] >= 0.025 * W) and (i == len(blocks) - 1 or blocks[i + 1][0] - b >= 0.025 * W)
        rows = [y for y in range(y0, y1) if any(p.ink[y][a:b])]
        if iso and b - a <= 0.03 * W and rows and 0.008 * H <= rows[-1] - rows[0] + 1 <= 0.03 * H:
            pos = edge_pos((a + b) / 2 / W, rows[0] / H, (rows[-1] + 1) / H)
            if pos != "none":
                return pos
    return "none"


def ocr(bmp):
    """Word boxes in 1000 px page coordinates from tesseract on a 2000 px upsample: [(x0, y0, x1, y1, text, line)]."""
    with tempfile.TemporaryDirectory() as td:
        big = Path(td) / "p.png"
        subprocess.run(["sips", "-s", "format", "png", "--resampleWidth", "2000", str(bmp), "--out", str(big)],
                       check=True, capture_output=True)
        tsv = subprocess.run(["tesseract", str(big), "-", "--psm", "11", "tsv"], capture_output=True, text=True).stdout
        tsv3 = subprocess.run(["tesseract", str(big), "-", "--psm", "3", "tsv"], capture_output=True, text=True).stdout
    words = []
    for ln in tsv3.splitlines()[1:]:
        c = ln.split("\t")
        if len(c) == 12 and c[11].strip() and float(c[10]) >= 30:
            x, y, w, h = (int(v) / 2 for v in c[6:10])
            words.append((x, y, x + w, y + h, c[11].strip(), f"{c[2]}.{c[3]}.{c[4]}"))
    # sparse mode finds isolated labels (chart values, page numbers) that the layout mode drops
    sparse = []
    for ln in tsv.splitlines()[1:]:
        c = ln.split("\t")
        if len(c) == 12 and c[11].strip() and float(c[10]) >= 30:
            x, y, w, h = (int(v) / 2 for v in c[6:10])
            sparse.append((x, y, x + w, y + h, c[11].strip(), f"s{c[2]}.{c[3]}.{c[4]}"))
    return words, sparse


def _solid_runs(get, lo, hi, minlen, skip):
    """Runs along one line of pixels (get(i) -> (r, g, b, L, S)) of one near-constant, non-white colour; a break of up
    to `skip` pixels (a label printed on the bar) is bridged when the same colour resumes."""
    same = lambda q, c: abs(q[0] - c[0]) <= 20 and abs(q[1] - c[1]) <= 20 and abs(q[2] - c[2]) <= 20 and not (
        q[3] >= 235 and q[4] < 25)
    out, i = [], lo
    while i < hi:
        c = get(i)
        if c[3] >= 235 and c[4] < 25:
            i += 1
            continue
        j, n = i, 0
        while j < hi:
            if same(get(j), c):
                j, n = j + 1, n + 1
                continue
            k = next((k for k in range(j + 1, min(hi, j + skip + 1)) if same(get(k), c)), None)
            if k is None:
                break
            j = k
        if j - i >= minlen and n >= 0.8 * (j - i):   # text lines bridge too, but are mostly background
            out.append((i, j, c[:3]))
        i = max(j, i + 1)
    return out


def _group(segs, step):
    """Merge parallel segments (pos, a, b, colour) on adjacent lines with overlapping spans and the same colour."""
    bars = []
    for pos, a, b, c in sorted(segs):
        for br in bars:
            if pos - br["p1"] <= step and min(b, br["b"]) - max(a, br["a"]) > 0.5 * (b - a) and \
                    max(abs(x - y) for x, y in zip(c, br["c"])) <= 24:
                br["p1"], br["a"], br["b"] = pos, min(a, br["a"]), max(b, br["b"])
                break
        else:
            bars.append({"p0": pos, "p1": pos, "a": a, "b": b, "c": c})
    return bars


def chart_bars(p):
    """Bars of bar / column / range charts: solid single-colour rectangles, column bars 0.8-15% of the width and >=5%
    of the height tall, row bars 0.8-5% tall and >=5% wide, row bars only when no other row bar has the same left and right
    edges (banded table rows and cell fills repeat theirs). [(x0, y0, x1, y1, rgb)] in pixels, or [] when fewer than 3."""
    W, H = p.w, p.h
    px = lambda x, y: (p.R[y][x], p.G[y][x], p.B[y][x], p.L[y][x], p.S[y][x])
    y_lo, y_hi = int(0.12 * H), int(0.92 * H)
    vs = [(x, a, b, c) for x in range(0, W, 2)
          for a, b, c in _solid_runs(lambda i: px(x, i), y_lo, y_hi, int(0.05 * H), int(0.02 * H))]
    hs = [(y, a, b, c) for y in range(y_lo, y_hi, 2)
          for a, b, c in _solid_runs(lambda i: px(i, y), 0, W, int(0.05 * W), int(0.02 * W))]
    cols, rows = [], []
    for g in sorted(_group(vs, 2), key=lambda g: g["p0"]):   # slices of one band (cut by its own text) rejoin
        m = next((q for q in cols if g["p0"] - q["p1"] <= 0.012 * W and abs(g["a"] - q["a"]) <= 3 and
                  abs(g["b"] - q["b"]) <= 3 and max(abs(x - y) for x, y in zip(g["c"], q["c"])) <= 24), None)
        if m:
            m["p1"] = g["p1"]
        else:
            cols.append(dict(g))
    cols = [(g["p0"], g["a"], g["p1"] + 2, g["b"], g["c"]) for g in cols if 0.008 * W <= g["p1"] - g["p0"] + 2 <= 0.15 * W]
    for g in _group(hs, 2):
        if 0.008 * H <= g["p1"] - g["p0"] + 2 <= 0.05 * H:
            rows.append((g["a"], g["p0"], g["b"], g["p1"] + 2, g["c"]))
    tol = 0.005 * W
    rows = [r for r in rows if not any(q is not r and abs(q[0] - r[0]) <= tol and abs(q[2] - r[2]) <= tol for q in rows)]
    def edged(b, sides):   # no side continues in the same colour (a slice of a band or panel, or a gradient step)
        x0, y0, x1, y1, c = b
        xm, ym = (x0 + x1) // 2, (y0 + y1) // 2
        pts = {"l": [(x0 - d, ym) for d in (2, 5, 9)], "r": [(x1 - 1 + d, ym) for d in (2, 5, 9)],
               "t": [(xm, y0 - d) for d in (2, 5, 9)], "b": [(xm, y1 - 1 + d) for d in (2, 5, 9)]}
        for x, y in (q for k in sides for q in pts[k]):
            if 0 <= x < W and 0 <= y < H:
                r, g, bb, l, s_ = px(x, y)
                if not (l >= 235 and s_ < 25) and max(abs(r - c[0]), abs(g - c[1]), abs(bb - c[2])) <= 60:
                    return False
        return True
    rows = [b for b in rows if edged(b, "lrtb")]
    cols = [c for c in cols if sum(abs(q[1] - c[1]) <= tol and abs(q[3] - c[3]) <= tol for q in cols) <= 2]
    strong = lambda c: (299 * c[0] + 587 * c[1] + 114 * c[2]) // 1000 < 210 or max(c) - min(c) > 60  # not a pale tint
    uniq = [b for b in cols + rows if strong(b[4])]
    return uniq if len(uniq) >= 3 else []


def _inside(w, b, W, H):
    cx, cy = (w[0] + w[2]) / 2, (w[1] + w[3]) / 2
    return b["x"] * W <= cx <= (b["x"] + b["w"]) * W and b["y"] * H <= cy <= (b["y"] + b["h"]) * H


def alignment(nums):
    """right / centre / left of one table's numeric words, by column (x-overlap groups) and majority."""
    cols = []
    for w in sorted(nums, key=lambda w: w[0]):
        for c in cols:
            if min(c[-1][2], w[2]) - max(c[-1][0], w[0]) > 0:
                c.append(w)
                break
        else:
            cols.append([w])
    votes = []
    for c in cols:
        if len(c) < 3:
            continue
        sd = {"right": statistics.pstdev(w[2] for w in c), "centre": statistics.pstdev((w[0] + w[2]) / 2 for w in c),
              "left": statistics.pstdev(w[0] for w in c)}
        (k1, v1), (_, v2) = sorted(sd.items(), key=lambda kv: kv[1])[:2]
        if v1 < 0.7 * v2 or v2 == 0:
            votes.append(k1)
    return Counter(votes).most_common(1)[0][0] if votes else None


def page_rec(job):
    role, bank, book, pid, src, slide_type = job
    bmp = CACHE / f"{pid.replace('/', '_')}.bmp"
    if not bmp.exists():
        subprocess.run(["sips", "-s", "format", "bmp", "--resampleWidth", "1000", src, "--out", str(bmp)],
                       check=True, capture_output=True)
    p = se.Page(bmp)
    W, H = p.w, p.h
    m = se.measure_page(p)
    rec = {"role": role, "bank": bank, "book": book, "id": pid, "type": slide_type, "content": not (
        slide_type and SKIP_TYPES.search(slide_type)) if role == "F" else True}
    t, body = m.get("title"), m.get("body")
    rec["foot"], rec["contrast"] = serif_features(p, t) if t else (None, None)
    rec["size_ratio"] = t["cap"] / body["cap"] if t and body and body.get("cap") else None
    rec["title_stroke"] = t["stroke"] if t else None
    if role == "E" and not (bank in D3 and book[-6:-2] in ("2025", "2026")):
        return rec   # calibration page for T1 only
    tb = se.measure_table(p, m)
    words, sparse = ocr(bmp)
    if tb.get("tables"):
        mn = tb["main"]
        rec.update(header_fill=mn["header_fill"], header_rule=mn["header_rule"], rows=mn["rows"],
                   rule_eff=mn["header_rule_eff"])
        box = {"x": mn["x"], "y": mn["y"], "w": mn["w"], "h": mn["h"]}
        rec["num_align"] = alignment([w for w in words if NUM.match(w[4]) and _inside(w, box, W, H)])
    # charts
    allw = words + [s for s in sparse if not any(abs(s[0] - w[0]) < 3 and abs(s[1] - w[1]) < 3 for w in words)]
    bars = chart_bars(p)
    if bars:
        box = {"x": max(0, min(b[0] for b in bars) / W - 0.05), "y": max(0, min(b[1] for b in bars) / H - 0.05)}
        box["w"] = min(1, max(b[2] for b in bars) / W + 0.05) - box["x"]
        box["h"] = min(1, max(b[3] for b in bars) / H + 0.05) - box["y"]
        area = Counter()
        for b in bars:
            area[tuple(c // 32 for c in b[4])] += (b[2] - b[0]) * (b[3] - b[1])
        top = [k for k, _ in area.most_common(2)]
        rec["series"] = [[c * 32 + 16 for c in k] for k in (top if len(top) == 2 else top * 2)]
        g = [r for r in m["rules"] if box["y"] <= r["y"] <= box["y"] + box["h"] and
             min(r["x1"], box["x"] + box["w"]) - max(r["x0"], box["x"]) >= 0.5 * box["w"]
             and se._lum(se._rgb(r["color"])) >= 150]
        rec["grid"] = float(len(g) >= 3)
        allw = words + [s for s in sparse if not any(abs(s[0] - w[0]) < 3 and abs(s[1] - w[1]) < 3 for w in words)]
        ns = [w for w in allw if NUM.match(w[4]) and _inside(w, box, W, H)]
        on = [any(b[0] <= (w[0] + w[2]) / 2 <= b[2] and b[1] <= (w[1] + w[3]) / 2 <= b[3] for b in bars) for w in ns]
        rec["label_inside"] = sum(on) / len(on) if len(on) >= 3 else None
        rec["bars"] = len(bars)
    # notes and sources (layout-mode lines)
    lines = defaultdict(list)
    for w in words:
        lines[w[5]].append(w)
    lines = [(min(w[1] for w in ws), " ".join(w[4] for w in sorted(ws, key=lambda w: w[0]))) for ws in lines.values()]
    rec["source"] = any(re.match(r"sources?\s*:", s, re.I) for _, s in lines)
    lab = next((re.match(r"(notes?)\s*:", s, re.I).group(1).lower() for _, s in sorted(lines)
                if re.match(r"notes?\s*:", s, re.I)), None)
    rec["note_label"] = {"note": "Note:", "notes": "Notes:"}.get(lab, "none")
    low = [s for y, s in lines if y >= 0.75 * H]
    par = sum(bool(re.match(r"\(\d{1,2}\)", s)) for s in low)
    bare = sum(bool(re.match(r"\d{1,2}\.?\s+[A-Za-z]", s)) for s in low)
    rec["marker"] = "parens" if par > bare else "bare" if bare else "none"
    # furniture: an OCR'd number alone at a page edge, else a small isolated ink blob there (small page numbers are
    # often misread by OCR at 1000 px)
    pos = "none"
    for w in sparse:
        alone = not any(v is not w and re.search(r"\w", v[4]) and min(v[3], w[3]) > max(v[1], w[1]) and
                        max(v[0] - w[2], w[0] - v[2]) < 0.05 * W for v in sparse)
        if alone and re.fullmatch(r"\d{1,3}", w[4]):
            pos = edge_pos((w[0] + w[2]) / 2 / W, w[1] / H, w[3] / H)
            if pos != "none":
                break
    if pos == "none":
        pos = blob_pos(p)
    rec["page_no"], rec["page_no_pos"] = pos != "none", pos
    rec["conf"] = bool(CONF.search(" ".join(w[4] for w in words + sparse)))
    return rec


def edge_number(bmp):
    """Post hoc (see the write-up): a 1-3 digit token that ends (or, at the left, starts) an OCR line at a page edge,
    so "Investment Banking | 6" and "Barclays Q3 2025 Results | 9" count. Position as edge_pos, else none."""
    W, H = 1000, se.Page(bmp).h
    words, _ = ocr(bmp)
    lines = defaultdict(list)
    for w in words:
        lines[w[5]].append(w)
    for ws in lines.values():
        ws.sort(key=lambda w: w[0])
        for w, side in ((ws[-1], "r"), (ws[0], "l")):
            cx = (w[0] + w[2]) / 2 / W
            if re.fullmatch(r"\d{1,3}", w[4]) and (cx >= 0.85 if side == "r" else cx <= 0.15):
                pos = edge_pos(cx, w[1] / H, w[3] / H)
                if pos != "none":
                    return pos
    return "none"


def _furn(job):
    rid, bmp = job
    try:
        return rid, edge_number(bmp)
    except Exception as e:  # reported, not fatal
        return rid, None


def furniture():
    cache = OUT / "pages.json"
    P = json.loads(cache.read_text())["pages"]
    jobs = [(r["id"], str(CACHE / f"{r['id'].replace('/', '_')}.bmp")) for r in P
            if "source" in r and "error" not in r]
    with ProcessPoolExecutor(8) as ex:
        got = dict(ex.map(_furn, jobs, chunksize=4))
    for r in P:
        if r["id"] in got and got[r["id"]] is not None:
            pos = got[r["id"]] if got[r["id"]] != "none" else r["page_no_pos"]
            r["page_no2"], r["page_no_pos2"] = pos != "none", pos
    cache.write_text(json.dumps({"pages": P}))


def safe_rec(job):
    try:
        return page_rec(job)
    except Exception as e:  # a broken page is reported, not fatal
        return {"role": job[0], "bank": job[1], "book": job[2], "id": job[3], "error": repr(e)}


def native_titles(pdf):
    """{page index: (font, serif)} of the largest span in the top 30% (PyMuPDF; rotation applied)."""
    import fitz
    out = {}
    with fitz.open(pdf) as doc:
        for i, pg in enumerate(doc):
            best = None
            for blk in pg.get_text("dict")["blocks"]:
                for ln in blk.get("lines", []):
                    for sp in ln["spans"]:
                        r = fitz.Rect(sp["bbox"]) * pg.rotation_matrix
                        if r.y1 <= 0.3 * pg.rect.height and sum(ch.isalpha() for ch in sp["text"]) >= 3 \
                                and (best is None or sp["size"] > best["size"]):
                            best = sp
            if best:
                out[i + 1] = (best["font"], is_serif(best["font"]))
    return out


def measure(corpus: Path):
    OUT.mkdir(exist_ok=True), CACHE.mkdir(exist_ok=True)
    jobs, labels = [], {}
    for d in sorted((TC / "png").iterdir()):
        bank, _, q = d.name.split("-")
        pngs = sorted(d.glob("p-*.png"))
        labels[d.name] = native_titles(corpus / "research/vintage-panel/raw" / f"{d.name}.pdf")
        for k in range(2, len(pngs), 2):   # pages 3, 5, 7, ...
            jobs.append(("E", bank, d.name, f"{d.name}/{k + 1}", str(pngs[k]), None))
    by = defaultdict(list)
    for j in sorted(corpus.glob("edgar/*/*/*.json")):
        try:
            dd = json.loads(j.read_text())
        except (ValueError, OSError):
            continue
        raw = (dd.get("bank") or "") if isinstance(dd, dict) else ""
        if re.search(r"[;&/,]| and ", raw) or not norm_bank(raw) or not j.with_suffix(".jpg").exists():
            continue
        by[norm_bank(raw)].append((j, dd.get("slide_type") or ""))
    for adv, pages in by.items():
        if sum(1 for _, st in pages if not (st and SKIP_TYPES.search(st))) < 10:
            continue
        step = max(1, len(pages) / 60)
        for j, st in [pages[int(i * step)] for i in range(min(60, len(pages)))]:
            jobs.append(("F", adv, f"{j.parts[-3]}/{j.parts[-2]}", f"{j.parts[-3]}/{j.parts[-2]}/{j.stem}",
                         str(j.with_suffix(".jpg")), st))
    print(len(jobs), "pages", flush=True)
    cache = OUT / "pages.json"
    done = {r["id"]: r for r in json.loads(cache.read_text())["pages"]} if cache.exists() else {}
    todo = [j for j in jobs if j[3] not in done]
    with ProcessPoolExecutor(8) as ex:
        for i, r in enumerate(ex.map(safe_rec, todo, chunksize=4)):
            done[r["id"]] = r
            if i % 200 == 0:
                print(i, "/", len(todo), flush=True)
    for r in done.values():
        if r["role"] == "E":
            stem, n = r["id"].split("/")
            lab = labels.get(stem, {}).get(int(n))
            r["native_font"], r["native_serif"] = lab if lab else (None, None)
    cache.write_text(json.dumps({"pages": list(done.values())}))


# ---------------------------------------------------------------- analysis

FIELDS = {  # name: (group, kind, accessor)
    "T1 family (serif share)": ("T", "cont", lambda r: r.get("serif")),
    "T2 title/body size ratio": ("T", "cont", lambda r: r.get("size_ratio")),
    "T3 title weight": ("T", "cont", lambda r: r.get("title_stroke")),
    "B1 header fill": ("B", "cat", lambda r: r.get("header_fill")),
    "B2 header rule": ("B", "cat", lambda r: r.get("header_rule")),
    "B3 body rows": ("B", "cat", lambda r: r.get("rows")),
    "B4 header rule weight": ("B", "cont", lambda r: r.get("rule_eff")),
    "B5 number alignment": ("B", "cat", lambda r: r.get("num_align")),
    "C1 series colours": ("C", "colour", lambda r: r.get("series")),
    "C2 gridlines": ("C", "share", lambda r: r.get("grid")),
    "C3 labels on fill": ("C", "share", lambda r: r.get("label_inside")),
    "N1 source line": ("N", "share", lambda r: float(r["source"]) if r["content"] else None),
    "N2 note label": ("N", "cat", lambda r: r["note_label"] if r["content"] else None),
    "N3 footnote marker": ("N", "cat", lambda r: r["marker"] if r["content"] else None),
    "P1 page number": ("P", "share", lambda r: float(r["page_no"])),
    "P2 page number position": ("P", "cat", lambda r: r["page_no_pos"]),
    "P1b page number (post hoc)": ("P", "share", lambda r: float(r["page_no2"]) if "page_no2" in r else None),
    "P2b page number position (post hoc)": ("P", "cat", lambda r: r.get("page_no_pos2")),
    "P3 confidentiality marker": ("P", "share", lambda r: float(r["conf"])),
}


def cell(pages, f):
    kind, get = FIELDS[f][1], FIELDS[f][2]
    v = [get(r) for r in pages if (r["content"] or f.startswith("P")) and get(r) is not None]
    if len(v) < 5:
        return None
    if kind == "cont":
        return statistics.median(v)
    if kind == "share":   # protocol: a share of pages (or of labels), so the mean, not the median of 0/1 values
        return sum(v) / len(v)
    if kind == "cat":
        return Counter(v).most_common(1)[0][0]
    return [[statistics.median(c[k][i] for c in v) for i in range(3)] for k in range(2)]


def diff(a, b, kind):
    if kind == "cat":
        return a != b
    if kind == "colour":
        return sum(sum((x - y) ** 2 for x, y in zip(a[k], b[k])) ** .5 / 441.7 for k in range(2)) / 2
    return abs(a - b)


def analyse():
    P = [r for r in json.loads((OUT / "pages.json").read_text())["pages"] if "error" not in r]
    # T1 calibration on all earnings pages with a native title label
    lab = [r for r in P if r["role"] == "E" and r.get("native_serif") is not None and r.get("foot") is not None]
    pos = [r["foot"] for r in lab if r["native_serif"]]
    neg = [r["foot"] for r in lab if not r["native_serif"]]
    auc = fd.auc(pos, neg) if pos and neg else None
    cpos = [r["contrast"] for r in lab if r["native_serif"] and r.get("contrast")]
    cneg = [r["contrast"] for r in lab if not r["native_serif"] and r.get("contrast")]
    thr = max(sorted({r["foot"] for r in lab}), key=lambda t: sum(v >= t for v in pos) / len(pos) - sum(
        v >= t for v in neg) / len(neg)) if pos and neg else None
    calib = {"pages": len(lab), "serif": len(pos), "sans": len(neg), "auc_foot": auc, "threshold": thr,
             "auc_contrast": fd.auc(cpos, cneg) if cpos and cneg else None,
             "fonts": Counter(re.sub(r"^[A-Z]{6}\+", "", r["native_font"]) for r in lab).most_common(40)}
    t1_ok = auc is not None and auc >= 0.75
    for r in P:
        r["serif"] = (float(r["foot"] >= thr) if r.get("foot") is not None else None) if t1_ok else None
    E = defaultdict(list)
    F = defaultdict(list)
    for r in P:
        if r["role"] == "E" and r["bank"] in D3 and r["book"][-6:-2] in ("2025", "2026"):
            E[r["bank"]].append(r)
        elif r["role"] == "F":
            F[r["bank"]].append(r)
    res = {"calibration": calib, "t1_testable": t1_ok, "pages_E": {b: len(v) for b, v in E.items()},
           "pages_F": {b: len(v) for b, v in F.items()}, "fields": {}}
    for f, (grp, kind, _) in FIELDS.items():
        if f.startswith("T1") and not t1_ok:
            res["fields"][f] = {"verdict": "untestable from pixels"}
            continue
        fc = {a: cell(ps, f) for a, ps in F.items()}
        fc = {a: v for a, v in fc.items() if v is not None}
        ec = {b: cell(E[b], f) for b in D3}
        pairs = [diff(fc[x], fc[y], kind) for x, y in itertools.combinations(sorted(fc), 2)]
        spread = statistics.median(pairs) if pairs and kind != "cat" else None
        agree = 1 - sum(pairs) / len(pairs) if pairs and kind == "cat" else None
        ok = lambda e, fv: (not diff(e, fv, kind)) if kind == "cat" else diff(e, fv, kind) < spread
        per, cross = {}, []
        for b, adv in D3.items():
            if ec[b] is None or adv not in fc:
                per[b] = None
                continue
            per[b] = ok(ec[b], fc[adv])
            cross += [ok(ec[b], fc[D3[o]]) for o in D3 if o != b and D3[o] in fc]
        got = [v for v in per.values() if v is not None]
        rate = sum(got) / len(got) if got else None
        crate = sum(cross) / len(cross) if cross else None
        if len(got) < 3:
            v = "untestable"
        elif kind == "cat" and agree >= 0.6:
            v = "uninformative"
        elif sum(got) >= 4 and (crate is None or rate > crate):
            v = "transfers"
        elif sum(got) >= 3:
            v = "partial"
        else:
            v = "does not transfer"
        res["fields"][f] = {"group": grp, "kind": kind, "E": ec, "F": {b: fc.get(a) for b, a in D3.items()},
                            "spread": spread, "f_agreement": agree, "pass": per, "passed": sum(got), "of": len(got),
                            "cross_rate": crate, "verdict": v,
                            "f_ref": {a: fc[a] for a in fc if a not in D3.values()}}
    (OUT / "results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(calib, default=str)[:600])
    for f, x in res["fields"].items():
        print(f"{f:28s} {x['verdict']:18s} {x.get('passed')}/{x.get('of')} cross={x.get('cross_rate')} "
              f"spread={x.get('spread')} agree={x.get('f_agreement')}")


if __name__ == "__main__":
    assert is_serif("ABCDEF+GSSerif-Light") and not is_serif("Arial-BoldMT") and not is_serif("MicrosoftSansSerif")
    assert alignment([(10, 0, 40, 5, "1"), (20, 10, 40, 15, "1"), (25, 20, 40, 25, "1")]) == "right"
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["measure", "furniture", "analyse"])
    ap.add_argument("--corpus", type=Path)
    a = ap.parse_args()
    {"measure": lambda: measure(a.corpus), "furniture": furniture, "analyse": analyse}[a.cmd]()
