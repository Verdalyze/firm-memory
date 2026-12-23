"""Wave 5 AE: the notes zone and the type ladder (docs/research/protocols/AE-notes-type.md). W's 20 transcribed
specs, W's draw; no model call.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
      uv run python scripts/wave5_ae_notes_type.py render [ARM ...]   # w, aenotes, ae (default all)
    ... house          # the house notes measured on each filing's other pages (fix inputs)
    ... measure        # notes blocks and type sizes on real pages and every arm
    ... score ; sheet ; fonts
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from statistics import median, median_low

import wave2_g_pipeline as g
import wave4_q_teardown as q
import wave4_w_fit as w
from firm_memory import collide, house
from firm_memory import compose as cp
from firm_memory import render_pptx as rp
from _workspace import WORKSPACE

OUT = Path(str(WORKSPACE) + "/firm-memory-wave5-ae")
SDK = "/Library/Developer/CommandLineTools/SDKs/MacOSX26.sdk"  # the default SDK is newer than this swiftc
ARMS = ("w", "aenotes", "ae", "aeanchor")  # aeanchor: the addendum arm
CLUSTER = 1.18
UPSCALE = 2400


# --- OCR ---------------------------------------------------------------------------------------------------------
def ocr(paths):
    """{path: [[text, x0, y0, x1, y1, conf], ...]} (fractions, y from the top), cached by the image's bytes."""
    binp, cache_f = OUT / "bin" / "ocr", OUT / f"ocr-{UPSCALE}.json"
    if not binp.exists():
        binp.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["swiftc", "-O", "-sdk", SDK, str(Path(__file__).with_name("wave5_ae_ocr.swift")), "-o", str(binp)], check=True)
    cache = json.loads(cache_f.read_text()) if cache_f.exists() else {}
    digest = {str(p): hashlib.sha1(Path(p).read_bytes()).hexdigest() for p in paths}
    todo = sorted({str(p) for p in paths if digest[str(p)] not in cache})
    if todo:  # upscaled to 2400 px first (deviation): at the pages' own 600-1700 px, 5-px notes OCR as garbage
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            big = {}
            for i, p in enumerate(todo):
                big[f"{td}/{i}.png"] = p
                subprocess.run(["sips", "-s", "format", "png", "-Z", str(UPSCALE), p, "--out", f"{td}/{i}.png"], check=True, capture_output=True)
            r = subprocess.run([str(binp)], input=json.dumps(list(big)), capture_output=True, text=True, check=True)
            for ln in r.stdout.splitlines():
                p, rows = json.loads(ln)
                cache[digest[big[p]]] = rows
        cache_f.write_text(json.dumps(cache))
    return {str(p): cache[digest[str(p)]] for p in paths}


def tokens(s):
    return re.findall(r"[a-z0-9]{2,}", s.lower())


def strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from strings(v)


def _rows_of(lines):
    """Line tops merged within half a line height: [(top, [lines])]."""
    out = []
    for ln in sorted(lines, key=lambda l: l[2]):
        if out and ln[2] - out[-1][0] <= 0.5 * (ln[4] - ln[2]):
            out[-1][1].append(ln)
        else:
            out.append((ln[2], [ln]))
    return out


def _pitch(blk, hm):
    """Median distance from each line's top to the next line below it in the same column, over the line height."""
    d = []
    for a in blk:
        below = [b[2] - a[2] for b in blk if b[2] - a[2] > 0.5 * hm and b[1] < a[3] and b[3] > a[1]]
        if below:
            d.append(min(below))
    return median(d) / hm if d else None


