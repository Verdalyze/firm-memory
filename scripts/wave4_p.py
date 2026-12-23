"""Wave 4 P: exemplar-grid generation against compose+fit (wave 3 L) on L's 13 tasks
(docs/research/protocols/P-exemplar.md, docs/research/2026-12-23-wave4-p-exemplar.md).

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
      uv run python scripts/wave4_p.py dev [KEY ...]    # wave 2 G's tasks only: development
    ... wave4_p.py pour [KEY ...]     # no calls: L's spec in the exemplar grid
    ... wave4_p.py grid [KEY ...]     # the model writes against the grid (a valid spec on disk is reused)
    ... wave4_p.py frames             # no calls: the overflow ladder on wave 3 K's 274 frames with no pick
    ... wave4_p.py score              # style %, strict validity and geometry for every arm -> results.json
    ... wave4_p.py sheet              # contact sheets: real exemplar | ours
"""
import json
import multiprocessing
import re
import shutil
import statistics
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import fidelity_validate as fv
import wave2_g_pipeline as g
import wave3_l_fit as wl
from firm_memory import compose as cp
from firm_memory import exemplar as ex
from firm_memory import fidelity as fd
from firm_memory import fit as ft
from firm_memory import house, llm
from firm_memory import spec as sm
from firm_memory import style_extract as se
from _workspace import WORKSPACE

ROOT = WORKSPACE
OUT = ROOT / "firm-memory-wave4-p"
L_OUT, K_SWEEP = ROOT / "firm-memory-wave3-l", ROOT / "firm-memory-wave3-k/sweep4/sweep.jsonl"
MODEL, BUDGET, TRIES = "claude-sonnet-5-5", 45, 3
TASKS = [k for k in wl.TASKS if not k.startswith("GC-")]   # L's 13
DEV = ["LE-DCF", "EV-DCF", "CV-FF", "MO-FF", "MQ-FF"]
ARMS = ("pour", "grid", "pour2", "grid2")   # the "2" arms: re-rendered after the post-hoc fixes, reported apart
_lock, _calls = threading.Lock(), [0]


def ask(prompt):
    with _lock:
        if _calls[0] >= BUDGET:
            raise RuntimeError("call budget spent")
        _calls[0] += 1
        (OUT / "calls.txt").write_text(str(_calls[0]))
    return llm.ask(prompt, cwd=OUT, model=MODEL, tools="", timeout=900)


def task_of(key):
    return g.task_of(key) if key in DEV else wl.task_of(key)


def allowed(t):
    """Wave 2 G's leakage rule, every page: same bank and filing, the target's own book when it has 3 or more,
    never the target, never a page of the target's slide type."""
    target = str(g.CORPUS / t["slide"])
    typ = t["slide_type"].strip().lower()
    same = lambda p: (g.page_meta(p).get("slide_type") or "").strip().lower() in (typ, "dcf" if "discounted" in typ else typ)
    pages = [p for p in fv.template_pages(g.CORPUS, t["accession"], fv.norm_bank(t["bank"]), cap=400)
             if p != target and not same(p)]
    own = [p for p in pages if Path(p).parent == Path(target).parent]
    return own if len(own) >= 3 else pages


def setup(key):
    """(task, frame, generation refs, scoring refs without the exemplar)."""
    t = task_of(key)
    refs, score_refs = g.references(t)
    ranked = ex.retrieve(t["slide_type"], [(p, g.page_meta(p)) for p in allowed(t)], str(g.CORPUS / t["slide"]))
    for page in ranked:
        fr = ex.frame(page, refs)
        if fr["boxes"]:
            break
    else:
        raise RuntimeError(f"{key}: no page with a measurable grid")
    return t, fr, refs, [p for p in score_refs if p != fr["exemplar"]]


def strict(page, fr):
    ok, why = ex.valid(page, fr["profile"], fr["size"])
    return why if not ok else ""


