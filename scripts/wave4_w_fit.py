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
from firm_memory import house
from firm_memory import render_pptx as rp

OUT = Path("<workspace>/firm-memory-wave4-w")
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
    "EV-PREM": (0.045, 0.545, 0.96, 0.82), "MO-DCF": (0.01, 0.16, 0.32, 0.56)}


def units(txt, bold=False, face="Arial"):
    """Advance of `txt` in em (the face's own table; bold from the measured bold table when there is one)."""
    tab = (rp._FACES_BOLD.get(face) if bold and hasattr(rp, "_FACES_BOLD") else None) or rp._FACES.get(face, rp._FACES["Arial"])["w"]
    return sum(tab[ord(c) - 32] if 32 <= ord(c) <= 126 else 600 for c in txt) / 1000


def panels_of(sl):
    return (sl.get("panels") or []) + ((sl.get("side") or {}).get("panels") or []) + ((sl.get("below") or {}).get("panels") or [])


def real_table(key):
    """The real page's largest evenly pitched block of text lines and its columns (ink clusters), matched to the
    spec table with as many columns. Sizes in px; "em" is the Arial em at which the spec's own numbers are as wide as
    the page prints them (the size our renderer would have to set to match the page's widths)."""
    from firm_memory import style_extract as se
    pg = se.Page(q.OUT / key / "real.jpg")
    W, H = pg.w, pg.h
    fx0, fy0, fx1, fy1 = WINDOW.get(key, (0.0, 0.10, 1.0, 0.95))
    x0, x1, y0, y1 = int(fx0 * W), int(fx1 * W), int(fy0 * H), int(fy1 * H)
    prof = [sum(pg.ink[y][x0:x1]) for y in range(y0, y1)]
    rows = [y for y, v in zip(range(y0, y1), prof) if 0 < v < 0.5 * (x1 - x0)]  # a rule or a filled band is not text
    text = [v if v < 0.5 * (x1 - x0) else 0 for v in prof]
    mean = sum(text) / len(text)
    ac = {lag: sum((a - mean) * (b - mean) for a, b in zip(text, text[lag:])) / (len(text) - lag)
          for lag in range(max(4, int(0.006 * H)), int(0.06 * H))}
    top = max(ac.values())
    lag = min(k for k, v in ac.items() if v >= 0.8 * top and v >= ac.get(k - 1, v) and v >= ac.get(k + 1, v))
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
    if not keys:
        (OUT / "real.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "faces":
        faces(args or None)
    elif cmd == "real":
        real(args or None)
