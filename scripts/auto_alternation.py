"""AUTO-alternation arm (docs/research/protocols/AUTO-alternation.md): why graphs lose, real-deck rhythm targets, and
the deck planner as AUTO-bench hooks. No model calls.

    cd <repo> && env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
        uv run python scripts/auto_alternation.py CMD
      diagnose     # part A on dev frames: funnel, rejection reasons, score terms (OUT/diagnose.json)
      targets      # part B: real-deck window measures, fit-half targets and check-half ranges (OUT/targets.json)
      compare CFG  # baseline vs CFG on dev and held-out, deck-paired (after auto_bench run --config CFG)
Hook for auto_bench run: --chooser auto_alternation:planner
"""
import json
import math
import multiprocessing
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).parent))
import auto_bench as ab  # noqa: E402

OUT = ab.OUT.parent / "alternation"
MIN_PAGES = 6
LENGTHS = range(4, 11)


# --- part A: diagnosis ------------------------------------------------------------------------------------------
def _diag(job):
    """One dev frame through the baseline generator with every _try logged (scoring unchanged)."""
    did, house_name, size, sid, slide = job
    from firm_memory import compose as cp
    log, orig = [], cp._try

    def logged(cand, style, size_, bank, min_pt, limits, rejected, balance=False):
        before = dict(rejected)
        r = orig(cand, style, size_, bank, min_pt, limits, rejected, balance)
        reason = next((k for k in rejected if rejected[k] != before.get(k)), None)
        log.append({"graph": ab.is_graph(cand), "form": cp.page_form(cand), "ok": bool(r),
                    "reason": reason, "score": r and r["score"],
                    "terms": r and {k: v for k, v in r["terms"].items() if k in cp.WEIGHTS}})
        return r

    cp._try = logged
    try:
        picks = ab.best_generator(slide, house_name, size)
    except Exception as e:  # noqa: BLE001
        picks, log = [], log + [{"error": f"{type(e).__name__}: {e}"[:120]}]
    finally:
        cp._try = orig
    return {"deck": did, "content": sid, "eligible": ab.graph_eligible(slide), "tries": log,
            "picks": [{"graph": ab.is_graph(p["slide"]), "score": p["score"]} for p in picks]}


def diagnose():
    src = ab.contents()
    plan = {d["deck"]: d for d in json.loads((ab.OUT / "best/plan-all.json").read_text())}
    jobs = [(did, h, z, sid, src[sid]) for did, h, z, sids in ab.decks("dev") for sid in sids]
    with multiprocessing.Pool(12) as pool:
        rows = pool.map(_diag, jobs)
    from firm_memory import compose as cp
    funnel, reasons, dead, deltas, flips = Counter(), {True: Counter(), False: Counter()}, Counter(), [], []
    for r in rows:
        chosen = next((p for p in plan[r["deck"]]["pages"] if p["content"] == r["content"]), None)
        tries = [t for t in r["tries"] if "error" not in t]
        g = [t for t in tries if t["graph"]]
        ng = [t for t in tries if not t["graph"]]
        for t in tries:
            reasons[t["graph"]][t["reason"] or "valid"] += 1
        stage = ("not eligible" if not r["eligible"] else "no graph built" if not g
                 else "graph built, all rejected" if not any(t["ok"] for t in g)
                 else "graph valid, not picked" if not any(p["graph"] for p in r["picks"])
                 else "graph picked, not chosen" if chosen and not ab.is_graph(chosen["slide"])
                 else "graph chosen" if chosen else "graph picked, page missing")
        funnel[stage] += 1
        if stage == "graph built, all rejected":
            first = Counter(t["reason"] for t in g)
            dead[first.most_common(1)[0][0]] += 1
        vg, vn = [t for t in g if t["ok"]], [t for t in ng if t["ok"]]
        if vg and vn:
            bg, bn = max(vg, key=lambda t: t["score"]), max(vn, key=lambda t: t["score"])
            deltas.append({k: cp.WEIGHTS[k] * (bg["terms"][k] - bn["terms"][k]) / sum(cp.WEIGHTS.values())
                           for k in cp.WEIGHTS} | {"score": bg["score"] - bn["score"]})
        if stage == "graph picked, not chosen":
            pg = [p["score"] for p in r["picks"] if p["graph"]]
            flips.append(round(max(p["score"] for p in r["picks"]) - max(pg), 4))
    share = lambda c: {k: round(v / sum(c.values()), 3) for k, v in c.most_common()}
    res = {"frames": len(rows), "funnel": dict(funnel),
           "first reason, graph tries": share(reasons[True]), "first reason, non-graph tries": share(reasons[False]),
           "tries": {"graph": sum(reasons[True].values()), "non-graph": sum(reasons[False].values())},
           "frames where every graph fails: dominant reason": dict(dead.most_common()),
           "best graph - best non-graph, weighted term (mean, score units)": {
               k: round(mean(d[k] for d in deltas), 4) for k in list(cp.WEIGHTS) + ["score"]} if deltas else {},
           "frames with both valid": len(deltas),
           "graph wins on score": sum(d["score"] > 0 for d in deltas),
           "score gap, picked graph vs best pick (chooser stage)": sorted(flips)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "diagnose.json").write_text(json.dumps({"summary": res, "frames": rows}))
    print(json.dumps(res, indent=1))
    return res