def emit(key, arm, slide, fr, t, extra=None):
    """Pour, render, and write result.json for one arm of one task."""
    out = OUT / arm / key
    out.mkdir(parents=True, exist_ok=True)
    res = ex.pour(slide, fr)
    fr = res["frame"]
    row = {"key": key, "arm": arm, "exemplar": fr["exemplar"], "boxes": fr["boxes"], "body": fr["body"],
           "log": res["log"], "renders": res["ok"], "pages": len(res["pages"]), **(extra or {})}
    (out / "frame.json").write_text(json.dumps(fr, indent=1))
    (out / "pages.json").write_text(json.dumps(res["pages"], indent=1))
    if res["ok"]:
        pngs = ex.render(res["pages"], fr, out / "page.pptx", png_width=fr["size"][0])
        row["png"] = [str(p) for p in pngs]
        row["strict"] = [strict(p, fr) for p in res["pages"]]
        row["numbers"] = sum(len(sm.numbers_in(s)) for s in sm._strings(res["pages"][:1]))
    shutil.copy(fr["exemplar"], out / "exemplar.jpg")
    shutil.copy(g.CORPUS / t["slide"], out / "real.jpg")
    (out / "result.json").write_text(json.dumps(row, indent=1))
    print(arm, key, Path(fr["exemplar"]).stem[-10:], "boxes", len(fr["boxes"]), "pages", row["pages"], row["log"],
          "strict", row.get("strict"), flush=True)
    return row


def pour(key, src=L_OUT, arm="pour"):
    t, fr, _, _ = setup(key)
    spec = json.loads((src / key / "spec.json").read_text())
    if not spec.get("slides"):
        print(arm, key, "no spec on disk")
        return
    emit(key, arm, spec["slides"][0], fr, t)


def grid(key, arm="grid"):
    """The model writes against the grid: up to TRIES attempts; layout problems are feedback until the last
    attempt, content problems always. Arm "grid2" (post hoc, after the fixes) reuses the valid specs of "grid"."""
    t, fr, _, _ = setup(key)
    out = OUT / arm / key
    out.mkdir(parents=True, exist_ok=True)
    prev = json.loads((out / "result.json").read_text()) if (out / "result.json").exists() else {}
    first = OUT / "grid" / key
    if arm != "grid" and not prev.get("valid") and (first / "result.json").exists() \
            and json.loads((first / "result.json").read_text()).get("valid"):
        prev = json.loads((first / "result.json").read_text())
        shutil.copy(first / "spec.json", out / "spec.json")
    proxy = (g.CORPUS / "edgar" / t["accession"] / "proxy.txt").read_text()
    facts = sm.v2_facts(t, proxy)
    prof, size = fr["profile"], fr["size"]
    b = ft.budget(prof, size)
    n = [0]

    def probe(spec):
        n[0] += 1
        if not spec.get("slides"):
            return ["Provide a slide in the slides list."]
        sl = ft.tidy(spec["slides"][0], prof, b)
        probs = [f"do not name {x} anywhere on the slide; it is prepared by {ex.FIRM}: {s!r}"
                 for s in sm._strings([sl]) for x in g.FORBID if re.search(rf"(?<!\w){re.escape(x)}(?!\w)", s, re.I)]
        probs += ft.thin(sl, t["slide_type"]) + sm.role_warnings(spec, facts) + ft.date_warnings(spec, facts)
        res = ex.pour(sl, fr)
        if not res["ok"]:
            probs.append("the page cannot be drawn in the grid: " + "; ".join(res["log"])[:300])
        elif n[0] < TRIES:   # layout feedback, measured; the last attempt keeps what the ladder made of it
            if len(res["pages"]) > 1:
                first = res["pages"][0]
                kept = sum(len(p.get("rows") or []) for p in first.get("panels") or [])
                total = sum(len(p.get("rows") or []) for p in sl.get("panels") or [])
                probs.append(f"the content does not fit the grid on one page: {kept} of your {total} table rows fit "
                             f"(log: {', '.join(res['log'])}). Cut to what the boxes hold: drop the least important "
                             "rows, shorten cells that wrap, or move a small panel beside another in the same box")
            why = strict(res["pages"][0], fr)
            if why.startswith("orphan band"):
                probs.append(f"the page as drawn in the grid: {why}. Add rows of the kind this page carries (more "
                             "disclosed peers or deals, statistics rows, metric columns) until the boxes are 70-100% full")
            elif why and not why.startswith(("stretched", "does not fit")):
                probs.append(f"the page as drawn in the grid: {why}")
        return probs

    pack = (g.PACK + "\n\n" + ex.describe(fr)
            + ("" if prof.get("subtitle") else "\n\nThis profile has no subtitle slot. Set subtitle to an empty string.")
            + f"\n\nNever write the name of a real bank or adviser ({', '.join(g.FORBID)}) on the slide; it is "
              f"prepared by {ex.FIRM}. Cite the company's proxy statement instead.")
    attempts, asked = [], []
    if prev.get("valid"):
        spec, probs = json.loads((out / "spec.json").read_text()), []
    else:
        spec, probs = sm.make_spec(t, pack, lambda p: asked.append(1) or ask(p), ex.FIRM, version=2,
                                   proxy_text=proxy, probe=probe, tries=TRIES, history=attempts)
    (out / "spec.json").write_text(json.dumps(spec, indent=1))
    extra = {"calls": len(asked) + prev.get("calls", 0), "valid": not probs, "problems": probs[:10],
             "attempts": attempts or prev.get("attempts", []),
             "roles": (sm.role_warnings(spec, facts) + ft.date_warnings(spec, facts)) if spec else []}
    if spec.get("slides"):
        emit(key, arm, ft.tidy(spec["slides"][0], prof, b), fr, t, extra)
    else:
        (out / "result.json").write_text(json.dumps({"key": key, "arm": arm, **extra}, indent=1))
        print(arm, key, "no spec", probs[:3])


