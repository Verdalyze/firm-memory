"""Wave 4 V: wider redraw forms (docs/research/protocols/V-forms.md, write-up docs/research/2026-12-23-wave4-v-forms.md).

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave4_v.py sweep OUT    # run 1: 478 frames
    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave4_v.py stats OUT    # run 1 numbers vs wave 3 K
    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave4_v.py decks OUT    # run 2: R's decks, both pools
    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave4_v.py look OUT     # contact sheets of new forms
"""
import json
import multiprocessing
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import wave3_k as k3
import wave4_r as r4
from firm_memory import compose as cp
from firm_memory import deck as dk
from firm_memory import render_pptx as rp

ROOT = Path("<workspace>")
OLD = ROOT / "firm-memory-wave3-k/sweep4/sweep.jsonl"
R_DECKS = ROOT / "firm-memory-wave4-r/decks/decks.json"
HELD = ROOT / "firm-memory-wave4-r/books/books.json"


def _pick(p):
    return {"slide": p["slide"], "family": p["family"], "form": p["form"], "page_form": cp.page_form(p["slide"]),
            "score": p["score"], "archetypes": sorted(p["archetypes"]), "sig_family": p["sig"]["family"],
            "opts": p["opts"]}


def _one(job):
    sid, fam, fi, style, size, slide = job
    t0 = time.monotonic()
    new = cp.distinct(slide, style=style, size=size, k=4, wide=True)
    cont, cache = [], {}

    def half(sl):
        key = repr(sl)
        if key not in cache:
            cache[key] = [_pick(p) for p in cp.distinct(sl, style=style, size=size, k=2, wide=True)["picked"]]
        return cache[key]
    if slide.get("layout") == "tables":
        bases = [("as written", slide)] + [(t, b) for t, b in cp.redrawn(slide, wide=True) if "+" not in t]
        for tag, base in bases:
            for split, a, b in cp.continuation(base):
                pa = half(a)
                pb = half(b) if pa else []
                if pa and pb:
                    cont.append({"base": tag, "split": split, "a": pa, "b": pb})
    fname = style if isinstance(style, str) or style is None else "auto"
    return {"content": sid, "family": fam, "frame": fi, "style": fname, "size": list(size),
            "new_picks": len(new["picked"]), "pool": new["pool"], "rejected": new["rejected"],
            "picks": [_pick(p) for p in new["picked"]], "continuation": cont,
            "profile": None if fname != "auto" else style, "seconds": round(time.monotonic() - t0, 1)}


def jobs(only=None):
    return [(sid, fam, i, st, z, sl) for sid, fam, frames, sl in k3.contents() for i, (st, z) in enumerate(frames)
            if not only or sid in only]


def sweep(out, only=None):
    out.mkdir(parents=True, exist_ok=True)
    js = jobs(only)
    js.sort(key=lambda j: -len(json.dumps(j[5])))  # heavy contents first
    with multiprocessing.Pool(12) as pool, open(out / "sweep.jsonl", "w") as f:
        for r in pool.imap_unordered(_one, js):
            f.write(json.dumps(r) + "\n")
            f.flush()
            print(r["content"], r["style"], r["size"], "picks", r["new_picks"], "cont", len(r["continuation"]),
                  r["seconds"], "s", flush=True)



# --- run 1 numbers -------------------------------------------------------------------------------------------------

def _rows(path):
    return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]


def _fkey(r):
    return (r["content"], r["style"], tuple(r["size"]), r["frame"])


