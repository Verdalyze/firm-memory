"""Wave 5 AG: the opt-in improvements as one best configuration, end to end (docs/research/protocols/AG-integrate.md,
board: docs/research/protocols/Board4-human.md). No model calls.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf uv run python scripts/wave5_ag.py CMD
      gnotes                 # house notes bottoms for the 8 auto (wave 2 G) frames, by OCR of the filing's other pages
      sweep ARM [ARM ...]    # test 1: K's 478 frames (arms: ARMS)
      stats                  # test 1 numbers
      exact                  # test 3 on best's sweep
      pages                  # test 2: the 20 Q pages, arms w / aec / best, then score
    ... uv run --with pillow python scripts/wave5_ag.py board   # board 4 (pillow only for image masking)
"""
import copy
import json
import multiprocessing
import re
import sys
import time
from collections import Counter
from pathlib import Path
from statistics import median

import wave3_k as k3
from firm_memory import collide, house
from firm_memory import compose as cp
from firm_memory import render_pptx as rp
from _workspace import WORKSPACE

ROOT = WORKSPACE
OUT = ROOT / "firm-memory-wave5-ag"
K_OLD = ROOT / "firm-memory-wave3-k/sweep4/sweep.jsonl"
TABLES = dict(cp.STRICT, tables=True)
BEST = {"calib": True, "anchor": True, "wide": True, "balance": "stretch", "tables": True, "conventions": True}
ARMS = {
    "ktoday": {"calib": False, "anchor": False, "wide": False, "balance": False, "tables": False, "conventions": False},
    "best": dict(BEST),  # continuation pairs were registered as reported beside; dropped: hour-long jobs on dense DCF pages
    "best-calib": dict(BEST, calib=False, anchor=False),
    "best-wide": dict(BEST, wide=False),
    "best-balance": dict(BEST, balance=False),
    "best-tables": dict(BEST, tables=False),
    "best+centre": dict(BEST, balance=True),
    "best-anchor": dict(BEST, anchor=False, only_auto=True),
}


# --- auto-frame notes anchor --------------------------------------------------------------------------------------
def gnotes():
    """AE's house notes bottom (median over the filing's other pages with >= 2 notes blocks) for wave 2 G's tasks."""
    import shutil
    import wave2_g_pipeline as g
    import wave5_ae_notes_type as ae
    ae.OUT = OUT  # OCR cache and binary here, not in AE's folder
    (OUT / "bin").mkdir(parents=True, exist_ok=True)
    src = ROOT / "firm-memory-wave5-ae/bin/ocr"
    if src.exists() and not (OUT / "bin/ocr").exists():
        shutil.copy(src, OUT / "bin/ocr")
    res = {}
    for name in g.TASKS:
        refs = g.references(g.task_of(name))[1]
        blocks = [b for b in (ae.seed_block(r) for r in ae.ocr(refs).values()) if b]
        res[name] = round(median(b["bottom"] for b in blocks), 4) if len(blocks) >= 2 else None
        print(name, len(refs), len(blocks), res[name], flush=True)
    (OUT / "gnotes.json").write_text(json.dumps(res, indent=1))


def _gn():
    f = OUT / "gnotes.json"
    return json.loads(f.read_text()) if f.exists() else {}


def profile(style, sid, arm, gn=None):
    """The profile a frame is drawn in under `arm` (None: the default house, which takes no profile piece)."""
    if style is None or not arm["calib"]:
        return style
    named = isinstance(style, str)
    p = house.calibrate(house.teardown(rp.load_style(style) if named else style, auto=not named))
    if not named and arm["anchor"]:
        b = (gn if gn is not None else _gn()).get(sid.split(":", 1)[-1])
        if b:
            p["fit"]["calib"]["notes"] = {"bottom": b}
    return p


# --- test 1 -------------------------------------------------------------------------------------------------------
def _pick(p):
    return {"slide": p["slide"], "form": p["form"], "page_form": cp.page_form(p["slide"]), "score": p["score"],
            "archetypes": sorted(p["archetypes"]), "framed": bool(p["slide"].get("frame")),
            "advice": p.get("advice")}


