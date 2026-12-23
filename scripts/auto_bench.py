"""AUTO benchmark: autonomous deck generation from source frames and a house profile only, no exemplar page
(docs/research/protocols/AUTO-bench.md). No model calls.

    cd <repo> && env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
        uv run python scripts/auto_bench.py CMD [options]
      reference                          # real-bank reference: practice table, numbers/page, pixel space (corpus)
      run   [--config NAME] [--split dev|heldout|all] [--generator MOD:FUNC] [--chooser MOD:FUNC] [--pairer MOD:FUNC]
                                         # generate, choose, render and measure every deck of the split
      score [--config NAME] [--split ...] # per-deck and pooled metrics from a run (also printed by run)

A config is a page generator and a deck chooser. The default ("best") is wave 5 AG's best configuration:
calibrated house profile, distinct(k=4, wide, balance="stretch", table collisions), deck.choose(skeleton=True,
exempt_parallel=False). Another arm plugs in its own with --generator / --chooser (signatures: `generator(slide,
house, size) -> [candidate]`, a candidate being {"slide", "score", "sig", "style", "opts"}; `chooser(pages) ->
[index per page]`, pages as deck.choose takes them). Outputs go to OUT/<config>/ (outside the repo).
"""
import hashlib
import importlib
import json
import math
import multiprocessing
import re
import sys
from collections import Counter
from pathlib import Path
from statistics import mean, median
from _workspace import WORKSPACE

ROOT = WORKSPACE
OUT = ROOT / "firm-memory-auto/bench"
REPO = Path(__file__).resolve().parents[1]
SPLIT_FILE = REPO / "docs/research/protocols/AUTO-bench-split.json"
CORPUS = REPO / "corpus"
if not (CORPUS / "edgar").exists():  # a worktree has no corpus; the main checkout does
    CORPUS = ROOT / "Firm_Memory_Verdalyze/corpus"
DECK = {"company": "", "firm": "Kestrel Lane Advisory", "date": "", "status": ""}
GRAPH_KINDS = {"columns", "line", "ring", "timeline", "bridge"}
GRAPH_FORMS = {"chart", "mixed", "football_field", "bridge"}
REAL_SAMPLE = 240  # real check-half analysis pages measured in pixels (space reference)


# --- data shape (same rule for real pages and our frames: title + all text) --------------------------------------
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
SHAPES = ("bridge", "range", "peer", "composition", "time series", "single kpi", "text", "other")


def data_shape(title, text):
    """Data shape of a page from its title and all its text: a title keyword class, else by counts (<= 3 numbers:
    text; <= 8: single KPI; >= 4 distinct periods: time series; else other)."""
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
    """Every string a slide spec holds (geometry and style keys left out)."""
    if isinstance(o, str):
        return [o]
    if isinstance(o, dict):
        return [s for k, v in o.items() if k not in _SKIP for s in strings(v)]
    if isinstance(o, list):
        return [s for v in o for s in strings(v)]
    if isinstance(o, (int, float)) and not isinstance(o, bool):
        return [str(o)]
    return []


def frame_shape(slide):
    return data_shape(slide.get("title", ""), " ".join(strings({k: v for k, v in slide.items() if k != "title"})))


# --- visual form ------------------------------------------------------------------------------------------------
def _panels(slide):
    return slide.get("panels", []) + [p for k in ("side", "below") for p in (slide.get(k) or {}).get("panels", [])]


def form(slide):
    from firm_memory.deck import form_of
    return form_of(slide)


def kinds(slide):
    """Finer visual kind of a page: football field, or the sorted set of its panel kinds (table, text, cards, ...)."""
    if slide.get("layout") == "football_field":
        return "football field"
    m = {"labelled": "table", "grid": "table", "bullets": "text"}
    return "+".join(sorted({m.get(p.get("kind"), p.get("kind")) for p in _panels(slide)})) or "empty"


def is_graph(slide):
    return slide.get("layout") == "football_field" or bool({p.get("kind") for p in _panels(slide)} & GRAPH_KINDS)


def graph_eligible(slide):
    """The content admits a graph: it is one, or a wide redraw of its numbers is one."""
    from firm_memory import compose as cp
    return is_graph(slide) or any(is_graph(b) for _, b in cp.redrawn(slide, wide=True))


# --- deck-level variety -------------------------------------------------------------------------------------------
def entropy(xs):
    c, n = Counter(xs), len(xs)
    return -sum(v / n * math.log2(v / n) for v in c.values()) if n else 0.0