def block_stats(blk, rows_all):
    if not blk:
        return None
    hs = [l[4] - l[2] for l in blk]
    hm = median(hs)
    rows = _rows_of(blk)
    tops = [t for t, _ in rows]
    top = min(l[2] for l in blk)
    x0, x1 = min(l[1] for l in blk), max(l[3] for l in blk)
    above = [l[4] for l in rows_all if l not in blk and l[4] <= top + 0.25 * hm and l[1] < x1 and l[3] > x0]
    return {"top": top, "bottom": max(l[4] for l in blk), "rows": len(rows), "lines": len(blk),
            "columns": 2 if any(len(r) > 1 for _, r in rows) else 1, "type": hm,
            "pitch": _pitch(blk, hm),
            "x0": x0, "x1": x1, "width": x1 - x0, "gap_above": top - max(above) if above else None, "zone": 1 - top}


def notes_block(rows, notes_text):
    """The target page's notes: lines below 0.55 whose tokens are 60% in the spec's source and footnotes."""
    nt = set(tokens(notes_text))
    hit = [r for r in rows if r[2] > 0.55 and len(tokens(r[0])) >= 2 and sum(t in nt for t in tokens(r[0])) >= 0.6 * len(tokens(r[0]))]
    if not hit:
        return None
    hm = median(r[4] - r[2] for r in hit)
    hit.sort(key=lambda r: -r[4])
    blk = [hit[0]]
    for r in hit[1:]:
        if min(l[2] for l in blk) - r[4] <= 3 * hm:
            blk.append(r)
    return block_stats(blk, rows)


MARK = re.compile(r"^\s*(sources?\b|notes?\b|\(\d{1,2}\)|\d{1,2}[.)]\s|[¹²³⁴⁵⁶⁷⁸⁹⁰]|\*)", re.I)


# Real pages where the spec-matched block is wrong, read off the OCR text (first notes line, e.g. "Source: ..."):
# the MS notes are 5 px high and OCR as garbage; on CITI-DCF and JPM-FF body labels or a 54% line mislead it.
REAL_TOP = {"MS-FF": 0.857, "MS-DCF": 0.821, "MS-PREC": 0.883, "CITI-DCF": 0.917, "JPM-FF": 0.941}


def fixed_block(rows, top):
    first = [r for r in rows if top - 0.003 <= r[2] <= top + 0.03]
    hm = median(r[4] - r[2] for r in first)
    return block_stats([r for r in rows if r[2] >= top - 0.003 and r[4] - r[2] <= 1.4 * hm], rows)


def seed_block(rows):
    """A page without a spec: the lowest chain of lines that start with a note marker (below 0.6 of the page, each
    within 4 line heights of the next), and every line from the chain's top down of at most 1.3x their height.
    (Deviation: the registered rule grew sideways and upwards from the seeds and swallowed tables; see write-up.)"""
    rows = [r for r in rows if not re.fullmatch(r"[\d\s|]+", r[0]) and "confidential" not in r[0].lower()]
    seeds = sorted((r for r in rows if r[2] > 0.6 and MARK.match(r[0])), key=lambda r: -r[2])
    if not seeds:
        return None
    hs = median(r[4] - r[2] for r in seeds)
    chain = [seeds[0]]
    for r in seeds[1:]:
        if min(c[2] for c in chain) - r[4] <= 4 * hs:
            chain.append(r)
    top = min(c[2] for c in chain)
    return block_stats([r for r in rows if r[2] >= top - 0.2 * hs and r[4] - r[2] <= 1.3 * hs], rows)


def size_count(rows, text, H):
    """Distinct type sizes (protocol): spec-text lines, heights in px clustered at 1.18x."""
    st = set(tokens(text))
    hs = sorted((r[4] - r[2]) * H for r in rows if len(re.findall(r"[A-Za-z0-9]", r[0])) >= 3 and r[5] >= 0.5
                and tokens(r[0]) and sum(t in st for t in tokens(r[0])) >= 0.5 * len(tokens(r[0])))
    return clusters(hs)


def clusters(vals):
    cl = []
    for v in sorted(vals):
        if cl and v <= CLUSTER * cl[-1][0]:
            cl[-1].append(v)
        else:
            cl.append([v])
    kept = [c for i, c in enumerate(cl) if len(c) >= 2 or i == len(cl) - 1]
    return {"n": len(kept), "sizes": [round(median(c), 1) for c in kept], "lines": [len(c) for c in kept]}


