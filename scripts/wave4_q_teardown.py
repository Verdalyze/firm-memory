"""Wave 4 Q: reconstruction teardown (docs/research/protocols/Q-teardown.md). Real pages are transcribed into spec
v2, rendered in the bank's house profile and diffed against the original, measure by measure.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
      uv run python scripts/wave4_q_teardown.py transcribe [KEY ...]   # <= 40 Sonnet calls; a spec on disk is kept
    ... render before|after [KEY ...]     # draws each spec; `after` switches every wave 4 Q fix on
    ... diff before|after                 # structured diff, defect counts, style %
    ... sheet [KEY ...]                   # real | before | after contact sheets
    ... holdout                           # wave 2 G / 3 L survivors, fixes off and on (no calls)
"""
import copy
import json
import random
import re
import shutil
import struct
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median

import wave2_g_pipeline as g
from firm_memory import fidelity as fd
from firm_memory import house, llm
from firm_memory import render_pptx as rp
from firm_memory import spec as sm
from firm_memory import style_extract as se
from _workspace import WORKSPACE

OUT = Path(str(WORKSPACE) + "/firm-memory-wave4-q")
MODEL, BUDGET = "claude-sonnet-5-5", 40
A, B, C, D = "0001104659-26-043531/tm2611660d2_ex99-cxiii/tm2611660d2_ex99-cxiiiimg0", \
    "0001140361-25-035726/ny20055352x2_ex16-cii/ny20055352x2_ex16-ciislide", \
    "0001193125-26-362085/d75151dex9916cxxv/g75151ex16cxxvp", \
    "0001104659-26-063825/tm2611054d2_ex99-c3/tm2611054d2_ex99-c3img00"
PAGES = {  # key: (page under corpus/edgar, bundled profile slug or None for an auto profile)
    "GS-FF": (A + "05", "goldman-sachs"), "GS-DCF": (A + "06", "goldman-sachs"), "GS-PREC": (A + "08", "goldman-sachs"),
    "MS-FF": (B + "9", "morgan-stanley"), "MS-DCF": (B + "21", "morgan-stanley"), "MS-PREC": (B + "19", "morgan-stanley"),
    "CITI-FF": (C + "11g1", "citi"), "CITI-DCF": (C + "14g1", "citi"), "CITI-PREM": (C + "20g1", "citi"),
    "JPM-FF": (D + "5", "jp-morgan"), "JPM-COMPS": (D + "6", "jp-morgan"), "JPM-DCF": (D + "7", "jp-morgan"),
    "CV-COMPS": ("0001193125-26-142359/d847314dex99c3/g847314g00g08", None),
    "CV-DCF": ("0001193125-26-142359/d847314dex99c3/g847314g00g09", None),
    "CV-PREC": ("0001193125-26-377066/d81410dex99c6/g81410exc6p27g1", None),
    "EV-PREM": ("0001140361-25-040576/ny20057455x1_exc10/ny20057455x1_exc8img06", None),
    "EV-DCF": ("0001140361-25-040576/ny20057455x1_exc4/ny20057455x1_exc4img34", None),
    "KR-COMPS": ("0001213900-25-102147/ea026176901ex99-c1_bright/ex99c1_020", None),
    "MO-PREM": ("0001140361-26-045394/ny20083135x2_exc7/ny20083135x2_exc7img35", None),
    "MO-DCF": ("0001140361-26-045394/ny20083135x2_exc12/ny20083135x2_exc12img07", None),
}
_keys = sorted(PAGES)
random.Random(20261225).shuffle(_keys)
DEV, TEST = sorted(_keys[:12]), sorted(_keys[12:])
_lock = threading.Lock()


def real(key):
    return g.CORPUS / "edgar" / (PAGES[key][0] + ".jpg")


def task_of(key):
    meta = g.page_meta(real(key))
    return {"slide": str(real(key).relative_to(g.CORPUS)), "bank": meta.get("bank") or "",
            "accession": PAGES[key][0].split("/")[0], "slide_type": meta.get("slide_type") or ""}