def _one(job):
    arm_name, sid, fam, fi, style, size, slide, gn = job
    arm = ARMS[arm_name]
    t0 = time.monotonic()
    prof = profile(style, sid, arm, gn)
    kw = dict(style=prof, size=tuple(size), bank=style if isinstance(style, str) else None, wide=arm["wide"],
              balance=arm["balance"], limits=TABLES if arm["tables"] else cp.STRICT)
    try:
        new = cp.distinct(slide, k=4, conventions=arm["conventions"], **kw)
    except Exception as e:  # noqa: BLE001 - a frame that cannot be composed has no variant
        new = {"picked": [], "pool": 0, "rejected": {"error": 1}, "error": f"{type(e).__name__}: {e}"[:160]}
    cont = []
    if arm.get("continuation") and slide.get("layout") == "tables":
        cache = {}

        def half(sl):
            key = repr(sl)
            if key not in cache:
                try:
                    cache[key] = [_pick(p) for p in cp.distinct(sl, k=2, **kw)["picked"]]
                except Exception:  # noqa: BLE001
                    cache[key] = []
            return cache[key]
        for tag, base in [("as written", slide)] + [(t, b) for t, b in cp.redrawn(slide, wide=arm["wide"]) if "+" not in t]:
            for split, a, b in cp.continuation(base):
                pa = half(a)
                pb = half(b) if pa else []
                if pa and pb:
                    cont.append({"base": tag, "split": split, "a": pa[:1], "b": pb[:1]})
    fname = style if isinstance(style, str) or style is None else "auto"
    return {"arm": arm_name, "content": sid, "family": fam, "frame": fi, "style": fname, "size": list(size),
            "new_picks": len(new["picked"]), "pool": new["pool"], "rejected": new["rejected"], "error": new.get("error"),
            "picks": [_pick(p) for p in new["picked"]], "continuation": cont, "seconds": round(time.monotonic() - t0, 1)}


def sweep(arms):
    gn = _gn()
    for name in arms:
        out = OUT / "sweep" / f"{name}.jsonl"
        out.parent.mkdir(parents=True, exist_ok=True)
        js = [(name, sid, fam, i, st, z, sl, gn) for sid, fam, frames, sl in k3.contents() for i, (st, z) in enumerate(frames)
              if not ARMS[name].get("only_auto") or not (st is None or isinstance(st, str))]
        done = {(r["content"], r["frame"]) for r in _rows(out)} if out.exists() else set()  # resume
        js = [j for j in js if (j[1], j[3]) not in done]
        js.sort(key=lambda j: -len(json.dumps(j[6])))
        t0 = time.time()
        with multiprocessing.Pool(15) as pool, open(out, "a") as f:
            for r in pool.imap_unordered(_one, js):
                f.write(json.dumps(r) + "\n")
                f.flush()
        print(name, len(js), "frames,", round(time.time() - t0), "s wall", flush=True)


def _rows(path):
    return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]


def _key(r):
    return (r["content"], r["frame"])


def summary(rows):
    n = lambda r: r["new_picks"]
    rej = Counter()
    for r in rows:
        rej.update(r["rejected"])
    return {"frames": len(rows), "zero": sum(n(r) == 0 for r in rows), ">=2": sum(n(r) >= 2 for r in rows),
            ">=3": sum(n(r) >= 3 for r in rows),
            "choice of form": sum(len({cp.page_form(p["slide"]) for p in r["picks"]}) >= 2 for r in rows),
            "zero counting continuation": sum(n(r) == 0 and not r.get("continuation") for r in rows),
            "with a continuation pair": sum(bool(r.get("continuation")) for r in rows),
            "errors": sum(bool(r.get("error")) for r in rows), "rejected": dict(rej.most_common()),
            "cpu seconds": round(sum(r.get("seconds", 0) for r in rows))}


def stats():
    res = {"K (sweep4)": summary(_rows(K_OLD))}
    arms = {f.stem: {_key(r): r for r in _rows(f)} for f in sorted((OUT / "sweep").glob("*.jsonl"))}
    base = arms.get("ktoday")
    for name, rows in arms.items():
        s = summary(list(rows.values()))
        if base and name != "ktoday":
            s["gained vs K-today"] = sum(base[k]["new_picks"] == 0 and r["new_picks"] > 0 for k, r in rows.items())
            s["lost vs K-today"] = sum(base[k]["new_picks"] > 0 and r["new_picks"] == 0 for k, r in rows.items())
        if "best" in arms and name not in ("best", "ktoday"):
            b = arms["best"]
            s["gained vs best"] = sum(b[k]["new_picks"] == 0 and r["new_picks"] > 0 for k, r in rows.items())
            s["lost vs best"] = sum(b[k]["new_picks"] > 0 and r["new_picks"] == 0 for k, r in rows.items())
        if name == "best":
            picks = [p for r in rows.values() for p in r["picks"]]
            s["forms picked"] = dict(Counter(p["form"] for p in picks).most_common())
            s["page forms picked"] = dict(Counter(p["page_form"] for p in picks).most_common())
            s["framed picks"] = sum(p["framed"] for p in picks)
            on = ("palette", "source_units")  # AA recommends these two; formats and alignment are too noisy
            s["advice (picks flagged, recommended checks)"] = {c: sum(bool((p.get("advice") or {}).get(c)) for p in picks) for c in on}
            s["advice (picks flagged, not recommended)"] = {c: sum(bool((p.get("advice") or {}).get(c)) for p in picks)
                                                           for c in ("formats", "alignment")}
            by_house = Counter(r["style"] or "default" for r in rows.values() if r["new_picks"] == 0)
            s["zero by house"] = dict(by_house)
        res[name] = s
    (OUT / "stats.json").write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        print(k, {kk: vv for kk, vv in v.items() if kk not in ("rejected",)})
    return res