SKIP = re.compile(r'name="(Page number|Footer[^"]*|Logo[^"]*|Comment mark[^"]*|Bullet mark[^"]*)"')


def pptx_sizes(pptx):
    """Distinct run sizes in our pptx under the same clustering (no page number, footer, logo or marks)."""
    xml = zipfile.ZipFile(pptx).read("ppt/slides/slide1.xml").decode()
    xml = re.sub(r"<p:sp>(?:(?!</p:sp>).)*?" + SKIP.pattern + r".*?</p:sp>", "", xml, flags=re.S)
    runs = re.findall(r'<a:rPr[^>]* sz="(\d+)"(?:(?!</a:r>).)*?<a:t>([^<]*)</a:t>', xml, re.S)
    return clusters([int(v) / 100 for v, t in runs if len(re.findall(r"[A-Za-z0-9]", t)) >= 3]), sorted({int(v) / 100 for v, _ in runs})


def notes_pt(pptx):
    xml = zipfile.ZipFile(pptx).read("ppt/slides/slide1.xml").decode()
    m = re.search(r'name="Notes"/>.*?<a:rPr[^>]* sz="(\d+)"', xml, re.S)
    return int(m.group(1)) / 100 if m else None


# --- house notes (the fix's inputs) ----------------------------------------------------------------------------
def house_notes():
    """Median notes block on each filing's other pages (never the target); the OCR line height becomes em of the
    page height through W renders' own notes (known size), per face."""
    res = {}
    k_face = {}
    for key in q.PAGES:  # OCR box height per drawn notes size, on W's renders
        png, pptx = OUT / key / "w.png", OUT / key / "w.pptx"
        if not png.exists():
            continue
        blk = notes_block(ocr([png])[str(png)], notes_text(key))
        pt = notes_pt(pptx)
        if blk and pt:
            size = house.size_of(q.OUT / key / "real.jpg")
            em = pt * rp.PT / (rp.W * size[1] / size[0])
            k_face.setdefault(face_of(key), []).append(blk["type"] / em)
    k_all = median(v for vs in k_face.values() for v in vs)
    k_face = {f: median(v) for f, v in k_face.items()}
    for key in q.PAGES:
        refs = g.references(q.task_of(key))[1]
        blocks = [b for b in (seed_block(r) for r in ocr(refs).values()) if b]
        k = k_all  # deviation: pooled; per face rests on 1 to 4 renders of 6-px notes (see write-up)
        r = {"refs": len(refs), "with_notes": len(blocks), "k": round(k, 3)}
        if len(blocks) >= 2:
            pitches = [b["pitch"] for b in blocks if b["pitch"]]
            r["notes"] = {"bottom": round(median(b["bottom"] for b in blocks), 4), "size": round(median(b["type"] for b in blocks) / k, 4),
                          # deviation: x1 is the widest block, not the median (a short note is not the measure)
                          "x1": round(max(b["x1"] for b in blocks), 4), "columns": median_low([b["columns"] for b in blocks])}
            if pitches:
                r["notes"]["pitch"] = round(max(1.0, median(pitches) * k), 3)  # rows apart over line box -> em
        res[key] = r
        print(key, r, flush=True)
    (OUT / "house_notes.json").write_text(json.dumps({"k_face": k_face, "k_pooled": k_all, "pages": res}, indent=1))


def face_of(key):
    f = w.calibrated(key).get("font") or "Arial"
    return f if isinstance(f, str) else f.get("render_substitute") or f.get("body")


def notes_text(key):
    sl = json.loads((q.OUT / key / "spec.json").read_text())["slides"][0]
    return " ".join([sl.get("source") or ""] + list(sl.get("footnotes") or []))