# --- transcription --------------------------------------------------------------------------------------------
PROMPT = """Read the image file real.jpg in the current directory. It is one page of an investment bank's board
book. Transcribe its content into ONE slide spec v2 JSON object so that our renderer can redraw the same page.

Copy, do not write: every label, number, unit, header and footnote exactly as printed; the same panels in the same
order; panels that sit side by side on the page get the same "row"; a narrow column of panels beside the main body
is a slide "side". Keep row labels as single strings even where the page wraps them. Do not add, drop, round or
recompute anything. Replace the bank's own name wherever it appears with "Kestrel Lane Advisory". Leave "receipts"
empty. Set deck.firm to "Kestrel Lane Advisory".

{schema}

Also allowed in spec v2 (use them where the page has that form):
- a table row "style": "ratio" (italic indented % rows); "subtotal" (bold, ruled); "highlight" (tinted).
- slide "side": {{"at": "left"|"right", "width": share of the content width, "panels": [...], "from"?: N}}.
- chart panels inside a tables slide (beside other panels a chart needs a "row"); every number a string:
  {{"kind": "bridge", "title", "steps": [{{"label","value","total"?: true}}], "format"?: "0"}}
  {{"kind": "columns", "title", "categories": [..], "series": [{{"name","values": [..]}}], "stacked"?: true, "format"?: "0.0x"}}
  {{"kind": "line", "title", "x": [..], "series": [{{"name","values": [..]}}], "format"?: "$0.00"}}
- {{"layout": "bars", "title", "subtitle", "format": "0.0x", "bars": [{{"value","group"}}],
   "lines": [{{"label","value","from","to"}}], "rows": [{{"label","cells": [one per bar]}}], "footnotes", "source"}}
  for a page that is one column chart of deals or peers with facts under each column.
- a football-field row may carry "comments": [str] with slide "columns": {{"method": "Methodology", "chart":
  "Implied value per share", "comments": "Comments"}} when the page has a comments column beside the bars.

Add three more top-level keys, next to "slides":
  "omitted": [one short phrase per element of the page that this spec could not express, e.g. "tornado chart",
              "logo row", "second header row"; [] if nothing was left out],
  "wrapped_labels": how many table row labels (first column) run onto two or more lines on the page (integer),
  "page_rows": how many table body rows the page shows in total (integer).
Reply with ONLY the JSON object."""


def _ask(key, prompt):
    with _lock:
        n = int((OUT / "calls.txt").read_text()) if (OUT / "calls.txt").exists() else 0
        if n >= BUDGET:
            raise RuntimeError("call budget spent")
        (OUT / "calls.txt").write_text(str(n + 1))
    return llm.ask(prompt, cwd=OUT / key, model=MODEL, tools="Read", timeout=900)


def shape_problems(spec):
    """spec.check with the spec's own numbers as facts: only the shape and ban rules can fire."""
    own = " ".join(sm._strings(spec.get("slides", [])))
    probs = [p for p in sm.check(dict(spec, receipts=[]), own) if "title longer" not in p]
    if spec.get("spec") != 2 or len(spec.get("slides") or []) != 1:
        probs.append('reply with "spec": 2 and exactly one slide')
    return probs


def transcribe(key):
    out = OUT / key
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy(real(key), out / "real.jpg")
    if (out / "spec.json").exists():
        return
    prompt = PROMPT.format(schema=sm.SCHEMA_V2)
    log = []
    for attempt in range(2):
        try:
            spec = llm.extract_json(_ask(key, prompt))
            probs = shape_problems(spec)
        except ValueError as e:
            spec, probs = {}, [f"not valid JSON: {e}"]
        log.append(probs)
        if not probs:
            break
        prompt = (PROMPT.format(schema=sm.SCHEMA_V2) + "\n\nYour previous reply broke these schema rules; fix them "
                  "without cutting content and reply with the full JSON:\n- " + "\n- ".join(probs[:20])
                  + "\n\nPrevious reply:\n" + json.dumps(spec)[:20000])
    (out / "transcribe.json").write_text(json.dumps({"attempts": log}, indent=1))
    if spec:
        (out / "spec.json").write_text(json.dumps(spec, indent=1))
    print(key, "attempts", len(log), "problems", log[-1][:3], flush=True)