# ---------- scoring ----------

def geometry(png, fr_page, lay_ex):
    """Typeface-neutral distances of a rendered page from the exemplar, in % of the page (protocol measure 4)."""
    try:
        lay = se.measure_layout(png)
    except Exception as e:  # a page the measure cannot read is reported, not hidden
        return {"error": repr(e)[:120]}
    m, e = lay["page"], lay_ex["page"]
    d = lambda a, b: None if a is None or b is None else round(abs(a - b) * 100, 2)
    out = {"title_top": d((m["title"] or {}).get("top"), (e["title"] or {}).get("top")),
           "title_cap": d((m["title"] or {}).get("cap"), (e["title"] or {}).get("cap")),
           "content_top": d(m["content_top"], e["content_top"]), "margin": d(m["margin"], e["margin"]),
           "notes_bottom": d((m["notes"] or {}).get("bottom"), (e["notes"] or {}).get("bottom"))}
    out["panel_iou"] = _iou(lay["boxes"], lay_ex["boxes"])
    return out


def _iou(a, b, n=200):
    """Union-of-boxes IoU on an n x n grid."""
    def mask(boxes):
        s = set()
        for q in boxes:
            for y in range(int(q["y"] * n), int((q["y"] + q["h"]) * n)):
                for x in range(int(q["x"] * n), int((q["x"] + q["w"]) * n)):
                    s.add((x, y))
        return s
    A, B = mask(a), mask(b)
    return round(len(A & B) / len(A | B), 3) if A | B else None