# --- arms --------------------------------------------------------------------------------------------------------
def arm_profile(arm, key):
    prof = w.calibrated(key)
    if arm == "w":
        return prof
    hn = (json.loads((OUT / "house_notes.json").read_text())["pages"].get(key) or {}).get("notes")
    cal = dict(prof["fit"]["calib"])
    if hn:
        cal["notes"] = {"bottom": hn["bottom"]} if arm == "aeanchor" else hn
    if arm == "ae":
        cal["ladder"] = 4
    return {**prof, "fit": {**prof["fit"], "calib": cal}}


def render(arms=ARMS, keys=None):
    for arm in arms:
        for key in keys or q.PAGES:
            out = OUT / key
            out.mkdir(parents=True, exist_ok=True)
            prof = arm_profile(arm, key)
            size = house.size_of(q.OUT / key / "real.jpg")
            share, scale, opts, err, least = w.draw(key, prof, out / f"{arm}.pptx", floor=(prof.get("fit") or {}).get("body"))
            log = {"share": share, "least": least, "scale": scale, "opts": opts, "first_error": err, "house_pt": w.house_pt(prof, size)}
            (out / f"{arm}.png").unlink(missing_ok=True)
            if share is not None:
                rp.to_png(out / f"{arm}.pptx", out, width=size[0])[0].rename(out / f"{arm}.png")
                log.update(collisions=[list(c) for c in collide.collisions(cp.read(out / f"{arm}.pptx")["xml"])][:5],
                           overflow=w.overflow(out / f"{arm}.pptx")[:8], wrapped=w.wrapped(out / f"{arm}.pptx"))
            else:
                (out / f"{arm}.pptx").unlink(missing_ok=True)
            (out / f"{arm}.json").write_text(json.dumps(log, indent=1))
            print(key, arm, {k: v for k, v in log.items() if k != "opts"}, flush=True)


# --- measures ------------------------------------------------------------------------------------------------------
def measure():
    res = {}
    for key in q.PAGES:
        spec = json.loads((q.OUT / key / "spec.json").read_text())
        text = " ".join(strings(spec["slides"]))
        imgs = {"real": q.OUT / key / "real.jpg", **{a: OUT / key / f"{a}.png" for a in ARMS if (OUT / key / f"{a}.png").exists()}}
        o = ocr(list(imgs.values()))
        H = house.size_of(q.OUT / key / "real.jpg")[1]
        r = res[key] = {}
        for name, p in imgs.items():
            rows = o[str(p)]
            nb = fixed_block(rows, REAL_TOP[key]) if name == "real" and key in REAL_TOP else notes_block(rows, notes_text(key))
            r[name] = {"notes": nb, "seed": seed_block(rows), "sizes": size_count(rows, text, H),
                       "sizes_all": clusters([(x[4] - x[2]) * H for x in rows if len(re.findall(r"[A-Za-z0-9]", x[0])) >= 3 and x[5] >= 0.5])["n"]}
            if name != "real":  # the drawn notes block, for checking the OCR one
                xml = zipfile.ZipFile(OUT / key / f"{name}.pptx").read("ppt/slides/slide1.xml").decode()
                m_ = re.search(r'name="Notes"/>.*?<a:off x="\d+" y="(\d+)"', xml, re.S)
                r[name]["pptx_notes_top"] = int(m_.group(1)) / (rp.W * house.size_of(q.OUT / key / "real.jpg")[1] / house.size_of(q.OUT / key / "real.jpg")[0]) if m_ else None
            if name != "real":
                r[name]["pptx_sizes"], r[name]["pptx_all"] = pptx_sizes(OUT / key / f"{name}.pptx")
    (OUT / "measure.json").write_text(json.dumps(res, indent=1))
    return res