def stats(out):
    old, new = {_fkey(r): r for r in _rows(OLD)}, {_fkey(r): r for r in _rows(out / "sweep.jsonl")}
    assert set(old) == set(new), (len(old), len(new))
    res = {}
    for name, rows in (("wave3-K", old), ("wave4-V", new)):
        n = lambda r: r.get("new_picks", 0)
        forms = lambda r: {cp.page_form(p["slide"]) for p in r["picks"]}
        by = defaultdict(int)
        for r in rows.values():
            by[r["content"]] = max(by[r["content"]], n(r))
        rej = Counter()
        for r in rows.values():
            rej.update(r["rejected"])
        res[name] = {"frames": len(rows), "contents": len(by),
                     "contents >=2": sum(v >= 2 for v in by.values()), "contents >=3": sum(v >= 3 for v in by.values()),
                     "frames >=2": sum(n(r) >= 2 for r in rows.values()), "frames >=3": sum(n(r) >= 3 for r in rows.values()),
                     "frames 0": sum(n(r) == 0 for r in rows.values()),
                     "frames with a choice of form": sum(len(forms(r)) >= 2 for r in rows.values()),
                     "forms picked": dict(Counter(p["form"] for r in rows.values() for p in r["picks"]).most_common()),
                     "page forms picked": dict(Counter(cp.page_form(p["slide"]) for r in rows.values() for p in r["picks"]).most_common()),
                     "rejected": dict(rej.most_common())}
    nr = new.values()
    res["wave4-V"]["frames 0 but a continuation pair"] = sum(r["new_picks"] == 0 and bool(r["continuation"]) for r in nr)
    res["wave4-V"]["frames with a continuation pair"] = sum(bool(r["continuation"]) for r in nr)
    res["wave4-V"]["frames 0 counting continuation"] = sum(r["new_picks"] == 0 and not r["continuation"] for r in nr)
    res["wave4-V"]["continuation bases"] = dict(Counter(c["base"] for r in nr for c in r["continuation"]).most_common())
    zero = Counter((r["content"]) for r in nr if r["new_picks"] == 0 and not r["continuation"])
    res["wave4-V"]["zero frames by content"] = dict(zero.most_common())
    res["moved"] = {"0 -> >=1": sum(n0 == 0 and new[kk]["new_picks"] > 0 for kk, n0 in ((kk, old[kk]["new_picks"]) for kk in old)),
                    ">=1 -> 0": sum(n0 > 0 and new[kk]["new_picks"] == 0 for kk, n0 in ((kk, old[kk]["new_picks"]) for kk in old))}
    res["seconds"] = sum(r["seconds"] for r in nr)
    (out / "stats.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ("zero frames by content",)} if isinstance(v, dict)
                      else v for k, v in res.items()}, indent=1))
    return res


# --- run 2: R's decks with both pools ------------------------------------------------------------------------------

def _cand(job):
    """Render one pick: its full signature (for the skeleton repeat), its PNG and image boxes (R's measure)."""
    name, style, size, slide, opts, d = job
    slide = k3.scrub(slide)
    m = cp.measure(slide, style, size)
    pptx = Path(d) / f"{name}.pptx"
    rp.render({"spec": 2, "deck": {"firm": "Kestrel Lane Advisory"}, "slides": [slide]}, pptx, tuple(size),
              style=style, **opts)
    png = rp.to_png(pptx, d, width=1200)[0]
    target = Path(d) / f"{name}.png"
    png.rename(target)
    return name, cp.signature(m), str(target), r4.boxes(target)


def _frames():
    return {f"{st or 'default'}@{z[0]}": (st, z) for st, z in r4.FRAMES}