def score():
    rows = {}
    for key in TASKS:
        t, fr, refs, score_refs = setup(key)
        floor, scale = g.floor_and_scale(t["bank"])
        ref_f = [fd.features(r) for r in score_refs]
        fc = house.span(ref_f, floor, scale)
        lay_ex = se.measure_layout(fr["exemplar"])

        ex_f, real_f = fd.features(fr["exemplar"]), fd.features(g.CORPUS / t["slide"])

        def one(png):
            f = fd.features(png)
            return {"style_pct": round(fd.progress(fd.set_distance(f, ref_f, scale), fc["ceiling"], fc["floor"]), 1),
                    # wave 4 Q's layout distance (added after the run, on the controller's note): lower is closer
                    "layout_to_exemplar": round(fd.layout_distance(f, ex_f), 3),
                    "layout_to_real": round(fd.layout_distance(f, real_f), 3),
                    "gap": round(f["gap"], 3), "dark": round(f["dark"], 4), "geometry": geometry(png, fr, lay_ex)}

        real = g.CORPUS / t["slide"]
        row = {"bank": t["bank"], "slide_type": t["slide_type"], "exemplar": fr["exemplar"],
               "exemplar_type": g.page_meta(fr["exemplar"]).get("slide_type"), "score_refs": len(score_refs),
               "template": fc, "real": dict(one(real), numbers=len(sm.numbers_in(g.page_meta(real).get("text") or ""))),
               "exemplar_self": one(fr["exemplar"])}
        lres = json.loads((L_OUT / key / "result.json").read_text())
        lv = [dict(one(v["png"]), numbers=v["numbers"], family=v["family"], l_style=v.get("style_pct"))
              for v in lres["variants"]]   # rank order: first is L's top pick
        row["L"] = {"valid": bool(lv), "variants": lv}
        for arm in ARMS:
            p = OUT / arm / key / "result.json"
            if not p.exists():
                continue
            r = json.loads(p.read_text())
            a = {k: r.get(k) for k in ("pages", "log", "renders", "strict", "numbers", "calls", "valid", "problems", "roles")}
            if r.get("png"):
                a.update(one(r["png"][0]))
            content_ok = r.get("valid", True) if arm.startswith("grid") else lres["valid"]
            a["strict_valid"] = bool(r.get("renders") and content_ok and not any(r.get("strict") or ["x"]))
            row[arm] = a
        rows[key] = row
        print(key, "real", row["real"]["style_pct"], "L", [v["style_pct"] for v in lv],
              {a: (row[a].get("style_pct"), row[a]["strict_valid"]) for a in ARMS if a in row}, flush=True)
    (OUT / "results.json").write_text(json.dumps(rows, indent=1))
    summary(rows)