def unverified(key):
    """Numbers in the spec that the page's stored text does not contain (to check by eye)."""
    spec = json.loads((OUT / key / "spec.json").read_text())
    known = sm._all_numbers(g.page_meta(real(key)).get("text") or "")
    seen = {}
    for t in sm._strings(spec.get("slides", [])):
        for v in sm.numbers_in(t):
            if v not in known:
                seen.setdefault(v, t)
    total = sum(len(sm.numbers_in(t)) for t in sm._strings(spec.get("slides", [])))
    return total, seen


# --- renders --------------------------------------------------------------------------------------------------
def profile_of(key):
    """The bundled hand profile, or the auto profile of up to 5 other pages of the filing (as house.variants)."""
    slug = PAGES[key][1]
    if slug:
        return rp.load_style(slug)
    cache = OUT / key / "profile.json"
    if cache.exists():
        return json.loads(cache.read_text())
    refs, _ = g.references(task_of(key))
    prof = se.renderable(se.extract(refs, slug="auto"), base="neutral")
    accent = prof["palette"].get("accent")
    if not prof.get("panel_title") and accent and se._lum(se._rgb(accent)) >= 170:
        prof["panel_title"] = {"size": prof["body"]["size"], "color": prof["palette"].get("text", "101010")}
    cache.write_text(json.dumps(prof, indent=1))
    return prof


SUBTOTAL_FILL = {"JPM": "D3EADB", "CV": None}  # houses whose averages sit on a tinted band (by eye, these filings)


def fixes(key):
    """The page's profile with every wave 4 Q fix switched on (house.teardown). Fonts are never touched, so before
    and after draw in the same face."""
    prof = profile_of(key)
    bank = key.split("-")[0]
    tint = SUBTOTAL_FILL.get(bank) or ((prof.get("table") or {}).get("key_fill") if bank in SUBTOTAL_FILL else None)
    return house.teardown(prof, auto=not PAGES[key][1], subtotal_fill=tint)


def render(key, mode):
    out = OUT / key
    spec = json.loads((out / "spec.json").read_text())
    spec = {"spec": 2, "deck": dict(spec.get("deck") or {}, firm=house.FIRM), "slides": spec["slides"], "receipts": []}
    size = house.size_of(out / "real.jpg")
    base = profile_of(key) if mode == "before" else fixes(key)
    lay = spec["slides"][0].get("layout")
    opts = [{}, {"horizontal_bands": True}] if lay == "football_field" else [{}, {"column_fallback": True}] if lay == "tables" else [{}]
    log = {"errors": []}
    for scale in (1.0, 0.9, 0.8, 0.7, 0.6, 0.5):
        prof = copy.deepcopy(base)
        prof["body"]["size"] = base["body"]["size"] * scale
        for o in opts:
            try:
                rp.render(spec, out / f"{mode}.pptx", size, style=prof, **o)
            except (ValueError, KeyError, TypeError, IndexError, ZeroDivisionError, AttributeError) as e:
                log["errors"].append(f"{scale} {o}: {type(e).__name__}: {str(e)[:300]}")
                continue
            png = rp.to_png(out / f"{mode}.pptx", out, width=size[0])[0]
            png.rename(out / f"{mode}.png")
            log.update(scale=scale, opts=o, body_pt=round(prof["body"]["size"] * rp.W * size[1] / size[0] / rp.PT, 1))
            (out / f"{mode}.json").write_text(json.dumps(log, indent=1))
            print(key, mode, "scale", scale, o, "pt", log["body_pt"], "first error:", (log["errors"] or [""])[0][:160], flush=True)
            return
    (out / f"{mode}.json").write_text(json.dumps(log, indent=1))
    print(key, mode, "NO RENDER", log["errors"][0][:200], flush=True)


# --- structured diff ------------------------------------------------------------------------------------------
def _runs_len(mask):
    return [len(r) for r in mask.split(b"\x00") if r]