def score():
    m = json.loads((OUT / "measure.json").read_text())
    rows = {}
    for key in q.PAGES:
        real = q.measures(q.OUT / key / "real.jpg")
        for arm in ARMS:
            log = json.loads((OUT / key / f"{arm}.json").read_text())
            r = rows.setdefault(key, {})[arm] = {"share": log["share"], "least": log["least"], "scale": log["scale"]}
            if log["share"] is None:
                continue
            res = q.residuals(real, q.measures(OUT / key / f"{arm}.png"))
            r.update(gap=res["gap_ours"], layd=res["layout_distance"], defects=len(res["defects"]), collisions=len(log["collisions"]),
                     overflow=len(log["overflow"]), style=q.style_pct(key, OUT / key / f"{arm}.png")[0])
            clean = log["scale"] == 1.0 and not log["collisions"] and not log["overflow"] and r["gap"] <= house.MAX_GAP
            r["primary"] = bool(clean and log["least"] >= 0.95)
            r["primary_main"] = bool(clean and log["share"] >= 0.95)
            rn, an = m[key]["real"]["notes"], m[key][arm]["notes"]
            if rn and an:
                r["zone_ratio"] = an["zone"] / rn["zone"]
                r.update({f"notes_{k}": an[k] / rn[k] for k in ("type", "width", "rows") if rn[k]})
                if an["pitch"] and rn["pitch"]:
                    r["notes_pitch"] = an["pitch"] / rn["pitch"]
            r["sizes"], r["sizes_real"] = m[key][arm]["sizes"]["n"], m[key]["real"]["sizes"]["n"]
            r["pptx_sizes"], r["pptx_all"] = m[key][arm]["pptx_sizes"]["n"], len(m[key][arm]["pptx_all"])
    (OUT / "score.json").write_text(json.dumps(rows, indent=1))
    f = lambda v, n=2: "  -  " if v is None else f"{v:5.{n}f}"
    for arm in ARMS:
        print(f"\n{arm}: key        main  least scale gap   layd  style zone  ntype  nrows npitch sizes(real) pptx  coll over primary")
        for key, r in rows.items():
            a = r[arm]
            if a["share"] is None:
                print(f"   {key:10} does not draw")
                continue
            print(f"   {key:10} {f(a['share'])} {f(a['least'])} {a['scale']:4.1f} {f(a['gap'])} {f(a['layd'])} {f(a['style'], 0)} {f(a.get('zone_ratio'))} "
                  f"{f(a.get('notes_type'))} {f(a.get('notes_rows'))} {f(a.get('notes_pitch'))} {a['sizes']:2d}({a['sizes_real']:2d})    {a['pptx_sizes']:2d}/{a['pptx_all']:2d} "
                  f"{a['collisions']:3d} {a['overflow']:3d}  {'PASS' if a['primary'] else 'fail'}")
    print()
    for arm in ARMS:
        d = [k for k in rows if rows[k][arm]["share"] is not None]
        z = [rows[k][arm]["zone_ratio"] for k in d if "zone_ratio" in rows[k][arm]]
        le = [k for k in d if rows[k][arm]["sizes"] <= rows[k][arm]["sizes_real"]]
        print(f"{arm:8} (a) notes zone ours/real: n {len(z)}, median {median(z) if z else 0:.2f}, <= 1.2 on {sum(v <= 1.2 for v in z)}; "
              f"(b) sizes <= real on {len(le)}/{len(d)} ({len(le) / len(d):.0%}), median sizes {median(rows[k][arm]['sizes'] for k in d)} vs real "
              f"{median(rows[k][arm]['sizes_real'] for k in d)}, pptx median {median(rows[k][arm]['pptx_sizes'] for k in d)}; "
              f"(c) primary {sum(rows[k][arm].get('primary', False) for k in rows)}/20, main {sum(rows[k][arm].get('primary_main', False) for k in rows)}/20; "
              f"draws {len(d)}, at scale 1.0 {sum(rows[k][arm]['scale'] == 1.0 for k in d)}")
    for a, b in (("w", "aenotes"), ("w", "ae"), ("aenotes", "ae"), ("w", "aeanchor")):
        both = [k for k in rows if rows[k][a]["share"] is not None and rows[k][b]["share"] is not None]
        sign = [(rows[k][b]["layd"] < rows[k][a]["layd"]) - (rows[k][b]["layd"] > rows[k][a]["layd"]) for k in both]
        med = lambda arm, fld: median(rows[k][arm][fld] for k in both)
        lost = [k for k in both if rows[k][a].get("primary") and not rows[k][b].get("primary")]
        print(f"{a} -> {b} on {len(both)}: layout distance {med(a, 'layd'):.3f} -> {med(b, 'layd'):.3f} (better {sign.count(1)}, worse {sign.count(-1)}, "
              f"equal {sign.count(0)}); style % {med(a, 'style'):.1f} -> {med(b, 'style'):.1f}; defects {sum(rows[k][a]['defects'] for k in both)} -> "
              f"{sum(rows[k][b]['defects'] for k in both)}; primary lost {lost or 'none'}; not drawn in {b}: {[k for k in rows if rows[k][a]['share'] is not None and rows[k][b]['share'] is None]}")


