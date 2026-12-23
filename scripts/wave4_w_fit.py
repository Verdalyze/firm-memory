"""Wave 4 W: fit calibration (docs/research/protocols/W-fit-calibration.md). Where does our fit model reserve more
room than the bank's own page uses? Reuses wave 4 Q's 20 transcribed specs; no model call.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
      uv run python scripts/wave4_w_fit.py faces            # advance widths as LibreOffice draws them, bold included
    ... real [KEY ...]         # the real page's main table from pixels: type, pitch, column gaps, string widths
    ... budget                 # our reserve against the real page, item by item (waterfall)
    ... render before|after [KEY ...] ; score ; sheet ; holdout ; frames
"""
import json
import re
import subprocess
import sys
from pathlib import Path
from statistics import median

import wave4_q_teardown as q
from firm_memory import collide, house
from firm_memory import compose as cp
from firm_memory import render_pptx as rp

OUT = Path(str(Path(__file__).resolve().parents[2]) + "/firm-memory-wave4-w")
CHARS = [chr(c) for c in range(33, 127)]


# --- advance widths as drawn ----------------------------------------------------------------------------------
def words(pdf):
    """[(page, x0, y0, x1, y1, text)] in PDF points (pdftotext -bbox: advance boxes, not ink)."""
    xml = subprocess.run(["pdftotext", "-bbox", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    out, page = [], 0
    for m in re.finditer(r'<page |<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', xml):
        if m.group(0) == "<page ":
            page += 1
        else:
            out.append((page, *map(float, m.groups()[:4]), m.group(5)))
    return out


def faces(names=None):
    """Each face's advance widths (1/1000 em, ASCII 32..126), regular and bold, read back from LibreOffice's own PDF
    of 30 repeats of each character, each followed by an H (a character repeated kerns against itself: Arial "11"
    closes up 74/1000 em), at 10 pt. Variable fonts and synthetic bolds come out as they are drawn."""
    reps, pt, per = 30, 8, 30
    res = {}
    for face in names or sorted(set(rp._FACES) - {"Liberation Sans", "Helvetica"}):
        saved = rp.THEME
        rp.THEME = {**saved, "font": face}
        try:
            slides = []
            jobs = [(c, b) for b in (False, True) for c in ["HH"] + CHARS + ["sp"]]
            for i in range(0, len(jobs), per):
                s = rp._Slide(rp.H)
                for k, (c, b) in enumerate(jobs[i:i + per]):
                    txt = (c + "H") * reps if c not in ("sp", "HH") else "H" * reps if c == "HH" else "x" + "\u00a0" * reps + "x"  # a no-break space keeps one word
                    rp.text(s, f"{c}{b}", 0.3 * rp.EMU_IN, (0.2 + 0.22 * k) * rp.EMU_IN, 12 * rp.EMU_IN, 0.2 * rp.EMU_IN, [txt], pt, bold=b)
                slides.append(rp.slide_xml(s))
            rp.write_package(slides, {}, rp.H, OUT / "faces" / f"{face}.pptx")
        finally:
            rp.THEME = saved
        ws = words(rp.to_pdf(OUT / "faces" / f"{face}.pptx", OUT / "faces"))
        fonts = subprocess.run(["pdffonts", str(OUT / "faces" / f"{face}.pdf")], capture_output=True, text=True).stdout.split("\n")[2:]
        if len(ws) != len(jobs) + 2:  # the space line reads as two words, "x" and "x"
            print(face, "word count", len(ws), "expected", len(jobs) + 2, "- skipped")
            continue
        adv, it = {}, iter(ws)
        for c, b in jobs:
            w = next(it)
            adv[(c, b)] = (next(it)[1] - w[3] if c == "sp" else w[3] - w[1]) / pt * 1000
        for b in (False, True):
            hh = adv[("HH", b)]
            tab = [round(adv[("sp", b)] / reps)] + [round((adv[(c, b)] - hh) / reps) for c in CHARS]
            res[face + (" Bold" if b else "")] = tab
        reg, bold, old = res[face], res[face + " Bold"], rp._FACES[face]["w"]
        dig = sum(bold[16:26]) / sum(reg[16:26])
        let = sum(bold[65:91]) / sum(reg[65:91])
        print(f"{face:12} drawn as {[f.split()[0] for f in fonts if f.strip()]}; table vs drawn regular: max diff "
              f"{max(abs(a - b) for a, b in zip(reg, old))}/1000 em; bold/regular digits {dig:.3f}, lower case {let:.3f}, "
              f"upper {sum(bold[33:59]) / sum(reg[33:59]):.3f} (model: 1.08)")
    (OUT / "faces.json").write_text(json.dumps(res))
    for k, v in res.items():
        print(f'    "{k}": "{" ".join(map(str, v))}"')


# --- the real page's main table, from pixels ----------------------------------------------------------------------
WINDOW = {  # key: (x0, y0, x1, y1) shares of the page: the body rows of the page's main table, set by eye
    "GS-DCF": (0.04, 0.295, 0.965, 0.69), "CITI-DCF": (0.02, 0.185, 0.99, 0.585), "JPM-DCF": (0.045, 0.222, 0.96, 0.685),
    "EV-DCF": (0.04, 0.245, 0.97, 0.535), "MS-PREC": (0.28, 0.305, 0.955, 0.63), "MS-DCF": (0.283, 0.277, 0.99, 0.468),
    "JPM-COMPS": (0.10, 0.275, 0.96, 0.86), "CV-COMPS": (0.10, 0.31, 0.92, 0.865), "KR-COMPS": (0.06, 0.318, 0.94, 0.525),
    "CV-DCF": (0.10, 0.268, 0.91, 0.70), "CV-PREC": (0.06, 0.215, 0.96, 0.44), "MO-PREM": (0.045, 0.352, 0.95, 0.605),
    "EV-PREM": (0.045, 0.545, 0.96, 0.82), "MO-DCF": (0.04, 0.163, 0.96, 0.558)}


def units(txt, bold=False, face="Arial"):
    """Advance of `txt` in em (the face's own table; bold from the measured bold table when there is one)."""
    tab = (rp._FACES_BOLD.get(face) if bold and hasattr(rp, "_FACES_BOLD") else None) or rp._FACES.get(face, rp._FACES["Arial"])["w"]
    return sum(tab[ord(c) - 32] if 32 <= ord(c) <= 126 else 600 for c in txt) / 1000


def panels_of(sl):
    return (sl.get("panels") or []) + ((sl.get("side") or {}).get("panels") or []) + ((sl.get("below") or {}).get("panels") or [])


GRID_WINDOW = {"MO-DCF": (0.062, 0.712, 0.34, 0.885), "GS-DCF": (0.08, 0.80, 0.31, 0.915), "CV-DCF": (0.17, 0.765, 0.40, 0.84)}


def real_table(key, window=None, grid=False):
    """The real page's largest evenly pitched block of text lines and its columns (ink clusters), matched to the
    spec table with as many columns. Sizes in px; "em" is the Arial em at which the spec's own numbers are as wide as
    the page prints them (the size our renderer would have to set to match the page's widths)."""
    from firm_memory import style_extract as se
    pg = se.Page(q.OUT / key / "real.jpg")
    W, H = pg.w, pg.h
    fx0, fy0, fx1, fy1 = window or WINDOW.get(key, (0.0, 0.10, 1.0, 0.95))
    x0, x1, y0, y1 = int(fx0 * W), int(fx1 * W), int(fy0 * H), int(fy1 * H)
    prof = [sum(pg.ink[y][x0:x1]) for y in range(y0, y1)]
    rows = [y for y, v in zip(range(y0, y1), prof) if 0 < v < 0.5 * (x1 - x0)]  # a rule or a filled band is not text
    text = [v if v < 0.5 * (x1 - x0) else 0 for v in prof]
    mean = sum(text) / len(text)
    ac = {lag: sum((a - mean) * (b - mean) for a, b in zip(text, text[lag:])) / (len(text) - lag)
          for lag in range(max(4, int(0.006 * H)), int(0.06 * H))}
    top = max(ac.values())
    lag = min(k for k, v in ac.items() if v >= 0.6 * top and v >= ac.get(k - 1, v) and v >= ac.get(k + 1, v))
    # refine: the same peak at 5 and 10 pitches gives the pitch to a fraction of a pixel
    far = [k for k in (10 * lag, 5 * lag) if k + lag < len(text) // 2]
    pitch = lag
    for k in far[:1]:
        win = {j: sum((a - mean) * (b - mean) for a, b in zip(text, text[j:])) for j in range(k - lag // 2, k + lag // 2 + 1)}
        pitch = max(win, key=win.get) / (k // lag)
    lines = [r for r in pg.runs(y0, y1, x0, x1, floor=0.004) if 0.005 * H <= r[1] - r[0] <= 0.9 * pitch]
    caps = [se._line(pg, a, b_, x0, x1)["cap"] for a, b_, _ in lines]
    cap = median(caps) if caps else None
    grp = [(y0, y1, 0)]
    nlines = round((rows[-1] - rows[0]) / pitch) + 1 if rows else 0
    col = [sum(pg.ink[y][x] for y in rows) for x in range(x0, x1)]
    col = [c if c < 0.8 * len(rows) else 0 for c in col]  # a vertical rule is not text
    gap, clusters, x = max(4, round(0.006 * W)), [], 0
    while x < len(col):
        if col[x]:
            e, last = x, x
            while e < len(col) and e - last <= gap:
                if col[e]:
                    last = e
                e += 1
            clusters.append((x0 + x, x0 + last + 1))
            x = e
        else:
            x += 1
    spec = json.loads((q.OUT / key / "spec.json").read_text())
    tabs = [p for p in panels_of(spec["slides"][0]) if p["kind"] == "table"]
    if grid:  # a sensitivity grid read as a table: its row labels are the first column
        tabs = [{"columns": [""] + p["columns"], "rows": [{"cells": [r["label"]] + r["cells"]} for r in p["rows"]]}
                for p in panels_of(spec["slides"][0]) if p["kind"] == "grid"][:1]
    out = {"key": key, "size": (W, H), "lines": nlines, "pitch": pitch, "cap": cap, "y": (y0, y1),
           "clusters": clusters, "spec_tables": [(len(p["rows"]), len(p["columns"])) for p in tabs]}
    cand = [p for p in tabs if len(p["columns"]) == len(clusters)]
    if not cand:
        return out
    p = min(cand, key=lambda p: abs(len(p["rows"]) - nlines))
    bold = lambda r: r.get("style") in ("subtotal", "highlight")
    widest = [max((units(r["cells"][j], bold(r)) for r in p["rows"]), default=0) for j in range(len(clusters))]
    ems = [(b - a) / (u - 0.08) for (a, b), u in list(zip(clusters, widest))[1:] if u >= 1.4]
    if not ems:
        return out
    em = median(ems)
    gaps = [(b[0] - a[1]) / em for a, b in zip(clusters, clusters[1:])]
    out.update(matched=(len(p["rows"]), len(p["columns"])), em=em, em_spread=(min(ems) / em, max(ems) / em),
               cap_em=cap / em if cap else None, pitch_em=pitch / em, gaps_em=gaps, gap_min=min(gaps), gap_med=median(gaps),
               label_share=(clusters[0][1] - clusters[0][0]) / (clusters[-1][1] - clusters[0][0]),
               label_em=(clusters[0][1] - clusters[0][0]) / em, label_units=widest[0],
               table_w=(clusters[-1][1] - clusters[0][0]) / W, type_h=em / H)
    return out


def real(keys=None):
    res = {}
    for key in keys or q.PAGES:
        r = res[key] = real_table(key)
        f = lambda v: "  -  " if v is None else f"{v:5.2f}"
        print(f"{key:10} lines {r.get('lines', 0):2d} clusters {len(r.get('clusters', [])):2d} spec {r.get('spec_tables')} matched {r.get('matched')}"
              + (f" em {r['em']:.1f}px ({r['em_spread'][0]:.2f}-{r['em_spread'][1]:.2f}) cap/em {f(r['cap_em'])} pitch/em {f(r['pitch_em'])} "
                 f"gap min {f(r['gap_min'])} med {f(r['gap_med'])} label {f(r['label_em'])}em for {f(r['label_units'])} type {r['type_h']:.4f}H" if "em" in r else ""))
    for key, win in GRID_WINDOW.items():
        g = real_table(key, win, grid=True)
        if "em" in g and "em" in res.get(key, {}):
            res[key]["grid_type"] = g["em"] / res[key]["em"]
            print(f"{key:10} grid type / table type {res[key]['grid_type']:.2f} (grid em {g['em']:.1f}px, spread {g['em_spread'][0]:.2f}-{g['em_spread'][1]:.2f})")
        else:
            print(f"{key:10} grid not measured: clusters {len(g.get('clusters', []))}")
    if not keys:
        (OUT / "real.json").write_text(json.dumps(res, indent=1))


# --- our reserve, item by item ------------------------------------------------------------------------------------
TMP = OUT / "tmp"
ITEMS = ["widths", "pad", "air", "pitch", "continue", "mixed", "lines"]
# wave 3 N: the faces these banks set their pages in (auto profiles say Arial)
HOUSE_FACE = {"CV": {"title": "Gill Sans MT", "body": "Gill Sans MT", "render_substitute": "Cabin", "width_scale": 1.03},
              "KR": {"title": "Nunito Sans", "body": "Nunito Sans"}}


def spec_of(key):
    spec = json.loads((q.OUT / key / "spec.json").read_text())
    return {"spec": 2, "deck": dict(spec.get("deck") or {}, firm=house.FIRM), "slides": spec["slides"], "receipts": []}


def house_pt(prof, size):
    return round(prof["body"]["size"] * rp.W * size[1] / size[0] / rp.PT * 2) / 2


def measured():
    f = OUT / "real.json"
    return json.loads(f.read_text()) if f.exists() else {}


def calibrated(key, items=ITEMS, base=None):
    """Q's fixed profile for the page with the named calibration items on. widths: bold tables and 2% headroom;
    pad: cell padding at half this page's smallest printed column gap (never more than the default); air: the fixed
    allowances scaled to the type (body pt / 9, at most 1); pitch: this page's own row pitch where it is tighter than
    the profile's, down to 1.0 em; lines: body cells wrap only if the real page wraps a label; notes: notes type
    may shrink to 5 pt and take up to 16% of the page as before."""
    prof = base or q.fixes(key)
    size = house.size_of(q.OUT / key / "real.jpg")
    pt = house_pt(prof, size)
    real = measured().get(key) or {}
    cal = {"headroom": 1.02} if "widths" in items else {"headroom": 1.05, "bold": False}
    prof = json.loads(json.dumps(prof))
    if "widths" in items and key.split("-")[0] in HOUSE_FACE:
        prof["font"] = HOUSE_FACE[key.split("-")[0]]
    if "continue" in items:
        cal["continue"] = True
    if "mixed" in items:
        cal["mixed"] = 0.7
    if "pad" in items and real.get("gap_min"):
        default = 0.09 * 72 / pt  # 0.05 in margin + half the 0.08 in allowance, in em of the house type
        cal["pad"] = min(default, real["gap_min"] / 2)
    if "air" in items:
        cal["air"] = "type"
    if "pitch" in items:
        cal["tight"] = 1.0
        if real.get("pitch_em") and real["pitch_em"] < prof["body"]["row_pitch"]:
            prof = json.loads(json.dumps(prof))
            prof["body"]["row_pitch"] = max(1.0, round(real["pitch_em"], 3))
    if "lines" in items:
        t = json.loads((q.OUT / key / "spec.json").read_text())
        if t.get("wrapped_labels") == 0:
            cal["cell_lines"] = 1
    prof = json.loads(json.dumps(prof))
    prof["fit"] = {**(prof.get("fit") or {}), "calib": cal}
    return prof


def draw(key, prof, out=None, floor=0.4):
    """(share of the house body size the page draws at, scale of the profile it needed, error): type may shrink to
    `floor` of the house size inside the renderer; a page that still raises is retried at Q's profile scales."""
    spec, size = spec_of(key), house.size_of(q.OUT / key / "real.jpg")
    lay = spec["slides"][0].get("layout")
    opts = [{}, {"horizontal_bands": True}] if lay == "football_field" else [{}, {"column_fallback": True}] if lay == "tables" else [{}]
    hp, err = house_pt(prof, size), None
    TMP.mkdir(parents=True, exist_ok=True)
    for scale in (1.0, 0.9, 0.8, 0.7, 0.6, 0.5):
        pr = json.loads(json.dumps(prof))
        pr["body"]["size"] = prof["body"]["size"] * scale
        if floor is not None:
            pr["fit"] = {**(pr.get("fit") or {}), "body": floor / scale}
        for o in opts:
            rp._USED.clear()
            try:
                rp.render(spec, out or TMP / f"{key}.pptx", size, style=pr, **o)
            except (ValueError, KeyError, TypeError, IndexError, ZeroDivisionError, AttributeError) as e:
                err = err or f"{type(e).__name__}: {str(e)[:160]}"
                continue
            used = rp._USED or [house_pt(pr, size)]
            return max(used) / hp, scale, o, err, min(used) / hp
    return None, None, None, err, None


def _wf(key):
    b, a = draw(key, q.profile_of(key)), draw(key, q.fixes(key))
    both = lambda r: (r[0], r[4])
    return key, {"before": both(b), "after": both(a), "err": a[3],
                 "cum": [both(draw(key, calibrated(key, ITEMS[:i + 1]))) for i in range(len(ITEMS))],
                 "alone": [both(draw(key, calibrated(key, [it]))) for it in ITEMS]}


def waterfall(keys=None):
    """Share of the house type the page's main table draws at (and, after the slash where it differs, its smallest
    panel) with the items switched on one after another, and each alone on top of Q's fixes."""
    import multiprocessing
    f = lambda v: "  --  " if v[0] is None else f"{v[0]:.2f}" + (f"/{v[1]:.2f}"[:4] if v[1] < v[0] - 0.01 else "    ")
    print(f"{'key':10} {'Q-bef':>8} {'Q-aft':>8} | then: " + " ".join(f"{i:>8}" for i in ITEMS) + " | alone: " + " ".join(f"{i:>8}" for i in ITEMS))
    with multiprocessing.Pool(10) as pool:
        res = dict(pool.map(_wf, keys or list(q.PAGES)))
    for key, row in res.items():
        print(f"{key:10} {f(row['before']):>8} {f(row['after']):>8} |       " + " ".join(f"{f(v):>8}" for v in row["cum"])
              + " |        " + " ".join(f"{f(v):>8}" for v in row["alone"]) + f"   {(row['err'] or '')[:60]}")
    if not keys:
        (OUT / "waterfall.json").write_text(json.dumps(res, indent=1))


def vbudget(key, prof, share=1.0):
    """The page's vertical budget in our renderer at `share` of the house body size, as shares of the page height:
    title block, notes block, gaps between panel rows, and each panel row's least height (found on scratch slides)
    with its own parts for tables (title, spanner, header, rows). None for a panel row that cannot be drawn at all.
    Pages with a side column are budgeted without it (their rows only)."""
    spec, size = spec_of(key), house.size_of(q.OUT / key / "real.jpg")
    sl = spec["slides"][0]
    h = round(rp.W * size[1] / size[0])
    if sl.get("layout") != "tables" or not sl.get("panels"):
        return None
    with rp._RENDER_LOCK:
        saved = rp._use_style(prof, h)
        try:
            pt = round(rp.BODY_PT * share * 2) / 2
            s = rp._Slide(h)
            s.deck, s.v2 = spec["deck"], True
            top = rp._header(s, sl)
            notes_top = rp._notes(s, sl)
            bottom = notes_top - (0 if rp.STYLE["body"].get("justify") else 0.12 * rp.EMU_IN * rp._AIR)
            groups = {}
            for p in (rp._continued(sl["panels"]) if rp._CONT else sl["panels"]):
                groups.setdefault(p.get("row", 1), []).append(p)
            groups = [groups[k] for k in sorted(groups)]
            gap, vgap = 0.3 * rp.EMU_IN * rp._AIR, 0.18 * rp.EMU_IN * rp._AIR
            rows = []
            with rp._type_cap(pt, exact=True):
                for g in groups:
                    def one(t, y0, y1, g=g):
                        need = [p["width"] for p in g] if all("width" in p for p in g) else [rp._need(p) for p in g]
                        avail, x = rp.CW - gap * (len(g) - 1), rp.MX
                        for p, n in zip(g, need):
                            w = avail * n / sum(need)
                            by = rp._panel_title(t, p, x, y0, w)
                            rp._draw_panel(t, p, x, by, w, y1 - by, True)
                            x += w + gap
                    least = rp._least(s, one, 3 * h)
                    tall = max(g, key=lambda p: len(p.get("rows", [])))
                    lines = len(tall.get("rows", [])) + (2 if tall["kind"] == "grid" else 0)
                    rows.append({"kinds": [f"{p['kind']}{len(p.get('rows', []))}x{len(p.get('columns', []))}" for p in g],
                                 "least": least / h if least else None,
                                 "rows_pitch": lines * rp.STYLE["body"]["row_pitch"] * pt * rp.PT / h})
            return {"pt": pt, "title": top / h, "notes": 1 - notes_top / h, "below_body": (notes_top - bottom) / h,
                    "avail": (bottom - top) / h, "vgaps": vgap * (len(groups) - 1) / h, "rows": rows,
                    "need": (sum(r["least"] or 9 for r in rows) + vgap * (len(groups) - 1) / h)}
        except ValueError as e:
            return {"error": str(e)[:100]}
        finally:
            rp.__dict__.update(saved)


def budget(keys=None, arm="after"):
    real = measured()
    for key in keys or q.PAGES:
        prof = ARMS[arm](key)
        b = vbudget(key, prof)
        if not b or "error" in b:
            print(f"{key:10} {b}")
            continue
        r = real.get(key) or {}
        rr = f"real table: {r['matched'][0]} rows x pitch = {r['matched'][0] * r['pitch'] / r['size'][1]:.3f}, type {r['type_h']:.4f}H ({r['type_h'] / prof['body']['size']:.2f} of house)" if r.get("em") else ""
        print(f"{key:10} at {b['pt']}pt: title {b['title']:.3f} + notes {b['notes']:.3f} + air {b['below_body']:.3f} -> body {b['avail']:.3f}; need {b['need']:.3f} "
              f"= gaps {b['vgaps']:.3f} + " + " + ".join(f"{r_['least'] if r_['least'] is None else round(r_['least'], 3)} [{','.join(r_['kinds'])}; rows x pitch {r_['rows_pitch']:.3f}]" for r_ in b["rows"]) + f"   {rr}")


# --- checks on a drawn page ----------------------------------------------------------------------------------------
import xml.etree.ElementTree as ET
import zipfile

_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
TOL = 1.005  # the calibrated model may under-estimate a drawn line by half a percent


def _paras(body, subs):
    """[(text, pt, bold, face drawn, indent EMU, exact line em or None)] of a txBody."""
    out = []
    for p in body.findall(f"{_A}p"):
        runs = p.findall(f"{_A}r")
        if not runs:
            continue
        rpr, ppr = runs[0].find(f"{_A}rPr"), p.find(f"{_A}pPr")
        face = rpr.find(f"{_A}latin").get("typeface")
        pt = int(rpr.get("sz")) / 100
        exact = ppr.find(f"{_A}lnSpc/{_A}spcPts")
        out.append(("".join(r.findtext(f"{_A}t") or "" for r in runs).replace("\u00a0", " ").strip(), pt, rpr.get("b") == "1",
                    subs.get(face, face), int(ppr.get("marL", 0)) + int(ppr.get("marR", 0)),
                    int(exact.get("val")) / 100 / pt if exact is not None else None))
    return out


def overflow(pptx):
    """Lines of the first slide that LibreOffice would draw wider than their box or cell (so it would wrap them and
    grow the row), and table rows shorter than their lines: [(what, text, drawn / available)]. Widths are the faces'
    own advance sums (regular and bold tables, no headroom)."""
    with zipfile.ZipFile(pptx) as z:
        tree = ET.fromstring(z.read("ppt/slides/slide1.xml"))
    subs = rp.render_substitutes(pptx) or {}
    line_em = lambda face: min(rp._FACES.get(face, rp._FACES["Arial"])["line"], 1.2)
    bad = []
    for sp in tree.iter(f"{_P}sp"):
        body = sp.find(f"{_P}txBody")
        ext = sp.find(f"{_P}spPr/{_A}xfrm/{_A}ext")
        if body is None or ext is None:
            continue
        vert = body.find(f"{_A}bodyPr").get("vert")
        avail = int(ext.get("cy" if vert else "cx"))
        for txt, pt, bold, face, ind, _ in _paras(body, subs):
            w = units(txt, bold, face) * pt * rp.PT
            if len(txt) > 1 and w > (avail - ind) * TOL:  # a single glyph (a bullet mark) cannot wrap
                bad.append(("box " + sp.find(f".//{_P}cNvPr").get("name")[:30], txt[:40], round(w / max(avail - ind, 1), 3)))
    for tbl in tree.iter(f"{_A}tbl"):
        cols = [int(c.get("w")) for c in tbl.findall(f"{_A}tblGrid/{_A}gridCol")]
        for tr in tbl.findall(f"{_A}tr"):
            need = 0
            for j, tc in enumerate(tr.findall(f"{_A}tc")):
                if tc.get("hMerge"):
                    continue
                cw = sum(cols[j:j + int(tc.get("gridSpan", 1))])
                pr = tc.find(f"{_A}tcPr")
                mx, my = int(pr.get("marL", 91440)) + int(pr.get("marR", 91440)), int(pr.get("marT", 45720)) + int(pr.get("marB", 45720))
                ps = _paras(tc.find(f"{_A}txBody"), subs)
                for txt, pt, bold, face, ind, _ in ps:
                    w = units(txt, bold, face) * pt * rp.PT
                    if txt and w > (cw - mx - ind) * TOL:
                        bad.append(("cell", txt[:40], round(w / max(cw - mx - ind, 1), 3)))
                need = max(need, sum(pt * (ex or line_em(face)) * rp.PT for _, pt, _, face, _, ex in ps) + my)
            if need > int(tr.get("h")) * 1.02:
                bad.append(("row", "", round(need / int(tr.get("h")), 3)))
    return bad


def wrapped(pptx):
    """Table first-column cells of the first slide set on two or more lines."""
    with zipfile.ZipFile(pptx) as z:
        tree = ET.fromstring(z.read("ppt/slides/slide1.xml"))
    return sum(len(tr.find(f"{_A}tc/{_A}txBody").findall(f"{_A}p")) > 1
               for tbl in tree.iter(f"{_A}tbl") for tr in tbl.findall(f"{_A}tr")[1:])


ARMS = {"qbefore": lambda k: q.profile_of(k), "qafter": lambda k: q.fixes(k), "w": lambda k: calibrated(k)}


def render(arm, keys=None):
    from firm_memory import collide, compose as cp
    for key in keys or q.PAGES:
        out = OUT / key
        out.mkdir(parents=True, exist_ok=True)
        prof = ARMS[arm](key)
        size = house.size_of(q.OUT / key / "real.jpg")
        share, scale, opts, err, least = draw(key, prof, out / f"{arm}.pptx", floor=(prof.get("fit") or {}).get("body"))
        log = {"share": share, "least": least, "scale": scale, "opts": opts, "first_error": err, "house_pt": house_pt(prof, size)}
        (out / f"{arm}.png").unlink(missing_ok=True)
        if share is not None:
            rp.to_png(out / f"{arm}.pptx", out, width=size[0])[0].rename(out / f"{arm}.png")
            log.update(collisions=[list(c) for c in collide.collisions(cp.read(out / f"{arm}.pptx")["xml"])][:5],
                       overflow=overflow(out / f"{arm}.pptx")[:8], wrapped=wrapped(out / f"{arm}.pptx"))
        (out / f"{arm}.json").write_text(json.dumps(log, indent=1))
        print(key, arm, {k: v for k, v in log.items() if k != "opts"}, flush=True)


def real_pt(key):
    """The real page's main-table type in points on our slide (Arial-equivalent em), or None if unmeasured."""
    r = measured().get(key) or {}
    size = house.size_of(q.OUT / key / "real.jpg")
    return r["type_h"] * rp.W * size[1] / size[0] / rp.PT if r.get("em") else None


def score():
    """The registered criteria, three arms."""
    rows = {}
    for key in q.PAGES:
        real = q.measures(q.OUT / key / "real.jpg")
        t = json.loads((q.OUT / key / "spec.json").read_text())
        for arm in ARMS:
            log = json.loads((OUT / key / f"{arm}.json").read_text())
            r = rows.setdefault(key, {})[arm] = {"share": log["share"], "least": log["least"], "scale": log["scale"]}
            if log["share"] is None:
                continue
            res = q.residuals(real, q.measures(OUT / key / f"{arm}.png"))
            rpt = real_pt(key)
            r.update(gap=res["gap_ours"], layd=res["layout_distance"], density=res["density"], defects=len(res["defects"]),
                     collisions=len(log["collisions"]), overflow=len(log["overflow"]), wrapped=log["wrapped"],
                     real_wrapped=t.get("wrapped_labels"), style=q.style_pct(key, OUT / key / f"{arm}.png")[0],
                     vs_real=log["share"] * log["house_pt"] / rpt if rpt else None)
            clean = log["scale"] == 1.0 and not log["collisions"] and not log["overflow"] and r["gap"] <= house.MAX_GAP
            r["primary"] = bool(clean and log["least"] >= 0.95)
            r["primary_main"] = bool(clean and log["share"] >= 0.95)
    (OUT / "score.json").write_text(json.dumps(rows, indent=1))
    f = lambda v, n=2: "  -  " if v is None else f"{v:5.{n}f}"
    for arm in ARMS:
        print(f"\n{arm}: {'key':10} main  least scale gap   layd  dens  style vs-real coll over wrap(real) primary main-table")
        for key, r in rows.items():
            a = r[arm]
            if a["share"] is None:
                print(f"   {key:10} does not draw")
                continue
            print(f"   {key:10} {f(a['share'])} {f(a['least'])} {a['scale']:4.1f} {f(a['gap'])} {f(a['layd'])} {f(a['density'])} {f(a['style'], 0)} {f(a['vs_real'])} "
                  f"{a['collisions']:4d} {a['overflow']:4d} {a['wrapped']:3d}({a['real_wrapped']})  {'PASS' if a['primary'] else 'fail':7} {'PASS' if a['primary_main'] else 'fail'}")
    print()
    drawn = lambda arm: [k for k in rows if rows[k][arm]["share"] is not None]
    for arm in ARMS:
        d = drawn(arm)
        vr = [rows[k][arm]["vs_real"] for k in d if rows[k][arm]["vs_real"]]
        print(f"{arm:8} primary (every panel >= 95% of house type, clean) {sum(rows[k][arm].get('primary', False) for k in rows):2d}/20; main table >= 95%, clean "
              f"{sum(rows[k][arm].get('primary_main', False) for k in rows):2d}/20; draws {len(d)}; at scale 1.0 {sum(rows[k][arm]['scale'] == 1.0 for k in d)}; "
              f"type vs real: n {len(vr)}, median {median(vr) if vr else 0:.2f}, within 0.95-1.10: {sum(0.95 <= v <= 1.10 for v in vr)}; "
              f"overflow pages {sum(rows[k][arm]['overflow'] > 0 for k in d)}, collision pages {sum(rows[k][arm]['collisions'] > 0 for k in d)}, "
              f"gap > {house.MAX_GAP}: {sum(rows[k][arm]['gap'] > house.MAX_GAP for k in d)}; wrapped labels {sum(rows[k][arm]['wrapped'] for k in d)}")
    for a, b in (("qbefore", "qafter"), ("qafter", "w"), ("qbefore", "w")):
        both = [k for k in rows if rows[k][a]["share"] is not None and rows[k][b]["share"] is not None]
        sign = [(rows[k][b]["layd"] < rows[k][a]["layd"]) - (rows[k][b]["layd"] > rows[k][a]["layd"]) for k in both]
        med = lambda arm, fld: median(rows[k][arm][fld] for k in both)
        print(f"{a} -> {b} on {len(both)} pages drawn in both: layout distance median {med(a, 'layd'):.3f} -> {med(b, 'layd'):.3f} "
              f"(better {sign.count(1)}, worse {sign.count(-1)}, equal {sign.count(0)}); density {med(a, 'density'):.2f} -> {med(b, 'density'):.2f}; "
              f"style % {med(a, 'style'):.1f} -> {med(b, 'style'):.1f}; defects {sum(rows[k][a]['defects'] for k in both)} -> {sum(rows[k][b]['defects'] for k in both)}")
    lost = [k for k in rows if rows[k]["qafter"].get("primary") and not rows[k]["w"].get("primary")]
    print("pages that pass under Q-after and fail under W:", lost or "none")


def sheets(keys=None):
    """real | Q-after | W, through wave 4 Q's sheet()."""
    import shutil
    tmp, old = OUT / "tmp" / "sheet", q.OUT
    for key in keys or q.PAGES:
        d = tmp / key
        d.mkdir(parents=True, exist_ok=True)
        shutil.copy(old / key / "real.jpg", d / "real.jpg")
        for src, dst in (("qafter", "before"), ("w", "after")):
            (d / f"{dst}.png").unlink(missing_ok=True)
            if (OUT / key / f"{src}.png").exists():
                shutil.copy(OUT / key / f"{src}.png", d / f"{dst}.png")
        q.OUT = tmp
        try:
            q.sheet(key)
        finally:
            q.OUT = old
        shutil.move(tmp / f"sheet-{key}.png", OUT / f"sheet-{key}.png")


def widthcheck():
    """Every string of the 20 specs (up to 110 characters), regular and bold, in the page's drawn face, read back from
    LibreOffice's PDF: drawn advance width over the calibrated estimate (advance sum, no headroom)."""
    by_face = {}
    for key in q.PAGES:
        face = (ARMS["w"](key).get("font") or "Arial")
        face = face if isinstance(face, str) else face.get("render_substitute") or face.get("body")
        from firm_memory import spec as sm
        for t in sm._strings(spec_of(key)["slides"]):
            if 2 <= len(t.strip()) <= 110:
                by_face.setdefault(face, set()).add(" ".join(t.split()))
    for face, strs in by_face.items():
        jobs = [(t, b) for b in (False, True) for t in sorted(strs)]
        saved, slides, pt, per = rp.THEME, [], 8, 30
        rp.THEME = {**saved, "font": face}
        try:
            for i in range(0, len(jobs), per):
                s = rp._Slide(rp.H)
                for k, (t, b) in enumerate(jobs[i:i + per]):
                    rp.text(s, "t", 0.2 * rp.EMU_IN, (0.2 + 0.22 * k) * rp.EMU_IN, 12.9 * rp.EMU_IN, 0.2 * rp.EMU_IN, [t], pt, bold=b)
                slides.append(rp.slide_xml(s))
            rp.write_package(slides, {}, rp.H, OUT / "faces" / f"check-{face}.pptx")
        finally:
            rp.THEME = saved
        lines = {}
        for pg, x0, y0, x1, y1, _ in words(rp.to_pdf(OUT / "faces" / f"check-{face}.pptx", OUT / "faces")):
            k = (pg, round((y0 - 0.2 * 72) / (0.22 * 72)))
            a = lines.get(k, (x0, x1))
            lines[k] = (min(a[0], x0), max(a[1], x1))
        ratios = []
        for i, (t, b) in enumerate(jobs):
            ln = lines.get((i // per + 1, i % per))
            if ln:
                ratios.append(((ln[1] - ln[0]) / (units(t, b, face) * pt), t, b))
        ratios.sort(reverse=True)
        old = lambda t, b: sum(rp._FACES[face]["w"][ord(c) - 32] if 32 <= ord(c) <= 126 else 600 for c in t) / 1000 * (1.08 if b else 1) * 1.05
        over = [(ln[1] - ln[0]) / pt for ln in []]
        slack_new = median(1 / r for r, _, _ in ratios)
        slack_old = median(old(t, b) / (r * units(t, b, face)) for r, t, b in ratios)
        slack_old_bold = median(old(t, b) / (r * units(t, b, face)) for r, t, b in ratios if b and t.replace(",", "").replace(".", "").replace("$", "").replace("%", "").strip("()x ").isdigit())
        print(f"{face:10} {len(ratios)} lines: drawn / calibrated advance sum: max {ratios[0][0]:.4f} ({ratios[0][1][:30]!r}, bold {ratios[0][2]}), "
              f"over 1.005: {sum(r > 1.005 for r, _, _ in ratios)}, median {median(r for r, _, _ in ratios):.4f}; default model reserves a median "
              f"{slack_old:.3f}x the drawn width ({slack_old_bold:.3f}x on bold numerals); calibrated x 1.02 headroom reserves {slack_new * 1.02:.3f}x")


def holdout():
    """Out of sample, no model call: wave 2 G's and wave 3 L's checked specs (generated content, the model's own
    arrangement) in their auto profiles under Q's fixes and under W's pooled calibration (house.calibrate, nothing
    measured on the page), against their real target pages."""
    import shutil
    rows = {}
    for root in (q.g.OUT, Path(str(q.g.OUT).replace("wave2-g", "wave3-l"))):
        for d in sorted(x for x in root.iterdir() if (x / "spec.json").exists() and (x / "profile.json").exists() and (x / "real.jpg").exists()):
            spec, prof = json.loads((d / "spec.json").read_text()), json.loads((d / "profile.json").read_text())
            if not spec.get("slides"):
                continue
            key = f"{root.name[-1]}-{d.name}"
            out = OUT / "holdout" / key
            out.mkdir(parents=True, exist_ok=True)
            size = house.size_of(d / "real.jpg")
            real = q.measures(shutil.copy(d / "real.jpg", out / "real.jpg"))
            spec = {"spec": 2, "deck": {"firm": house.FIRM}, "slides": spec["slides"][:1], "receipts": []}
            row = {}
            for mode, st in (("qafter", house.teardown(prof)), ("w", house.calibrate(house.teardown(prof)))):
                try:
                    rp._USED.clear()
                    rp.render(spec, out / f"{mode}.pptx", size, style=st)
                    used = list(rp._USED)
                except (ValueError, KeyError, TypeError) as e:
                    row[mode] = {"error": str(e)[:120]}
                    continue
                rp.to_png(out / f"{mode}.pptx", out, width=size[0])[0].rename(out / f"{mode}.png")
                r = q.residuals(real, q.measures(out / f"{mode}.png"))
                hp = house_pt(st, size)
                row[mode] = {**{k: r[k] for k in ("density", "gap_ours", "layout_distance")}, "defects": len(r["defects"]),
                             "main": max(used or [hp]) / hp, "least": min(used or [hp]) / hp,
                             "collisions": len(collide.collisions(cp.read(out / f"{mode}.pptx")["xml"])),
                             "overflow": len(overflow(out / f"{mode}.pptx"))}
            rows[key] = row
            print(key, {m: (v.get("error") or (round(v["main"], 2), round(v["least"], 2), round(v["gap_ours"], 3), round(v["layout_distance"], 2),
                                               v["defects"], v["collisions"], v["overflow"])) for m, v in row.items()}, flush=True)
    (OUT / "holdout.json").write_text(json.dumps(rows, indent=1))
    both = [r for r in rows.values() if "error" not in r["qafter"] and "error" not in r["w"]]
    med = lambda m, f: round(median(r[m][f] for r in both), 3)
    lay = [(r["w"]["layout_distance"] < r["qafter"]["layout_distance"]) - (r["w"]["layout_distance"] > r["qafter"]["layout_distance"]) for r in both]
    ok = lambda r, m: "error" not in r[m] and r[m]["least"] >= 0.95 and not r[m]["collisions"] and not r[m]["overflow"] and r[m]["gap_ours"] <= house.MAX_GAP
    print(f"specs {len(rows)}; draw qafter {sum('error' not in r['qafter'] for r in rows.values())}, w {sum('error' not in r['w'] for r in rows.values())}; "
          f"at >= 95% of house type and clean: {sum(ok(r, 'qafter') for r in rows.values())} -> {sum(ok(r, 'w') for r in rows.values())} "
          f"(lost: {[k for k, r in rows.items() if ok(r, 'qafter') and not ok(r, 'w')]}); both {len(both)}: main-table type {med('qafter', 'main')} -> {med('w', 'main')}, "
          f"density {med('qafter', 'density')} -> {med('w', 'density')}, gap over {house.MAX_GAP}: {sum(r['qafter']['gap_ours'] > house.MAX_GAP for r in both)} -> "
          f"{sum(r['w']['gap_ours'] > house.MAX_GAP for r in both)}, layout distance {med('qafter', 'layout_distance')} -> {med('w', 'layout_distance')} "
          f"(wins {lay.count(1)}, losses {lay.count(-1)}, ties {lay.count(0)}), defects {sum(r['qafter']['defects'] for r in both)} -> {sum(r['w']['defects'] for r in both)}, "
          f"collisions {sum(r['qafter']['collisions'] for r in both)} -> {sum(r['w']['collisions'] for r in both)}, overflow {sum(r['qafter']['overflow'] for r in both)} -> {sum(r['w']['overflow'] for r in both)}")


def _frame(job):
    sid, fi, style, size, slide = job
    named = isinstance(style, str)
    base = rp.load_style(style) if named else style
    row = {"content": sid, "frame": fi, "style": style if named else "auto"}
    for arm, prof in (("k", base), ("qafter", house.teardown(base, auto=not named)),
                      ("w", house.calibrate(house.teardown(base, auto=not named)))):
        try:
            row[arm] = len(cp.compose(slide, style=prof, size=tuple(size), k=4, bank=style if named else None)["picked"])
        except Exception as e:  # noqa: BLE001 - a frame that cannot be composed has no variant
            row[arm], row[arm + "_error"] = 0, f"{type(e).__name__}: {e}"[:100]
    return row


def frames():
    """Wave 3 K's frames that had no strict-valid variant (new_picks == 0 in its sweep): strict compose again in K's
    profile, with Q's fixes, and with W's pooled calibration. Default-house frames (no profile) are not run."""
    import multiprocessing
    import wave3_k as wk
    K = Path(str(Path(__file__).resolve().parents[2]) + "/firm-memory-wave3-k/sweep4/sweep.jsonl")
    zero = {(r["content"], r["frame"]) for r in map(json.loads, K.read_text().splitlines()) if r["new_picks"] == 0}
    jobs = [(sid, i, st, z, sl) for sid, fam, fr, sl in wk.contents() for i, (st, z) in enumerate(fr) if (sid, i) in zero]
    skipped = [j for j in jobs if j[2] is None]
    rows = []
    with multiprocessing.Pool(10) as pool, open(OUT / "frames.jsonl", "w") as f:
        for r in pool.imap_unordered(_frame, [j for j in jobs if j[2] is not None]):
            f.write(json.dumps(r) + "\n")
            f.flush()
            rows.append(r)
    print(f"K frames without a strict-valid variant: {len(zero)}; found again {len(jobs)}; default house (not run, counted as not reached) {len(skipped)}; run {len(rows)}")
    for name in ("all", *sorted({r["style"] for r in rows})):
        rs = [r for r in rows if name in ("all", r["style"])]
        print(f"  {name:16} n {len(rs):3d}: with >= 1 strict-valid variant: K profile {sum(r['k'] > 0 for r in rs)}, Q-after {sum(r['qafter'] > 0 for r in rs)}, "
              f"W {sum(r['w'] > 0 for r in rs)}; W gains over Q-after {sum(r['w'] > 0 and not r['qafter'] for r in rs)}, loses {sum(r['qafter'] > 0 and not r['w'] for r in rs)}")


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "faces":
        faces(args or None)
    elif cmd == "real":
        real(args or None)
    elif cmd == "waterfall":
        waterfall(args or None)
    elif cmd == "budget":
        budget(args[1:] or None, args[0] if args else "after")
    elif cmd == "holdout":
        holdout()
    elif cmd == "frames":
        frames()
    elif cmd == "score":
        score()
    elif cmd == "sheet":
        sheets(args or None)
    elif cmd == "widthcheck":
        widthcheck()
    elif cmd == "render":
        render(args[0], args[1:] or None)