def summary(rows=None):
    rows = rows or json.loads((OUT / "results.json").read_text())
    med = lambda xs: round(statistics.median(xs), 1) if xs else None
    out = {"tasks": len(rows), "real_style_median": med([r["real"]["style_pct"] for r in rows.values()]),
           "L_valid_tasks": sum(r["L"]["valid"] for r in rows.values()),
           "L_top_style_median": med([r["L"]["variants"][0]["style_pct"] for r in rows.values() if r["L"]["variants"]]),
           "L_best_style_median": med([max(v["style_pct"] for v in r["L"]["variants"]) for r in rows.values() if r["L"]["variants"]])}
    for arm in ARMS:
        have = {k: r for k, r in rows.items() if arm in r and r[arm].get("style_pct") is not None}
        paired = [(r[arm]["style_pct"], r["L"]["variants"][0]["style_pct"], max(v["style_pct"] for v in r["L"]["variants"]))
                  for r in have.values() if r["L"]["variants"]]
        out[arm] = {"pages_rendered": len(have), "style_median": med([r[arm]["style_pct"] for r in have.values()]),
                    "strict_valid_tasks": sum(r[arm]["strict_valid"] for r in rows.values() if arm in r),
                    "paired": len(paired), "paired_diff_median_vs_L_top": med([a - b for a, b, _ in paired]),
                    "wins_vs_L_top": sum(a > b for a, b, _ in paired),
                    "paired_diff_median_vs_L_best": med([a - c for a, _, c in paired]),
                    "wins_vs_L_best": sum(a > c for a, _, c in paired),
                    "gap_median": med([r[arm]["gap"] * 100 for r in have.values()]),
                    "dark_over_real_median": round(statistics.median(r[arm]["dark"] / r["real"]["dark"] for r in have.values()), 2) if have else None,
                    "multi_page_tasks": sum((r[arm].get("pages") or 1) > 1 for r in have.values())}
    geo = {}
    for arm, pick in (("L", lambda r: r["L"]["variants"][0] if r["L"]["variants"] else None),
                      *((a, lambda r, a=a: r.get(a)) for a in ARMS), ("real", lambda r: r["real"])):
        gs = [pick(r).get("geometry") for r in rows.values() if pick(r) and pick(r).get("geometry")]
        geo[arm] = {k: med([x[k] for x in gs if x.get(k) is not None]) for k in
                    ("title_top", "title_cap", "content_top", "margin", "notes_bottom")}
        geo[arm]["panel_iou"] = round(statistics.median(x["panel_iou"] for x in gs if x.get("panel_iou") is not None), 3) if gs else None
        geo[arm]["n"] = len(gs)
        ps = [pick(r) for r in rows.values() if pick(r) and pick(r).get("layout_to_real") is not None]
        geo[arm]["layout_to_exemplar"] = round(statistics.median(p["layout_to_exemplar"] for p in ps), 3) if ps else None
        geo[arm]["layout_to_real"] = round(statistics.median(p["layout_to_real"] for p in ps), 3) if ps else None
    out["geometry_median_abs_diff_pct_of_page"] = geo
    out["L_dark_over_real_median"] = round(statistics.median(
        r["L"]["variants"][0]["dark"] / r["real"]["dark"] for r in rows.values() if r["L"]["variants"]), 2)
    (OUT / "summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


# ---------- wave 3 K's 274 frames ----------

def _frame_job(job):
    sid, fi, style, size, slide = job
    own = ex.valid(slide, style, size)
    res = ex.paginate(slide, style, size)
    return {"content": sid, "frame": fi, "own": "VALID" if own[0] else own[1][:100], "ok": res["ok"],
            "pages": len(res["pages"]), "log": res["log"],
            "after": ["" if v[0] else v[1][:100] for v in (ex.valid(p, style, size) for p in res["pages"])]}


def frames():
    import wave3_k as wk
    zero = {(r["content"], r["frame"]) for r in map(json.loads, K_SWEEP.read_text().splitlines()) if r["new_picks"] == 0}
    jobs = [(sid, i, st, z, sl) for sid, _, fs, sl in wk.contents() for i, (st, z) in enumerate(fs) if (sid, i) in zero]
    with multiprocessing.Pool(10) as pool:
        rows = pool.map(_frame_job, jobs)
    (OUT / "frames.json").write_text(json.dumps(rows, indent=1))
    kind = lambda w: ("valid" if w == "VALID" else "fit" if w.startswith("does") else "type" if w.startswith("type") else
                      "overlap" if w.startswith("'") else w.split(":")[0].split(" table")[0])
    for name, sub in (("all", rows), ("DCF", [r for r in rows if "DCF" in r["content"]])):
        why = {}
        for r in sub:
            e = why.setdefault(kind(r["own"]), [0, 0])
            e[0] += 1
            e[1] += r["ok"]
        print(name, "frames", len(sub), "valid after ladder", sum(r["ok"] for r in sub),
              "multi-page", sum(r["ok"] and r["pages"] > 1 for r in sub), {k: f"{v[1]}/{v[0]}" for k, v in sorted(why.items())})


# ---------- contact sheets ----------

def _bmp_rows(path, height, td):
    """(width, rows top-down as RGB bytes) of an image resampled to `height` px."""
    import struct
    import subprocess
    out = Path(td) / (Path(path).stem + ".bmp")
    subprocess.run(["sips", "--resampleHeight", str(height), "-s", "format", "bmp", str(path), "--out", str(out)],
                   check=True, capture_output=True)
    d = out.read_bytes()
    off, (w, h), bpp = struct.unpack_from("<I", d, 10)[0], struct.unpack_from("<ii", d, 18), struct.unpack_from("<H", d, 28)[0] // 8
    stride = (w * bpp + 3) & ~3
    rows = [bytes(b for x in range(w) for b in d[off + y * stride + x * bpp: off + y * stride + x * bpp + 3])
            for y in range(abs(h))]
    return w, rows[::-1] if h > 0 else rows


def side_by_side(images, out, height=600, gap=12):
    """One PNG of the images left to right at the same height (stdlib BMP, then sips)."""
    import struct
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        parts = [_bmp_rows(p, height, td) for p in images]
        h = min(len(r) for _, r in parts)
        W = sum(w for w, _ in parts) + gap * (len(parts) - 1)
        stride = (W * 3 + 3) & ~3
        body = bytearray()
        for y in range(h - 1, -1, -1):
            row = (b"\xff" * (gap * 3)).join(r[y] for _, r in parts)
            body += row + b"\0" * (stride - len(row))
        bmp = Path(td) / "sheet.bmp"
        bmp.write_bytes(b"BM" + struct.pack("<IHHI", 54 + len(body), 0, 0, 54)
                        + struct.pack("<IiiHHIIiiII", 40, W, h, 1, 24, 0, len(body), 2835, 2835, 0, 0) + bytes(body))
        subprocess.run(["sips", "-s", "format", "png", str(bmp), "--out", str(out)], check=True, capture_output=True)
    return out


def sheet():
    """Contact sheets: one PNG per task, arm and page (real exemplar | ours), and an index.html that also shows
    wave 3 L's top-ranked page."""
    d = OUT / "sheets"
    d.mkdir(exist_ok=True)
    html = ["<!doctype html><meta charset=utf-8><title>Wave 4 P: exemplar | ours</title><style>body{font:14px Arial;margin:20px}"
            "img{width:100%;border:1px solid #999}h3{margin:18px 0 4px}.l{width:40%}</style>"
            "<h1>Wave 4 P: real exemplar (left) | ours (right)</h1>"]
    res = json.loads((OUT / "results.json").read_text()) if (OUT / "results.json").exists() else {}
    for key in TASKS:
        for arm in ("grid2", "pour2", "grid", "pour"):
            p = OUT / arm / key / "result.json"
            if not p.exists():
                continue
            r = json.loads(p.read_text())
            a = (res.get(key) or {}).get(arm) or {}
            for i, png in enumerate(r.get("png") or [], 1):
                name = f"{key}-{arm}-p{i}.png"
                side_by_side([OUT / arm / key / "exemplar.jpg", png], d / name)
                html.append(f"<h3>{key} · {arm} · page {i} of {r['pages']} · style {a.get('style_pct')}% · "
                            f"strict {'valid' if a.get('strict_valid') else 'not valid'}</h3><img src='{name}'>")
        lres = json.loads((L_OUT / key / "result.json").read_text())
        if lres["variants"]:
            shutil.copy(lres["variants"][0]["png"], d / f"{key}-L-top.png")
            html.append(f"<h3>{key} · wave 3 L top-ranked (baseline)</h3><img class=l src='{key}-L-top.png'>")
    (d / "index.html").write_text("\n".join(html))
    print(d / "index.html")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    r_set = set((g.CORPUS / "bench/set-r.txt").read_text().split())
    assert not r_set & {wl.TASKS[k] for k in TASKS if isinstance(wl.TASKS[k], str)}, "set-R task in the list"
    _calls[0] = int((OUT / "calls.txt").read_text()) if (OUT / "calls.txt").exists() else 0
    cmd, keys = sys.argv[1], [a for a in sys.argv[2:] if not a.startswith("--")]

    def each(fn, ks, workers=4):
        def safe(k):
            try:
                fn(k)
            except Exception as e:  # one task's failure must not stop the batch
                import traceback
                print(k, "failed:", repr(e)[:300], traceback.format_exc()[-600:], file=sys.stderr, flush=True)
        with ThreadPoolExecutor(workers) as pool:
            list(pool.map(safe, ks))

    if cmd == "dev":
        each(lambda k: pour(k, g.OUT, "dev"), keys or DEV)
    elif cmd == "pour":
        each(pour, keys or TASKS)
    elif cmd == "grid":
        each(grid, keys or TASKS)
        print("calls so far:", _calls[0])
    elif cmd == "post":   # post hoc: the same content after the fixes found by looking at the first run
        each(lambda k: pour(k, L_OUT, "pour2"), keys or TASKS)
        each(lambda k: grid(k, "grid2"), keys or TASKS)
        print("calls so far:", _calls[0])
    elif cmd == "frames":
        frames()
    elif cmd == "score":
        score()
    elif cmd == "summary":
        summary()
    elif cmd == "sheet":
        sheet()