# --- test 3 -------------------------------------------------------------------------------------------------------
NUM = re.compile(r"\(?-?[$€£]?\d[\d,.]*%?x?\)?")
SKIP = {"row", "col", "span", "from", "to", "per_row", "rows_n", "w", "h", "size", "pt", "format", "frame", "style"}


def toks(o):
    if isinstance(o, str):
        return [t.strip("()$") for t in NUM.findall(o)]
    if isinstance(o, dict):
        return [t for k, v in o.items() if k not in SKIP for t in toks(v)]
    if isinstance(o, list):
        return [t for v in o for t in toks(v)]
    return []


def _val(t):
    try:
        return float(t.replace(",", "").rstrip("%x").strip("()$€£") or "nan")
    except ValueError:
        return t


def foreign(page, source):
    """Number tokens `page` shows that `source` does not ((cont'd) and footnote markers 1-3 aside). A token matches
    a source token of the same value, so the renderer's "12.00" for a source "12" is not foreign."""
    have = {_val(t) for t in toks(source)}
    return {t for t in set(toks(page)) - set(toks(source)) - {"1", "2", "3"} if _val(t) not in have}


def exact(arm="best"):
    src = {sid: sl for sid, fam, frames, sl in k3.contents()}
    bad, n = Counter(), 0
    for r in _rows(OUT / "sweep" / f"{arm}.jsonl"):
        pages = [p["slide"] for p in r["picks"]] + [x[0]["slide"] for c in r["continuation"] for x in (c["a"], c["b"])]
        for sl in pages:
            n += 1
            for t in foreign(sl, src[r["content"]]):
                bad[(r["content"], t)] += 1
    res = {"pages": n, "foreign tokens": len(bad), "examples": [list(k) + [v] for k, v in bad.most_common(20)]}
    (OUT / f"exact-{arm}.json").write_text(json.dumps(res, indent=1))
    print(res)


# --- test 2 -------------------------------------------------------------------------------------------------------
def _w():
    import wave4_w_fit as w
    w.TMP = OUT / "tmp"
    return w


def page_profile(arm, key):
    import wave5_ae_notes_type as ae
    w = _w()
    if arm == "w":
        return w.calibrated(key)
    return ae.arm_profile("w" if w.q.PAGES[key][1] else "aeanchor", key)  # aec and best: AE's composite


def _drawn(prof, scale, floor):
    pr = copy.deepcopy(prof)
    pr["body"]["size"] = prof["body"]["size"] * scale
    if floor is not None:
        pr["fit"] = {**(pr.get("fit") or {}), "body": floor / scale}
    return pr


def page(arm, key, out):
    """Draws page `key` under `arm` into out/{arm}.pptx/.png; returns the log W's score reads."""
    w = _w()
    q = w.q
    prof = page_profile(arm, key)
    size = house.size_of(q.OUT / key / "real.jpg")
    floor = (prof.get("fit") or {}).get("body")
    pptx = out / f"{arm}.pptx"
    share, scale, opts, err, least = w.draw(key, prof, pptx, floor=floor)
    log = {"share": share, "least": least, "scale": scale, "opts": opts, "first_error": err, "house_pt": w.house_pt(prof, size)}
    if share is not None and arm == "best":
        spec = w.spec_of(key)
        b = cp.distribute(spec["slides"][0], _drawn(prof, scale, floor), size, tighten=())
        log["balance"] = b["step"] if b else None
        if b and b["step"] != "as drawn":
            rp._USED.clear()
            try:
                rp.render(dict(spec, slides=[b["slide"]]), pptx, size, style=b["style"], **opts)
                used = rp._USED or [w.house_pt(prof, size)]
                log.update(share=max(used) / log["house_pt"], least=min(used) / log["house_pt"])
            except (ValueError, KeyError, TypeError, IndexError, ZeroDivisionError, AttributeError) as e:
                log["balance"] = f"failed, first drawing kept: {e}"[:120]
                w.draw(key, prof, pptx, floor=floor)
    (out / f"{arm}.png").unlink(missing_ok=True)
    if share is not None:
        rp.to_png(pptx, out, width=size[0])[0].rename(out / f"{arm}.png")
        xml = cp.read(pptx)["xml"]
        log.update(collisions=[list(c) for c in collide.collisions(xml)][:5],
                   collisions_tables=[list(c) for c in collide.collisions(xml, tables=True)][:5],
                   overflow=w.overflow(pptx)[:8], wrapped=w.wrapped(pptx))
    (out / f"{arm}.json").write_text(json.dumps(log, indent=1))
    return log