# --- part B: real-deck rhythm targets ---------------------------------------------------------------------------
def _nat(p):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", p.name)]


def real_decks():
    """{(accession, exhibit): [form, ...]} analysis pages of each annotated EDGAR exhibit, in page order."""
    from wave4_r import form_of as real_form
    out = {}
    for d in sorted((ab.CORPUS / "edgar").glob("*/*")):
        forms = []
        for f in sorted(d.glob("*.json"), key=_nat):
            try:
                ann = json.loads(f.read_text())
            except ValueError:
                continue
            if isinstance(ann, dict) and "slide_type" in ann and (f.with_suffix(".jpg")).exists():
                fm = real_form(ann)
                if fm != "furniture":
                    forms.append(fm)
        if len(forms) >= MIN_PAGES:
            out[(d.parent.name, d.name)] = forms
    return out


def switch_rate(graphs):
    return sum(a != b for a, b in zip(graphs, graphs[1:])) / max(len(graphs) - 1, 1)


def window_measures(forms):
    g = [f in ab.GRAPH_FORMS for f in forms]
    return {"graph share": mean(g), "entropy": ab.entropy(forms), "forms": len(set(forms)), "longest run": ab.longest_run(forms),
            "switch rate": switch_rate(g),
            "same rate": sum(a == b for a, b in zip(forms, forms[1:])) / max(len(forms) - 1, 1)}


def _q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))]


def targets():
    decks_ = real_decks()
    res = {"decks": {h: sum(ab.half(a) == h for a, _ in decks_) for h in ("fit", "check")},
           "pages": {h: sum(len(v) for (a, _), v in decks_.items() if ab.half(a) == h) for h in ("fit", "check")},
           "by length": {}}
    for L in LENGTHS:
        row = {}
        for h in ("fit", "check"):
            ws = [window_measures(v[i:i + L]) for (a, _), v in decks_.items() if ab.half(a) == h
                  for i in range(len(v) - L + 1)]
            row[h] = {"windows": len(ws), **{k: {"p25": _q([w[k] for w in ws], .25), "median": _q([w[k] for w in ws], .5),
                                                 "p75": _q([w[k] for w in ws], .75)} for k in ws[0]}}
        res["by length"][str(L)] = row
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "targets.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "by length"}))
    for L, row in res["by length"].items():
        print(L, {h: {k: row[h][k]["median"] for k in ("graph share", "entropy", "longest run", "switch rate")}
                  for h in row})
    return res


def load_targets():
    return json.loads((OUT / "targets.json").read_text())


# --- part C: hooks -----------------------------------------------------------------------------------------------
_PRACTICE = None


def _practice():
    global _PRACTICE
    if _PRACTICE is None:
        _PRACTICE = ab.load_reference()["practice"]
    return _PRACTICE


WEIGHTS = None  # None: deck.PLAN_WEIGHTS, frozen in the protocol amendment 1 (a dict here overrides, for dev tuning)


def planner(pages):
    """deck.plan with the fit-half targets for this deck's length and the practice constraint."""
    from firm_memory import deck
    n = len(pages)
    t = load_targets()["by length"][str(min(max(n, 4), 10))]["fit"]
    shape_of = [ab.frame_shape(pg["source"]) if pg.get("source") else None for pg in pages]
    for pg, sh in zip(pages, shape_of):
        for c in pg["candidates"]:
            c["graph"] = ab.is_graph(c["slide"])
            c["practice"] = _practice().get(sh, {}).get(c["form"], 0.0) if sh else 1.0
    kw = dict(WEIGHTS or {})
    return deck.plan(pages, graph_target=t["graph share"]["median"], run_cap=t["longest run"]["p75"],
                     same_target=t["same rate"]["median"], forms_target=t["forms"]["median"], **kw)