def measures(path):
    """One page image as the teardown's measures (fractions of page width / height)."""
    path = Path(path)
    cache = path.with_name(path.name + ".measures.json")
    if cache.exists() and cache.stat().st_mtime > path.stat().st_mtime:
        return json.loads(cache.read_text())
    p = se.Page(path)
    W, H = p.w, p.h
    m, f = se.measure_page(p), fd.features(path)
    dark = [sum(1 for v in row if v < 128) for row in p.L]
    y0, y1 = int(0.18 * H), int(0.90 * H)
    bh = (y1 - y0) // 8
    bands = [sum(dark[y0 + i * bh: y0 + (i + 1) * bh]) / (W * bh) for i in range(8)]
    col = [0] * W
    for row in p.ink:
        for x, v in enumerate(row):
            col[x] += v
    tot = sum(col) or 1
    cols32 = [sum(col[i * W // 32:(i + 1) * W // 32]) / tot for i in range(32)]
    tint = solid = 0
    long_rows = []
    lim = max(3, round(0.006 * H))
    for y in range(H):
        tm = bytes(map(lambda i, l, s: (not i) and (l < 240 or s >= 20), p.ink[y], p.L[y], p.S[y]))
        tint += sum(n for n in _runs_len(tm) if n >= 0.02 * W)
        runs = _runs_len(bytes(p.ink[y]))
        long_rows.append((max(runs, default=0), sum(n for n in runs if n >= 0.10 * W)))
    rules, y = [], 0
    while y < H:  # vertical runs of rows holding a long ink run: thin = rule, thick = solid fill
        if long_rows[y][1]:
            e = y
            while e < H and long_rows[e][1]:
                e += 1
            if e - y <= lim:
                if max(r[0] for r in long_rows[y:e]) >= 0.25 * W:
                    rules.append((e - y) / H)
            else:
                solid += sum(r[1] for r in long_rows[y:e])
            y = e
        else:
            y += 1
    body, title = m.get("body") or {}, m.get("title") or {}
    out = {"dark": f["dark"], "gap": f["gap"], "lines": f["bands"], "lower": f["lower"], "rows16": f["rows"],
           "right_align": f["right_align"], "bands8": bands, "cols32": cols32, "tint": tint / (W * H),
           "solid": solid / (W * H), "rules": len(rules), "rule_h": median(rules) if rules else None,
           "body_cap": body.get("cap"), "pitch": body.get("pitch"), "title_cap": title.get("cap"),
           "features": f}
    cache.write_text(json.dumps(out))
    return out


def _ratio(a, b):
    return a / b if a and b else None


def _sev(ratio, up, down):
    import math
    if not ratio:
        return 0.0
    return math.log(ratio) / math.log(up) if ratio >= 1 else math.log(ratio) / math.log(down)


def residuals(r, o):
    """Residuals of our render `o` against the real page `r`, and each defect type's severity (>= 1 is a defect;
    thresholds as registered in docs/research/protocols/Q-teardown.md)."""
    l1 = lambda a, b: sum(abs(x - y) for x, y in zip(a, b)) / 2
    res = {"density": _ratio(o["dark"], r["dark"]),
           "band_low": sum(1 for a, b in zip(o["bands8"], r["bands8"]) if b >= 0.005 and a < 0.5 * b),
           "band_ratio": [round(a / b, 2) if b >= 0.005 else None for a, b in zip(o["bands8"], r["bands8"])],
           "gap": o["gap"] - r["gap"], "gap_ours": o["gap"], "gap_real": r["gap"],
           "body": _ratio(o["body_cap"], r["body_cap"]), "title": _ratio(o["title_cap"], r["title_cap"]),
           "pitch": _ratio(o["pitch"], r["pitch"]), "lines": _ratio(o["lines"], r["lines"]),
           "columns": l1(o["cols32"], r["cols32"]), "align": o["right_align"] - r["right_align"],
           "rule_count": o["rules"] - r["rules"], "rule_h": _ratio(o["rule_h"], r["rule_h"]),
           "tint": o["tint"] - r["tint"], "solid": o["solid"] - r["solid"],
           "rows": l1(o["rows16"], r["rows16"]), "lower": o["lower"] - r["lower"],
           "layout_distance": fd.layout_distance(o["features"], r["features"])}
    sev = {"density": _sev(res["density"], 1.33, 0.75), "band-density": res["band_low"] / 2,
           "empty-band": res["gap"] / 0.05, "body-type": _sev(res["body"], 1.18, 0.85),
           "title-type": _sev(res["title"], 1.18, 0.85), "row-pitch": _sev(res["pitch"], 1.25, 0.80),
           "lines": _sev(res["lines"], 1.25, 0.75), "columns": res["columns"] / 0.20, "number-align": -res["align"] / 0.15,
           "rules": max(abs(res["rule_count"]) / 4, abs(_sev(res["rule_h"], 2, 0.5))),
           "fill": max(abs(res["tint"]), abs(res["solid"])) / 0.04,
           "vertical": max(res["rows"] / 0.25, abs(res["lower"]) / 0.15)}
    res["severity"] = {k: round(min(abs(v), 3), 2) for k, v in sev.items()}
    res["defects"] = sorted(k for k, v in sev.items() if abs(v) >= 1 and (k not in ("empty-band", "number-align") or v >= 1))
    return res


def style_pct(key, png):
    t = task_of(key)
    _, score_refs = g.references(t)
    floor, scale = g.floor_and_scale(t["bank"])
    cache = OUT / key / "refs.features.json"
    ref_f = json.loads(cache.read_text()) if cache.exists() else [fd.features(r) for r in score_refs]
    cache.write_text(json.dumps(ref_f))
    fc = house.span(ref_f, floor, scale)
    pct = lambda img: round(fd.progress(fd.set_distance(measures(img)["features"], ref_f, scale), fc["ceiling"], fc["floor"]), 1)
    return pct(png), pct(OUT / key / "real.jpg")


def diff(mode, keys=None):
    rows = {}
    for key in keys or PAGES:
        out = OUT / key
        if not (out / f"{mode}.png").exists():
            rows[key] = {"defects": ["no-render"], "severity": {"no-render": 3}}
            continue
        res = residuals(measures(out / "real.jpg"), measures(out / f"{mode}.png"))
        log = json.loads((out / f"{mode}.json").read_text())
        res["scale"], res["first_error"] = log["scale"], (log["errors"] or [None])[0]
        if log["scale"] < 1:
            res["defects"].append("no-render")
            res["severity"]["no-render"] = 3
        res["style_pct"], res["real_style_pct"] = style_pct(key, out / f"{mode}.png")
        rows[key] = res
        print(key, "measured", flush=True)
    (OUT / f"diff-{mode}.json").write_text(json.dumps(rows, indent=1))
    report(mode)


TYPES = ["density", "band-density", "empty-band", "body-type", "title-type", "row-pitch", "lines", "columns",
         "number-align", "rules", "fill", "vertical"]


def report(mode):
    rows = json.loads((OUT / f"diff-{mode}.json").read_text())
    f = lambda v, n=2: "  -  " if v is None else f"{v:5.{n}f}"
    print(f"{'key':10} dens  gap   body  title pitch lines cols  align rule# ruleh tint  solid rows  lower layd  style real  defects")
    for k, r in rows.items():
        if "density" not in r:
            print(f"{k:10} no render")
            continue
        print(f"{k:10}", f(r["density"]), f(r["gap"]), f(r["body"]), f(r["title"]), f(r["pitch"]), f(r["lines"]),
              f(r["columns"]), f(r["align"]), f"{r['rule_count']:5d}", f(r["rule_h"]), f(r["tint"]), f(r["solid"]),
              f(r["rows"]), f(r["lower"]), f(r["layout_distance"]), f(r["style_pct"], 0), f(r["real_style_pct"], 0),
              f"x{r['scale']}", " ".join(r["defects"]))
    for name, keys in (("all", list(rows)), ("dev", DEV), ("test", TEST)):
        sub = [rows[k] for k in keys if k in rows]
        ok = [r for r in sub if "density" in r]
        count = {t: sum(t in r["defects"] for r in sub) for t in TYPES + ["no-render"]}
        cost = {t: round(sum(r["severity"].get(t, 0) for r in sub if t in r["defects"]), 1) for t in count}
        print(f"\n{name}: {len(sub)} pages, defects (12 types) {sum(count[t] for t in TYPES)}, no-render {count['no-render']}")
        print("  type pages/cost: ", "  ".join(f"{t} {count[t]}/{cost[t]}" for t in sorted(count, key=lambda t: -cost[t])))
        if ok:
            med = lambda k: round(median(r[k] for r in ok if r.get(k) is not None), 3)
            print("  medians:", {k: med(k) for k in ("density", "gap", "body", "pitch", "lines", "layout_distance", "style_pct", "real_style_pct")})


def compare():
    """Before against after: per type, pages that had the defect and lost it, and pages that gained it; then the
    pages measured both times (a page that only draws after has no before residuals to compare)."""
    b, a = (json.loads((OUT / f"diff-{m}.json").read_text()) for m in ("before", "after"))
    for name, keys in (("all", list(PAGES)), ("dev", DEV), ("test", TEST)):
        both = [k for k in keys if "density" in b[k] and "density" in a[k]]
        n = lambda rows, ks: sum(len([d for d in rows[k]["defects"] if d != "no-render"]) for k in ks)
        med = lambda rows, f: round(median(rows[k][f] for k in both), 3)
        lay = [(a[k]["layout_distance"] < b[k]["layout_distance"]) - (a[k]["layout_distance"] > b[k]["layout_distance"]) for k in both]
        print(f"\n{name}: {len(keys)} pages; raised at house type {sum('no-render' in b[k]['defects'] for k in keys)} -> "
              f"{sum('no-render' in a[k]['defects'] for k in keys)}; never drawn {sum('density' not in b[k] for k in keys)} -> "
              f"{sum('density' not in a[k] for k in keys)}; defects (12 types, as registered) {n(b, keys)} -> {n(a, keys)}")
        print(f"  measured both times ({len(both)}): defects {n(b, both)} -> {n(a, both)}; layout distance median "
              f"{med(b, 'layout_distance')} -> {med(a, 'layout_distance')}, wins {lay.count(1)} losses {lay.count(-1)} ties {lay.count(0)}; "
              f"style % median {med(b, 'style_pct')} -> {med(a, 'style_pct')} (real {med(a, 'real_style_pct')}); "
              f"density median {med(b, 'density')} -> {med(a, 'density')}; gap median {med(b, 'gap')} -> {med(a, 'gap')}")
        if name == "all":
            for t in TYPES + ["no-render"]:
                had = [k for k in keys if t in b[k]["defects"]]
                print(f"  {t:13} had {len(had):2d}, lost {sum(t not in a[k]['defects'] for k in had):2d}, "
                      f"gained {sum(t in a[k]['defects'] for k in keys if k not in had):2d} "
                      f"(of which on pages newly drawn {sum(t in a[k]['defects'] for k in keys if 'density' not in b[k]):2d})")
            for k in both:
                print(f"  {k:10} layd {b[k]['layout_distance']:.2f} -> {a[k]['layout_distance']:.2f}  style {b[k]['style_pct']:5.0f} -> {a[k]['style_pct']:5.0f}  "
                      f"dens {b[k]['density']:.2f} -> {a[k]['density']:.2f}  gap {b[k]['gap']:+.2f} -> {a[k]['gap']:+.2f}  defects {len(b[k]['defects'])} -> {len(a[k]['defects'])}")


def holdout():
    """Out of sample, no model call: the checked specs of wave 2 G and wave 3 L (generated content), the model's own
    arrangement, in their auto profiles with the fixes off and on, against their real target pages."""
    rows = {}
    for root in (g.OUT, Path(str(g.OUT).replace("wave2-g", "wave3-l"))):
        for d in sorted(x for x in root.iterdir() if (x / "spec.json").exists() and (x / "profile.json").exists() and (x / "real.jpg").exists()):
            spec, prof = json.loads((d / "spec.json").read_text()), json.loads((d / "profile.json").read_text())
            if not spec.get("slides"):
                continue
            key = f"{root.name[-1]}-{d.name}"
            out = OUT / "holdout" / key
            out.mkdir(parents=True, exist_ok=True)
            size = house.size_of(d / "real.jpg")
            real = measures(shutil.copy(d / "real.jpg", out / "real.jpg"))
            spec = {"spec": 2, "deck": {"firm": house.FIRM}, "slides": spec["slides"][:1], "receipts": []}
            row = {}
            for mode, st in (("off", prof), ("on", house.teardown(prof))):
                try:
                    rp.render(spec, out / f"{mode}.pptx", size, style=st)
                except (ValueError, KeyError, TypeError) as e:
                    row[mode] = {"error": str(e)[:120]}
                    continue
                rp.to_png(out / f"{mode}.pptx", out, width=size[0])[0].rename(out / f"{mode}.png")
                r = residuals(real, measures(out / f"{mode}.png"))
                row[mode] = {k: r[k] for k in ("density", "gap", "gap_ours", "body", "layout_distance", "defects")}
            rows[key] = row
            print(key, {m: (v.get("error") or (round(v["density"], 2), round(v["gap_ours"], 3), round(v["layout_distance"], 2), len(v["defects"]))) for m, v in row.items()}, flush=True)
    (OUT / "holdout.json").write_text(json.dumps(rows, indent=1))
    both = [r for r in rows.values() if "error" not in r["off"] and "error" not in r["on"]]
    med = lambda m, f: round(median(r[m][f] for r in both), 3)
    lay = [(r["on"]["layout_distance"] < r["off"]["layout_distance"]) - (r["on"]["layout_distance"] > r["off"]["layout_distance"]) for r in both]
    print(f"specs {len(rows)}; draw off {sum('error' not in r['off'] for r in rows.values())}, on {sum('error' not in r['on'] for r in rows.values())}; "
          f"both {len(both)}: density {med('off', 'density')} -> {med('on', 'density')}, our gap {med('off', 'gap_ours')} -> {med('on', 'gap_ours')}, "
          f"gap over {house.MAX_GAP}: {sum(r['off']['gap_ours'] > house.MAX_GAP for r in both)} -> {sum(r['on']['gap_ours'] > house.MAX_GAP for r in both)}, "
          f"layout distance {med('off', 'layout_distance')} -> {med('on', 'layout_distance')} (wins {lay.count(1)}, losses {lay.count(-1)}, ties {lay.count(0)}), "
          f"defects {sum(len(r['off']['defects']) for r in both)} -> {sum(len(r['on']['defects']) for r in both)}")


# --- contact sheets -------------------------------------------------------------------------------------------
def sheet(key, width=760):
    """real | before | after side by side (stdlib BMP, then sips to PNG)."""
    out = OUT / key
    blank = (width, 8, [b"\xff" * (width * 3)] * 8, 3)  # a render that raised leaves its column empty
    imgs = [fd._load(p, width) if p.exists() else blank for p in (out / "real.jpg", out / "before.png", out / "after.png")]
    Hh = max(i[1] for i in imgs)
    pad, lines = b"\xff" * 3 * 12, []
    for y in range(Hh):
        line = b""
        for w, h, rows, n in imgs:
            row = rows[y] if y < h else b"\xff" * (w * n)
            line += (row if n == 3 else b"".join(row[i:i + 3] for i in range(0, w * 4, 4))) + pad
        lines.append(line + b"\x00" * (-len(line) % 4))
    Wt = sum(i[0] + 12 for i in imgs)
    data = b"".join(reversed(lines))
    bmp = out / "sheet.bmp"
    bmp.write_bytes(b"BM" + struct.pack("<IHHI", 54 + len(data), 0, 0, 54)
                    + struct.pack("<IiiHHIIiiII", 40, Wt, Hh, 1, 24, 0, len(data), 2835, 2835, 0, 0) + data)
    subprocess.run(["sips", "-s", "format", "png", str(bmp), "--out", str(OUT / f"sheet-{key}.png")], check=True, capture_output=True)
    bmp.unlink()


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "transcribe":
        with ThreadPoolExecutor(5) as ex:
            list(ex.map(transcribe, args or list(PAGES)))
    elif cmd == "verify":
        for k in args or list(PAGES):
            if (OUT / k / "spec.json").exists():
                total, miss = unverified(k)
                print(k, f"{total} numbers, {len(miss)} not in the stored text:", list(miss.items())[:12])
    elif cmd == "render":
        for k in args[1:] or list(PAGES):
            if (OUT / k / "spec.json").exists():
                render(k, args[0])
    elif cmd == "diff":
        diff(args[0], args[1:] or None)
    elif cmd == "compare":
        compare()
    elif cmd == "holdout":
        holdout()
    elif cmd == "report":
        report(args[0])
    elif cmd == "sheet":
        for k in args or list(PAGES):
            sheet(k)