def deck_pages(out, chains=False):
    """{deck: {"old"|"new": [page]}} for R's exact page lists, with every pick rendered."""
    rdecks = json.loads(R_DECKS.read_text())
    old = {(r["content"], r["style"], tuple(r["size"])): r for r in _rows(OLD)}
    new = {(r["content"], r["style"], tuple(r["size"])): r for r in _rows(out / "sweep.jsonl")}
    jobs, plan = [], {}
    for dn, (st, z) in _frames().items():
        contents = rdecks[dn]["contents"]
        types = [pg["type"] for pg in rdecks[dn]["pages"]]
        for pool, rows in (("old", old), ("new", new)):
            d = out / "decks" / dn / pool
            d.mkdir(parents=True, exist_ok=True)
            pages = []
            for i, (c, typ) in enumerate(zip(contents, types)):
                row = rows[(c, st, z)]
                cands = [{"name": f"p{i:02d}-{c}-{n}", "pick": p} for n, p in enumerate(row["picks"])]
                if chains and pool == "new":
                    for n, cc in enumerate(sorted(row.get("continuation") or [],
                                                  key=lambda cc: -(cc["a"][0]["score"] + cc["b"][0]["score"]))[:3]):
                        cands.append({"name": f"p{i:02d}-{c}-c{n}", "chain": [cc["a"][0], cc["b"][0]],
                                      "tag": f"{cc['base']} {cc['split']}"})
                pages.append({"content": c, "type": typ, "parallel": bool(i) and types[i - 1] == typ, "cands": cands})
                for cd in cands:
                    for m, p in enumerate(cd.get("chain") or [cd["pick"]]):
                        jobs.append((cd["name"] + (f"-{m}" if "chain" in cd else ""), st, z, p["slide"],
                                     p.get("opts") or {}, str(d)))
            plan[(dn, pool)] = pages
    with multiprocessing.Pool(10) as pool_:
        got = {(Path(j[5]).parent.name, Path(j[5]).name, r[0]): r for j, r in zip(jobs, pool_.map(_cand, jobs))}
    decks = {}
    for (dn, pool), pages in plan.items():
        out_pages = []
        for pg in pages:
            cands = []
            for cd in pg["cands"]:
                def el(p, nm):
                    _, sig, png, ib = got[(dn, pool, nm)]
                    return {"score": p["score"], "form": cp.page_form(p["slide"]), "sig": sig,
                            "boxes": dk.sig_boxes(sig), "png": png, "img_boxes": ib, "variant": p.get("form")}
                if "chain" in cd:
                    ch = [el(p, f"{cd['name']}-{m}") for m, p in enumerate(cd["chain"])]
                    cands.append({"score": round(sum(e["score"] for e in ch) / 2, 4), "form": ch[0]["form"],
                                  "chain": ch, "variant": "continuation: " + cd["tag"]})
                else:
                    cands.append(el(cd["pick"], cd["name"]))
            out_pages.append({"content": pg["content"], "type": pg["type"], "parallel": pg["parallel"],
                              "candidates": cands})
        decks.setdefault(dn, {})[pool] = out_pages
    return decks


def _flat(pages, picks):
    """The deck as printed: every page of every chosen candidate, with its parallel flag."""
    els, par = [], []
    for i, (pg, k) in enumerate(zip(pages, picks)):
        for n, e in enumerate(dk._chain(pg["candidates"][k])):
            els.append(e)
            par.append(pg["parallel"] if n == 0 else True)
    return els, par[1:]


def measure(pages, picks):
    els, par = _flat(pages, picks)
    forms = [e["form"] for e in els]
    skel = [cp.difference(a["sig"], b["sig"])[0] < cp.DISTINCT for a, b in zip(els, els[1:])]
    img = [r4.layout_iou(a["img_boxes"], b["img_boxes"]) >= r4.REPEAT for a, b in zip(els, els[1:])]
    chosen = [pg["candidates"][k] for pg, k in zip(pages, picks)]
    return {"picks": picks, "forms": forms, "variants": [c["variant"] for c in chosen],
            "scores": [c["score"] for c in chosen], "skeleton_repeats": skel, "img_repeats": img, "parallel": par,
            **dk.rhythm(forms, img, par), "skeleton_repeat_rate": sum(skel) / max(len(skel), 1)}


METHODS = {"greedy": None, "dp_R": {}, "dp_amended": {"skeleton": True, "exempt_parallel": False},
           "dp_amended_0.425": {"skeleton": True, "exempt_parallel": False, "target": 0.425}}