def _page_job(job):
    arm, key = job
    out = OUT / "pages" / key
    out.mkdir(parents=True, exist_ok=True)
    log = page(arm, key, out)
    print(key, arm, {k: v for k, v in log.items() if k not in ("opts",)}, flush=True)
    return key, arm


PAGE_ARMS = ("w", "aec", "best")


def pages():
    w = _w()
    with multiprocessing.Pool(10) as pool:
        list(pool.imap_unordered(_page_job, [(a, k) for a in PAGE_ARMS for k in w.q.PAGES]))
    score_pages()


def score_pages():
    w = _w()
    q = w.q
    rows = {}
    for key in q.PAGES:
        real = q.measures(q.OUT / key / "real.jpg")
        spec = json.loads((q.OUT / key / "spec.json").read_text())
        for arm in PAGE_ARMS:
            out = OUT / "pages" / key
            log = json.loads((out / f"{arm}.json").read_text())
            r = rows.setdefault(key, {})[arm] = {"share": log["share"], "least": log["least"], "scale": log["scale"],
                                                 "balance": log.get("balance")}
            if log["share"] is None:
                r["primary"] = r["primary_tables"] = False
                continue
            res = q.residuals(real, q.measures(out / f"{arm}.png"))
            r.update(gap=res["gap_ours"], layd=res["layout_distance"], collisions=len(log["collisions"]),
                     collisions_tables=len(log["collisions_tables"]), overflow=len(log["overflow"]))
            clean = log["scale"] == 1.0 and not log["collisions"] and not log["overflow"] and r["gap"] <= house.MAX_GAP
            r["primary"] = bool(clean and log["least"] >= 0.95)
            r["primary_tables"] = bool(r["primary"] and not log["collisions_tables"])
            r["foreign"] = sorted(foreign(_drawn_spec(out / f"{arm}.pptx"), spec["slides"]))
    (OUT / "pages.json").write_text(json.dumps(rows, indent=1))
    for arm in PAGE_ARMS:
        d = [k for k in rows if rows[k][arm]["share"] is not None]
        print(f"{arm:5} draws {len(d)}; primary {sum(rows[k][arm]['primary'] for k in rows)}/20; with table collisions "
              f"{sum(rows[k][arm]['primary_tables'] for k in rows)}/20; layout distance median "
              f"{median(rows[k][arm]['layd'] for k in d):.3f}; foreign number tokens {sum(len(rows[k][arm]['foreign']) for k in d)}")
    for a, b in (("w", "best"), ("aec", "best")):
        both = [k for k in rows if rows[k][a]["share"] is not None and rows[k][b]["share"] is not None]
        sg = [(rows[k][b]["layd"] < rows[k][a]["layd"] - 1e-9) - (rows[k][b]["layd"] > rows[k][a]["layd"] + 1e-9) for k in both]
        lost = [k for k in rows if rows[k][a]["primary"] and not rows[k][b]["primary"]]
        gain = [k for k in rows if rows[k][b]["primary"] and not rows[k][a]["primary"]]
        print(f"{a} -> {b}: layout distance better {sg.count(1)}, worse {sg.count(-1)}, equal {sg.count(0)}; primary gained {gain}, lost {lost}")
    print("balance steps (best):", Counter(str(rows[k]["best"]["balance"]) for k in rows))


def _drawn_spec(pptx):
    """The drawn text of a deck's first slide, as a list of strings (exactness on what was actually drawn)."""
    xml = cp.read(pptx)["xml"]
    return [t for t in re.findall(r"<a:t>([^<]*)</a:t>", xml)]


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "gnotes":
        gnotes()
    elif cmd == "sweep":
        sweep(args)
    elif cmd == "stats":
        stats()
    elif cmd == "exact":
        exact(*(args or ["best"]))
    elif cmd == "pages":
        pages()
    elif cmd == "score":
        score_pages()
    elif cmd == "board":
        import wave5_ag_board
        wave5_ag_board.build()