def longest_run(xs):
    best = run = 0
    for i, x in enumerate(xs):
        run = run + 1 if i and x == xs[i - 1] else 1
        best = max(best, run)
    return best


# --- pixels: space measures (same on our PNGs and real JPGs) ---------------------------------------------------
TOP, BOTTOM, MID_GAP = 0.15, 0.90, 0.05  # content band of the page height; an interior gap this tall counts


def space(img):
    """img = (w, h, rows, n) as fidelity._load returns it. Content band = rows TOP..BOTTOM of the page height.
    fill: share of content-band rows with ink; cover: share of 32 x 24 grid cells of the band with ink; band: the
    tallest inkless run of rows in the band (lead, interior or tail) as a share of page height; mid_gaps: interior
    inkless runs >= MID_GAP of page height (between inked rows)."""
    w, h, rows, n = img
    y0, y1 = int(TOP * h), int(BOTTOM * h)
    gx, gy = 32, 24
    cells = set()
    row_ink = []
    for y in range(y0, y1):
        row = rows[y]
        inked = False
        for x in range(w):
            b, g, r = row[x * n], row[x * n + 1], row[x * n + 2]
            lo, hi = min(r, g, b), max(r, g, b)
            if lo < 215 or hi - lo > 60:
                inked = True
                cells.add((x * gx // w, (y - y0) * gy // max(y1 - y0, 1)))
        row_ink.append(inked)
    runs, cur, start = [], 0, 0
    for i, v in enumerate(row_ink + [True]):
        if not v:
            cur, start = cur + 1, start if cur else i
        elif cur:
            runs.append((start, cur))
            cur = 0
    last = len(row_ink)
    mid = [c for s, c in runs if s > 0 and s + c < last and c >= MID_GAP * h]
    return {"fill": sum(row_ink) / max(len(row_ink), 1), "cover": len(cells) / (gx * gy),
            "band": max((c for _, c in runs), default=0) / h, "mid_gaps": len(mid)}


def space_of(path, width=400):
    from firm_memory import fidelity
    return space(fidelity._load(Path(path), width=width))


# --- drawn text, type sizes, exactness -------------------------------------------------------------------------
_T = re.compile(r"<a:t>([^<]*)</a:t>")
_SZ = re.compile(r'<a:(?:rPr|defRPr|endParaRPr)[^>]* sz="(\d+)"')


def drawn_text(xml):
    return _T.findall(xml)


_SP = re.compile(r"<p:sp>.*?</p:sp>", re.S)


def tick_text(xml):
    """Text of the renderer's axis tick labels (shapes named "Tick ..."): a derived scale, not a data claim."""
    return [t for sp in _SP.findall(xml) if 'name="Tick ' in sp for t in _T.findall(sp)]


def type_sizes(xml):
    """Distinct font sizes (pt) set on text runs of a slide."""
    return sorted({int(s) / 100 for s in _SZ.findall(xml)})


def numbers(texts):
    return sum(len(NUM.findall(t)) for t in texts)


# --- real-bank reference (corpus annotations, split by filing) --------------------------------------------------
def half(accession):
    """'fit' or 'check': a fixed split of filings by hash."""
    return "fit" if int(hashlib.sha1(accession.encode()).hexdigest(), 16) % 2 == 0 else "check"


def real_pages():
    """[(accession, jpg, annotation)] for every annotated analysis page of the EDGAR corpus (furniture left out)."""
    sys.path.insert(0, str(Path(__file__).parent))
    from wave4_r import form_of as real_form
    out = []
    for f in sorted((CORPUS / "edgar").glob("*/*/*.json")):
        try:
            ann = json.loads(f.read_text())
        except ValueError:
            continue
        if not isinstance(ann, dict) or "slide_type" not in ann:
            continue
        jpg = f.with_suffix(".jpg")
        if not jpg.exists() or real_form(ann) == "furniture":
            continue
        out.append((f.parent.parent.name, jpg, ann))
    return out


def practice(pages):
    """{shape: {form: share}} and {shape: n} over (shape, form) pairs."""
    by = {}
    for s, f in pages:
        by.setdefault(s, Counter())[f] += 1
    return ({s: {f: v / sum(c.values()) for f, v in c.most_common()} for s, c in by.items()},
            {s: sum(c.values()) for s, c in by.items()})


def reference():
    sys.path.insert(0, str(Path(__file__).parent))
    from wave4_r import form_of as real_form
    rows = []
    for acc, jpg, ann in real_pages():
        rows.append({"acc": acc, "half": half(acc), "jpg": str(jpg), "form": real_form(ann),
                     "shape": data_shape(ann.get("title", ""), ann.get("text", "")),
                     "numbers": len(NUM.findall(ann.get("text", ""))), "graph": real_form(ann) in GRAPH_FORMS})
    fit = [r for r in rows if r["half"] == "fit"]
    chk = [r for r in rows if r["half"] == "check"]
    table, n = practice([(r["shape"], r["form"]) for r in fit])
    modal = {s: max(d, key=d.get) for s, d in table.items()}
    held = {"pages": len(chk), "modal agreement": mean(modal.get(r["shape"]) == r["form"] for r in chk),
            "mean P(form|shape)": mean(table.get(r["shape"], {}).get(r["form"], 0) for r in chk),
            "by shape": {s: {"n": sum(r["shape"] == s for r in chk),
                             "modal agreement": round(mean(modal.get(s) == r["form"] for r in chk if r["shape"] == s), 3)}
                         for s in SHAPES if any(r["shape"] == s for r in chk)}}
    sample = sorted(chk, key=lambda r: hashlib.sha1(r["jpg"].encode()).hexdigest())[:REAL_SAMPLE]
    with multiprocessing.Pool(10) as pool:
        sp = pool.map(space_of, [r["jpg"] for r in sample])
    nums = sorted(r["numbers"] for r in chk)
    q = lambda xs, p: xs[min(len(xs) - 1, int(p * len(xs)))]
    ref = {"pages": {"fit": len(fit), "check": len(chk)}, "practice": table, "practice n": n, "modal": modal,
           "practice check": held, "graph share (check)": mean(r["graph"] for r in chk),
           "forms (check)": dict(Counter(r["form"] for r in chk).most_common()),
           "numbers per page (check)": {"p25": q(nums, 0.25), "median": q(nums, 0.5), "p75": q(nums, 0.75)},
           "space (check sample)": {"pages": len(sp), **{k: {"p25": q(sorted(s[k] for s in sp), 0.25),
                                                             "median": q(sorted(s[k] for s in sp), 0.5),
                                                             "p75": q(sorted(s[k] for s in sp), 0.75)}
                                                         for k in ("fill", "cover", "band", "mid_gaps")}}}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    (OUT.parent / "reference.json").write_text(json.dumps(ref, indent=1))
    print(json.dumps({k: v for k, v in ref.items() if k not in ("practice",)}, indent=1))
    return ref


def load_reference():
    return json.loads((OUT.parent / "reference.json").read_text())


# --- the frames and decks ----------------------------------------------------------------------------------------
def split():
    return json.loads(SPLIT_FILE.read_text())


def contents():
    sys.path.insert(0, str(Path(__file__).parent))
    import wave3_k as k3
    return {sid: sl for sid, fam, frames, sl in k3.contents()}


def decks(which="all"):
    """[(deck id, house, size, [content ids])] of the split: each content group in each house frame."""
    sp = split()
    groups = [g for s in (("dev", "heldout") if which == "all" else (which,)) for g in sp["splits"][s]]
    return [(f"{g}@{h}@{z[0]}", h, tuple(z), sp["decks"][g]) for g in groups for h in sp["houses"] for z in sp["sizes"]]


# --- the default config: wave 5 AG best ------------------------------------------------------------------------
def best_profile(house_name):
    from firm_memory import house
    from firm_memory import render_pptx as rp
    return house.calibrate(house.teardown(rp.load_style(house_name), auto=False))


def best_generator(slide, house_name, size):
    from firm_memory import compose as cp
    prof = best_profile(house_name)
    res = cp.distinct(slide, k=4, style=prof, size=tuple(size), bank=house_name, wide=True, balance="stretch",
                      limits=dict(cp.STRICT, tables=True))
    return [{"slide": p["slide"], "score": p["score"], "sig": p["sig"], "style": p.get("style", prof),
             "opts": p["opts"]} for p in res["picked"]]


def best_chooser(pages):
    from firm_memory import deck
    return deck.choose(pages, skeleton=True, exempt_parallel=False)


def fallback(slide, house_name, size):
    """The page as written in the house profile, when no generated layout is valid; [] if it does not render."""
    from firm_memory import compose as cp
    prof = best_profile(house_name)
    m = cp.measure(slide, prof, tuple(size), deck=DECK)
    if "error" in m:
        return []
    return [{"slide": slide, "score": -1.0, "sig": cp.signature(m), "style": prof, "opts": m["opts"], "fallback": True}]


def _hook(spec, default):
    if not spec:
        return default
    mod, fn = spec.split(":")
    sys.path.insert(0, str(Path(__file__).parent))
    return getattr(importlib.import_module(mod), fn)


# --- run: generate, choose, render, measure ---------------------------------------------------------------------
def _gen(job):
    gen_spec, did, house_name, size, sid, slide = job
    gen = _hook(gen_spec, best_generator)
    try:
        cands = gen(slide, house_name, size)
        err = None
    except Exception as e:  # noqa: BLE001 - a frame that cannot be composed has no generated page
        cands, err = [], f"{type(e).__name__}: {e}"[:160]
    if not cands:
        try:
            cands = fallback(slide, house_name, size)
        except Exception as e:  # noqa: BLE001
            cands, err = [], f"{type(e).__name__}: {e}"[:160]
    return {"deck": did, "content": sid, "cands": cands, "error": err}


def _render(job):
    """One chosen page: pptx, png, drawn text, type sizes, body sizes used, collisions, overflow."""
    from firm_memory import collide
    from firm_memory import compose as cp
    from firm_memory import render_pptx as rp
    sys.path.insert(0, str(Path(__file__).parent))
    import wave4_w_fit as w
    out, c, size = job
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pptx = out.with_suffix(".pptx")
    rp._USED.clear()
    rp.render({"spec": 2, "deck": DECK, "slides": [c["slide"]]}, pptx, tuple(size), style=c["style"], **(c["opts"] or {}))
    used = list(rp._USED)
    png = rp.to_png(pptx, out.parent / (out.name + "_png"), width=size[0])[0]
    png = png.rename(out.with_suffix(".png"))
    (out.parent / (out.name + "_png")).rmdir()
    xml = cp.read(pptx)["xml"]
    hp = w.house_pt(c["style"], size)
    return {"png": str(png), "text": drawn_text(xml), "ticks": tick_text(xml), "sizes": type_sizes(xml), "used": used, "house_pt": hp,
            "collisions": len(collide.collisions(xml, tables=True)), "overflow": len(w.overflow(pptx))}


def run(config="best", which="all", gen_spec=None, chooser_spec=None, workers=14, pair_spec=None):
    base = OUT / config
    base.mkdir(parents=True, exist_ok=True)
    src = contents()
    ds = decks(which)
    gfile = base / "gen.jsonl"
    have = {(r["deck"], r["content"]) for r in map(json.loads, gfile.read_text().splitlines())} if gfile.exists() else set()
    jobs = [(gen_spec, did, h, z, sid, src[sid]) for did, h, z, sids in ds for sid in sids if (did, sid) not in have]
    jobs.sort(key=lambda j: -len(json.dumps(j[5])))
    with multiprocessing.Pool(workers) as pool, open(gfile, "a") as f:
        for i, r in enumerate(pool.imap_unordered(_gen, jobs), 1):
            f.write(json.dumps(r) + "\n")
            f.flush()
            print(f"gen {i}/{len(jobs)} {r['deck']} {r['content']} {len(r['cands'])}", flush=True)
    gen = {(r["deck"], r["content"]): r for r in map(json.loads, gfile.read_text().splitlines())}
    choose = _hook(chooser_spec, best_chooser)
    from firm_memory import compose as cp
    # a page unit: (id, source frame, candidates, frames it covers); a pairer (opt-in, AUTO-space) may merge units
    units = {did: [(s, src[s], gen[(did, s)]["cands"], [s]) for s in sids] for did, h, z, sids in ds}
    if pair_spec:
        units = _hook(pair_spec, None)([(did, h, z, units[did]) for did, h, z, sids in ds])
    plan, rjobs = [], []
    for did, h, z, sids in ds:
        have = [u for u in units[did] if u[2]]
        pages = [{"candidates": [dict(c, form=cp.page_form(c["slide"])) for c in u[2]], "parallel": False,
                  "source": u[1]} for u in have]
        picks = choose(pages) if pages else []
        rows = []
        for n, (u, pg, k) in enumerate(zip(have, pages, picks), 1):
            s, c = u[0], pg["candidates"][k]
            # no dot in the name: with_suffix would cut "SOHO1.2" to "SOHO1"
            out = base / "decks" / did.replace(":", "-") / f"{n:02d}-{re.sub(r'[:.]', '-', s)}"
            rows.append({"content": s, "pick": k, "of": len(pg["candidates"]), "fallback": bool(c.get("fallback")),
                         "slide": c["slide"], "out": str(out), **({"source": u[1], "covers": u[3]} if s not in src else {})})
            if not out.with_suffix(".json").exists():
                rjobs.append((str(out), c, z))
        covered = {f for u in have for f in u[3]}
        plan.append({"deck": did, "house": h, "size": list(z), "contents": sids, "missing": [s for s in sids if s not in covered],
                     "pages": rows})
    with multiprocessing.Pool(8) as pool:
        for i, (job, r) in enumerate(zip(rjobs, pool.imap(_render_safe, rjobs)), 1):
            Path(job[0]).with_suffix(".json").write_text(json.dumps(r))
            print(f"render {i}/{len(rjobs)} {job[0]}", flush=True)
    (base / f"plan-{which}.json").write_text(json.dumps(plan))
    return score(config, which)


def _render_safe(job):
    try:
        r = _render(job)
    except Exception as e:  # noqa: BLE001 - a chosen page that fails to draw is a missing page
        return {"error": f"{type(e).__name__}: {e}"[:200]}
    r.update(space_of(r["png"]))
    return r


# --- scoring --------------------------------------------------------------------------------------------------
def page_metrics(slide, src, drawn, table, modal):
    """Every per-page measure from the chosen spec, its source frame and its render record."""
    sys.path.insert(0, str(Path(__file__).parent))
    from wave5_ag import foreign
    shape = frame_shape(src)
    f = form(slide)
    least = min(drawn["used"]) / drawn["house_pt"] if drawn.get("used") else None
    return {"form": f, "kind": kinds(slide), "graph": is_graph(slide), "eligible": graph_eligible(src),
            "shape": shape, "practice": table.get(shape, {}).get(f, 0.0), "modal": modal.get(shape) == f,
            "fill": drawn["fill"], "cover": drawn["cover"], "band": drawn["band"], "mid_gaps": drawn["mid_gaps"],
            "collisions": drawn["collisions"], "overflow": drawn["overflow"],
            "n_sizes": len(drawn["sizes"]), "min_pt": min(drawn["sizes"]) if drawn["sizes"] else None,
            "least": least, "ok95": least is not None and least >= 0.95, "numbers": numbers(drawn["text"]),
            "invented": len(foreign(_without(drawn["text"], drawn.get("ticks", [])), src)),
            "axis ticks": len(drawn.get("ticks", []))}


def _without(texts, ticks):
    """Drawn text less one copy of each axis tick label (Amendment 1: ticks are a scale, not data)."""
    left = list(texts)
    for t in ticks:
        if t in left:
            left.remove(t)
    return left


def deck_metrics(pages, n_frames):
    """Variety, appropriateness, space and compactness of one deck from its page metrics."""
    forms = [p["form"] for p in pages]
    elig = [p for p in pages if p["eligible"]]
    least = [p["least"] for p in pages if p["least"] is not None]
    return {"frames": n_frames, "pages": len(pages), "pages per frame": len(pages) / n_frames if n_frames else 0,
            "fallback pages": sum(p["fallback"] for p in pages),
            "distinct forms": len(set(forms)), "distinct kinds": len({p["kind"] for p in pages}),
            "form entropy": entropy(forms), "longest run": longest_run(forms),
            "graph share": mean(p["graph"] for p in pages) if pages else 0,
            "eligible drawn as graph": mean(p["graph"] for p in elig) if elig else None,
            "practice share": mean(p["practice"] for p in pages) if pages else 0,
            "modal agreement": mean(p["modal"] for p in pages) if pages else 0,
            "fill": mean(p["fill"] for p in pages) if pages else 0,
            "cover": mean(p["cover"] for p in pages) if pages else 0,
            "largest band (mean)": mean(p["band"] for p in pages) if pages else 0,
            "largest band (max)": max((p["band"] for p in pages), default=0),
            "mid gaps": sum(p["mid_gaps"] for p in pages),
            "collision pages": sum(p["collisions"] > 0 for p in pages),
            "overflow pages": sum(p["overflow"] > 0 for p in pages),
            "type sizes (mean)": mean(p["n_sizes"] for p in pages) if pages else 0,
            "min pt": min((p["min_pt"] for p in pages if p["min_pt"]), default=None),
            "least (min)": min(least, default=None),
            "share >=95% house type": mean(p["ok95"] for p in pages) if pages else 0,
            "numbers per page (median)": median(p["numbers"] for p in pages) if pages else 0,
            "invented numbers": sum(p["invented"] for p in pages)}


def pooled(pages, decks_):
    """Pooled over pages (page measures) and over decks (deck measures, mean)."""
    out = {"decks": len(decks_), "frames": sum(d["frames"] for d in decks_), "pages": len(pages)}
    for k in ("pages per frame", "distinct forms", "distinct kinds", "form entropy", "longest run",
              "graph share", "practice share", "modal agreement", "share >=95% house type", "type sizes (mean)"):
        out[k + " (deck mean)"] = round(mean(d[k] for d in decks_), 3)
    el = [p for p in pages if p["eligible"]]
    least = sorted(p["least"] for p in pages if p["least"] is not None)
    nums = sorted(p["numbers"] for p in pages)
    q = lambda xs, f: xs[min(len(xs) - 1, int(f * len(xs)))] if xs else None
    out.update({"fallback pages": sum(p["fallback"] for p in pages), "missing pages": sum(d["frames"] - d["pages"] for d in decks_),
                "graph pages": sum(p["graph"] for p in pages), "graph-eligible pages": len(el),
                "eligible drawn as graph": round(mean(p["graph"] for p in el), 3) if el else None,
                "forms": dict(Counter(p["form"] for p in pages).most_common()),
                "kinds": dict(Counter(p["kind"] for p in pages).most_common()),
                "fill (median)": round(median(p["fill"] for p in pages), 3),
                "cover (median)": round(median(p["cover"] for p in pages), 3),
                "largest band (median)": round(median(p["band"] for p in pages), 3),
                "largest band (p90)": round(q(sorted(p["band"] for p in pages), 0.9), 3),
                "pages with band > 0.15": sum(p["band"] > 0.15 for p in pages),
                "mid gaps": sum(p["mid_gaps"] for p in pages), "pages with a mid gap": sum(p["mid_gaps"] > 0 for p in pages),
                "collision pages": sum(p["collisions"] > 0 for p in pages),
                "overflow pages": sum(p["overflow"] > 0 for p in pages),
                "type sizes (median)": median(p["n_sizes"] for p in pages),
                "min pt (min)": min((p["min_pt"] for p in pages if p["min_pt"]), default=None),
                "least (median)": round(q(least, 0.5), 3) if least else None,
                "share >=95% house type": round(mean(p["ok95"] for p in pages), 3),
                "numbers per page": {"p25": q(nums, 0.25), "median": q(nums, 0.5), "p75": q(nums, 0.75)},
                "invented numbers": sum(p["invented"] for p in pages)})
    return out


def score(config="best", which="all"):
    base = OUT / config
    ref = load_reference()
    src = contents()
    plan = json.loads((base / f"plan-{which}.json").read_text())
    sp = split()
    group_split = {g: s for s in ("dev", "heldout") for g in sp["splits"][s]}
    per_deck, pages_by = [], {"dev": [], "heldout": []}
    for d in plan:
        ps = []
        for row in d["pages"]:
            drawn = json.loads(Path(row["out"]).with_suffix(".json").read_text())
            if "error" in drawn:
                continue
            m = page_metrics(row["slide"], src.get(row["content"]) or row["source"], drawn, ref["practice"], ref["modal"])
            m.update(content=row["content"], fallback=row["fallback"])
            ps.append(m)
        dm = deck_metrics(ps, len(d["contents"]))
        s = group_split[d["deck"].split("@")[0]]
        per_deck.append({"deck": d["deck"], "split": s, **dm, "sequence": [p["form"] for p in ps]})
        pages_by[s] += ps
    res = {"config": config, "per deck": per_deck}
    for s in ("dev", "heldout"):
        ds = [d for d in per_deck if d["split"] == s]
        if ds:
            res[s] = pooled(pages_by[s], ds)
    (base / f"score-{which}.json").write_text(json.dumps(res, indent=1))
    for s in ("dev", "heldout"):
        if s in res:
            print(s, json.dumps(res[s], indent=1))
    return res


if __name__ == "__main__":
    args = sys.argv[1:]
    opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
    cmd = args[0]
    if cmd == "reference":
        reference()
    elif cmd == "run":
        run(opt("--config", "best"), opt("--split", "all"), opt("--generator"), opt("--chooser"), pair_spec=opt("--pairer"))
    elif cmd == "score":
        score(opt("--config", "best"), opt("--split", "all"))