def pooled(ms):
    trans = sum(len(m["forms"]) - 1 for m in ms)
    same = sum(m["same_form_rate"] * (len(m["forms"]) - 1) for m in ms) / trans
    skel = sum(sum(m["skeleton_repeats"]) for m in ms) / trans
    imgnp = [sum(m["repeat_nonparallel"][0] for m in ms), sum(m["repeat_nonparallel"][1] for m in ms)]
    sc = [s for m in ms for s in m["scores"]]
    return {"pages": sum(len(m["forms"]) for m in ms), "transitions": trans, "same_form_rate": round(same, 3),
            "d_held_0.338": round(abs(same - 0.338), 3), "d_all_0.425": round(abs(same - 0.425), 3),
            "skeleton_repeat_rate": round(skel, 3), "img_repeat_nonparallel": imgnp,
            "same_form_and_img_repeat": round(sum(m["same_form_and_repeat"] * (len(m["forms"]) - 1) for m in ms) / trans, 3),
            "mean_score": round(sum(sc) / len(sc), 4)}


def run_decks(out, chains=False):
    decks = deck_pages(out, chains)
    rep = {"decks": {}, "pooled": {}}
    for dn, pools in decks.items():
        rep["decks"][dn] = {}
        for pool, pages in pools.items():
            singles = [[c for c in pg["candidates"] if "chain" not in c] for pg in pages]
            row = {"pages": len(pages), "picks": [len(c) for c in singles],
                   "pages >=2 variants": sum(len(c) >= 2 for c in singles),
                   "pages with a choice of form": sum(len({x["form"] for x in c}) >= 2 for c in singles),
                   "contents": [pg["content"] for pg in pages]}
            for meth, kw in METHODS.items():
                picks = dk.greedy(pages) if kw is None else dk.choose(pages, **kw)
                row[meth] = measure(pages, picks)
                if chains or pool == "old" or meth in ("greedy", "dp_amended"):
                    els, _ = _flat(pages, picks)
                    r4.sheet([(e["png"], f"{n + 1}. {e['form']} ({e['variant']}) {e['score']:.3f}"
                               + (f" skel={'REP' if row[meth]['skeleton_repeats'][n - 1] else 'new'}" if n else ""), None)
                              for n, e in enumerate(els)], out / "decks" / f"{dn}-{pool}-{meth}{'-chains' if chains else ''}.png",
                             cols=4, cell=360)
            rep["decks"][dn][pool] = row
    for pool in ("old", "new"):
        rep["pooled"][pool] = {meth: pooled([rep["decks"][dn][pool][meth] for dn in decks]) for meth in METHODS}
        rep["pooled"][pool]["pages >=2 variants"] = sum(rep["decks"][dn][pool]["pages >=2 variants"] for dn in decks)
        rep["pooled"][pool]["pages with a choice of form"] = sum(rep["decks"][dn][pool]["pages with a choice of form"] for dn in decks)
        rep["pooled"][pool]["pages"] = sum(rep["decks"][dn][pool]["pages"] for dn in decks)
    o, n = rep["pooled"]["old"]["dp_amended"], rep["pooled"]["new"]["dp_amended"]
    rep["decision"] = {"closer_to_held": n["d_held_0.338"] < o["d_held_0.338"],
                       "skeleton_not_higher": n["skeleton_repeat_rate"] <= o["skeleton_repeat_rate"],
                       "score_loss": round(o["mean_score"] - n["mean_score"], 4)}
    rep["decision"]["better"] = (rep["decision"]["closer_to_held"] and rep["decision"]["skeleton_not_higher"]
                                 and rep["decision"]["score_loss"] <= 0.02)
    name = "decks-chains.json" if chains else "decks.json"
    (out / name).write_text(json.dumps(rep, indent=1, default=str))
    print(json.dumps({"pooled": rep["pooled"], "decision": rep["decision"]}, indent=1))
    return rep



# --- looking at every new form ---------------------------------------------------------------------------------------

NEW_TAGS = ("peer columns", "peer strip", "date columns", "premia columns", "cards", "ranges table")


def _style(r):
    return r["profile"] if r["style"] == "auto" else r["style"]