def seed(cfg, base="best", which="all"):
    """Reuse the baseline's generation (same generator) and its renders of pages the planner picks unchanged, so that
    `auto_bench run --config cfg --chooser auto_alternation:planner` only draws pages that changed."""
    import shutil
    from firm_memory import compose as cp
    dst, srcdir = ab.OUT / cfg, ab.OUT / base
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copy(srcdir / "gen.jsonl", dst / "gen.jsonl")
    gen = {(r["deck"], r["content"]): r for r in map(json.loads, (dst / "gen.jsonl").read_text().splitlines())}
    old = {(d["deck"], r["content"]): r for d in json.loads((srcdir / "plan-all.json").read_text()) for r in d["pages"]}
    src, same = ab.contents(), 0
    for did, h, z, sids in ab.decks(which):
        have = [s for s in sids if gen[(did, s)]["cands"]]
        pages = [{"candidates": [dict(c, form=cp.page_form(c["slide"])) for c in gen[(did, s)]["cands"]],
                  "parallel": False, "source": src[s]} for s in have]
        for s, pg, k in zip(have, pages, planner(pages) if pages else []):
            o = old[(did, s)]
            if o["pick"] == k:
                same += 1
                a = Path(o["out"])
                b = dst / a.relative_to(srcdir)
                b.parent.mkdir(parents=True, exist_ok=True)
                for ext in (".pptx", ".png"):
                    if a.with_suffix(ext).exists():
                        shutil.copy(a.with_suffix(ext), b.with_suffix(ext))
                r = json.loads(a.with_suffix(".json").read_text())
                if "png" in r:
                    r["png"] = str(b.with_suffix(".png"))
                b.with_suffix(".json").write_text(json.dumps(r))
    print("pages reused", same)


# --- comparison (after auto_bench run) ---------------------------------------------------------------------------
def sign_p(wins, losses):
    """One-sided sign test P(X >= wins) under p = 1/2 over wins + losses non-tied pairs."""
    n = wins + losses
    return sum(math.comb(n, i) for i in range(wins, n + 1)) / 2 ** n if n else 1.0


def compare(cfg, base="best", which="heldout", skip=()):
    t = load_targets()["by length"]
    A = {d["deck"]: d for d in json.loads((ab.OUT / base / "score-all.json").read_text())["per deck"]
         if d["split"] == which and d["deck"].split("@")[0] not in skip}
    B = {d["deck"]: d for d in json.loads((ab.OUT / cfg / "score-all.json").read_text())["per deck"]
         if d["split"] == which and d["deck"].split("@")[0] not in skip}
    rows = []
    for k in A:
        a, b = A[k], B[k]
        L = str(min(max(a["frames"], 4), 10))
        gm, lo, hi = (t[L]["check"]["graph share"][q] for q in ("median", "p25", "p75"))
        rows.append({"deck": k, "dist": (abs(a["graph share"] - gm), abs(b["graph share"] - gm)),
                     "in range": (lo <= a["graph share"] <= hi, lo <= b["graph share"] <= hi),
                     "entropy": (a["form entropy"], b["form entropy"]), "run": (a["longest run"], b["longest run"])})

    def test(key, better):
        w = sum(better(*r[key]) for r in rows)
        l_ = sum(better(*r[key][::-1]) for r in rows)
        return {"arm better": w, "arm worse": l_, "tied": len(rows) - w - l_, "p": round(sign_p(w, l_), 4)}

    return {"decks": len(rows),
            "H1 |graph share - bank median|": test("dist", lambda a, b: b < a - 1e-9),
            "decks in bank range (base, arm)": (sum(r["in range"][0] for r in rows), sum(r["in range"][1] for r in rows)),
            "H2 entropy": test("entropy", lambda a, b: b > a + 1e-9),
            "entropy deck mean (base, arm)": (round(mean(r["entropy"][0] for r in rows), 3),
                                              round(mean(r["entropy"][1] for r in rows), 3)),
            "H3 longest run": test("run", lambda a, b: b < a),
            "longest run deck mean (base, arm)": (round(mean(r["run"][0] for r in rows), 3),
                                                  round(mean(r["run"][1] for r in rows), 3))}


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "diagnose":
        diagnose()
    elif cmd == "targets":
        targets()
    elif cmd == "seed":
        seed(sys.argv[2])
    elif cmd == "compare":
        for w in ("dev", "heldout"):
            print(w, json.dumps(compare(sys.argv[2], which=w), indent=1))
        print("heldout without bumble", json.dumps(compare(sys.argv[2], skip=("bumble",)), indent=1))