def validate():
    """OCR size count against the pptx size count on our renders; the notes detectors against each other."""
    m = json.loads((OUT / "measure.json").read_text())
    diffs, agree = [], []
    for key, r in m.items():
        for arm in ARMS:
            if arm in r:
                diffs.append(r[arm]["sizes"]["n"] - r[arm]["pptx_sizes"]["n"])
        for name, v in r.items():
            if v["notes"] and v["seed"]:
                agree.append(abs(v["notes"]["top"] - v["seed"]["top"]))
    big = sum(abs(d) > 1 for d in diffs)
    print(f"sizes OCR - pptx on {len(diffs)} renders: exact {diffs.count(0)}, mean |d| {sum(map(abs, diffs)) / len(diffs):.2f}, "
          f"|d| > 1 on {big} ({big / len(diffs):.0%}) -> (b) {'UNRELIABLE' if big > 0.3 * len(diffs) else 'usable'}; diffs {diffs}")
    print(f"notes top, spec-matched vs seed detector: n {len(agree)}, median |d| {median(agree):.3f}, within 0.02: {sum(a <= 0.02 for a in agree)}")


def sheets(keys=None, arm="ae"):
    """real | W | AE (or another arm: sheet-<arm>-KEY.png), through wave 4 Q's sheet()."""
    tmp, old = OUT / "tmp" / "sheet", q.OUT
    for key in keys or q.PAGES:
        d = tmp / key
        d.mkdir(parents=True, exist_ok=True)
        shutil.copy(old / key / "real.jpg", d / "real.jpg")
        for src, dst in (("w", "before"), (arm, "after")):
            (d / f"{dst}.png").unlink(missing_ok=True)
            if (OUT / key / f"{src}.png").exists():
                shutil.copy(OUT / key / f"{src}.png", d / f"{dst}.png")
        q.OUT = tmp
        try:
            q.sheet(key)
        finally:
            q.OUT = old
        shutil.move(tmp / f"sheet-{key}.png", OUT / (f"sheet-{key}.png" if arm == "ae" else f"sheet-{arm.removeprefix('ae')}-{key}.png"))


def fonts(keys=None):
    """pdffonts on a PDF of each AE render (the same private LibreOffice profile as to_png)."""
    import tempfile
    for key in keys or q.PAGES:
        p = OUT / key / "ae.pptx"
        if not p.exists():
            continue
        with tempfile.TemporaryDirectory() as td:
            subprocess.run([rp._soffice(), rp._profile(Path(td), p), "--headless", "--convert-to", "pdf", "--outdir", td, str(p)],
                           capture_output=True, check=True, timeout=300)
            r = subprocess.run(["pdffonts", str(Path(td) / "ae.pdf")], capture_output=True, text=True).stdout.splitlines()[2:]
        print(key, sorted({ln.split()[0].split("+")[-1] for ln in r}))


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "render":
        render(args or ARMS)
    elif cmd == "house":
        house_notes()
    elif cmd == "measure":
        measure()
        validate()
    elif cmd == "validate":
        validate()
    elif cmd == "score":
        score()
    elif cmd == "sheet":
        sheets(args[1:] or None, args[0] if args else "ae")
    elif cmd == "fonts":
        fonts(args or None)