def look(out, per=12):
    """One contact sheet per new form: up to `per` picks showing it (spread over contents and frames), plus every
    continuation pair's two pages for up to `per` frames."""
    rows = _rows(out / "sweep.jsonl")
    d = out / "look"
    d.mkdir(parents=True, exist_ok=True)
    groups = defaultdict(list)
    for r in rows:
        for n, p in enumerate(r["picks"]):
            for t in NEW_TAGS:
                if t in p["form"].split("+") or (t == "cards" and "cards" in p["form"]):
                    groups[t].append((r, n, p))
            if "key row" in p["archetypes"] and any(x["cells"][0].strip().lower().startswith("median")
                                                    for q in cp._all_panels(p["slide"]) for x in q.get("rows", [])
                                                    if x.get("style") == "highlight" and x.get("cells")):
                groups["median key row"].append((r, n, p))
    jobs, items = [], defaultdict(list)
    for t, lst in groups.items():
        seen, pick = set(), []
        for r, n, p in sorted(lst, key=lambda x: (x[0]["content"], x[0]["style"] or "", x[0]["size"])):
            if (r["content"], r["style"]) in seen:
                continue
            seen.add((r["content"], r["style"]))
            pick.append((r, n, p))
        for r, n, p in pick[:per]:
            name = f"{t.replace(' ', '_')}-{r['content']}@{r['size'][0]}_{r['style'] or 'default'}-{n}".replace(":", "-")
            jobs.append((name, _style(r), r["size"], p["slide"], p.get("opts") or {}, str(d)))
            items[t].append((name, f"{r['content']} {r['style'] or 'default'}@{r['size'][0]} {p['form']} {p['score']:.3f}"))
    conts = [r for r in rows if r["continuation"]]
    for r in sorted(conts, key=lambda r: (r["content"], r["style"] or ""))[:per]:
        c = max(r["continuation"], key=lambda c: c["a"][0]["score"] + c["b"][0]["score"])
        for h in ("a", "b"):
            name = f"cont-{r['content']}@{r['size'][0]}_{r['style'] or 'default'}-{h}".replace(":", "-")
            jobs.append((name, _style(r), r["size"], c[h][0]["slide"], c[h][0].get("opts") or {}, str(d)))
            items["continuation"].append((name, f"{r['content']} {r['style'] or 'default'}@{r['size'][0]} {c['base']} "
                                                f"{c['split']} page {h} {c[h][0]['form']}"))
    with multiprocessing.Pool(10) as pool:
        got = {r[0]: r for r in pool.map(_cand, jobs)}
    for t, its in items.items():
        r4.sheet([(got[nm][2], cap, None) for nm, cap in its], out / f"look-{t.replace(' ', '_')}.png", cols=4, cell=420)
        print(t, len(its))



def _base(job):
    """Wave 3 K's distinct (wide off) on today's renderer: separates renderer drift from the new forms."""
    sid, fam, fi, style, size, slide = job
    new = cp.distinct(slide, style=style, size=size, k=4)
    fname = style if isinstance(style, str) or style is None else "auto"
    return {"content": sid, "family": fam, "frame": fi, "style": fname, "size": list(size),
            "new_picks": len(new["picked"]), "pool": new["pool"], "rejected": new["rejected"],
            "picks": [_pick(p) for p in new["picked"]], "profile": None if fname != "auto" else style}


def base(out):
    out.mkdir(parents=True, exist_ok=True)
    js = sorted(jobs(), key=lambda j: -len(json.dumps(j[5])))
    with multiprocessing.Pool(12) as pool, open(out / "base.jsonl", "w") as f:
        for r in pool.imap_unordered(_base, js):
            f.write(json.dumps(r) + "\n")
            f.flush()


if __name__ == "__main__":
    cmd, out = sys.argv[1], Path(sys.argv[2])
    if cmd == "sweep":
        sweep(out)
    elif cmd == "base":
        base(out)
    elif cmd == "stats":
        stats(out)
    elif cmd == "look":
        look(out)
    elif cmd == "decks":
        run_decks(out, chains="--chains" in sys.argv)
