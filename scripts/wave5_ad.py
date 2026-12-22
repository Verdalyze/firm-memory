"""Wave 5 AD: distribute free vertical space (compose.distribute) instead of rejecting it. No model calls.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave5_ad.py <cmd>
    sweep    # wave 3 K's 478 frames, every candidate before and after distribute -> sweep.jsonl
    stats    # registered measures -> stats.json
    eye      # 12 blinded before/after pairs -> eye/, sheet-eye-*.png, eye-key.json (open only after the calls)
Protocol: docs/research/protocols/AD-balance.md. Outputs: <workspace>/firm-memory-wave5-ad/
"""
import collections
import json
import multiprocessing
import random
import statistics
import sys
from pathlib import Path

ROOT = Path("<workspace>")
OUT = ROOT / "firm-memory-wave5-ad"
DEV = {"MQ-DCF-v1@1056_citi", "SOHO3.1@1600_default", "SOHO1.1@1600_default", "SOHO1.1@1056_morgan-stanley",
       "GS6@1056_jp-morgan"}  # frames looked at while building distribute (protocol); kept out of the eye sample
LIM = {"lead": 0.20, "mid": 0.17, "tail": 0.20}  # AA's suggested limits, shape (compose.BALANCE)
GAP = {"lead": 0.39, "mid": 0.10, "tail": 0.39}  # compose.GAP's shape limits; a lead band is held to the tail limit


def _pts(m):
    """Type sizes in the body's table frames (graphicFrame), every run."""
    return [x for e in m.get("body", []) if e[0] == "graphicFrame" for x in e[6]]


def _rec(m, slide, top):
    import wave4_y_validator as y
    from firm_memory import compose as cp
    v = y.values(m, slide, True, top)
    if v.get("fit"):
        return {**v, "bands": []}
    pts = _pts(m)
    return {**v, "bands": [[p, round(t, 4), round(h, 4)] for p, t, h in cp.rule_values(m, slide, None, True, top)["bands"]],
            "pt_mode": collections.Counter(pts).most_common(1)[0][0] if pts else None, "pt_max": max(pts, default=None)}


def _one(job):
    import wave5_aa as aa
    import wave4_y_validator as y
    from firm_memory import compose as cp
    from firm_memory import render_pptx as rp
    sid, fam, i, st, z, sl = job
    house = cp._house_pt(rp.load_style(st) if st is not None else None, z)
    out = []
    for ci, cand in enumerate(aa._cands(job)):
        before = _rec(cp.measure(cand, st, z), cand, None)
        b = cp.distribute(cand, st, z)
        after = _rec(b["m"], b["slide"], b["top"])
        out.append({"ci": ci, "before": before, "after": after, "step": b["step"], "excess": b["excess"]})
    return {"frame": y._fid(job), "house_pt": house, "cands": out}


def sweep():
    import wave4_y_validator as y
    jobs = y._frames()
    OUT.mkdir(exist_ok=True)
    print(len(jobs), "frames", flush=True)
    with multiprocessing.Pool(8) as pool, open(OUT / "sweep.jsonl", "w") as f:
        for n, r in enumerate(pool.imap_unordered(_one, jobs), 1):
            f.write(json.dumps(r) + "\n")
            f.flush()
            print(n, r["frame"], flush=True)


def over(c, lim):
    """Positions whose band runs over `lim`."""
    return sorted({p for p, _, h in c["bands"] if h > lim[p]})


def v0(c):
    """Valid under every STRICT rule except the band rule (pages that would ship but for their empty space)."""
    import wave4_y_validator as y
    return not [k for k in y.fails(c, y.STRICT) if k != "orphan band"]


def strict(c):
    import wave4_y_validator as y
    return not y.fails(c, y.STRICT)


def gap(c):
    return v0(c) and not over(c, GAP)


def _share(cs, pred):
    return {"n": len(cs), "k": sum(map(pred, cs)), "share": round(sum(map(pred, cs)) / max(len(cs), 1), 4)}


def stats():
    rows = [json.loads(l) for l in (OUT / "sweep.jsonl").read_text().splitlines()]
    res = {}
    for side in ("before", "after"):
        cs = [c[side] for r in rows for c in r["cands"]]
        s = {}
        for name, ok in (("v0", v0), ("strict", strict), ("gap", gap)):
            val = [c for c in cs if ok(c)]
            s[name] = {"valid": len(val),
                       "tail>0.20": _share(val, lambda c: "tail" in over(c, LIM)),
                       "mid>0.17": _share(val, lambda c: "mid" in over(c, LIM)),
                       "lead>0.20": _share(val, lambda c: "lead" in over(c, LIM)),
                       "any": _share(val, lambda c: bool(over(c, LIM)))}
            per = {r["frame"]: [i for i, c in enumerate(r["cands"]) if ok(c[side])] for r in rows}
            s[name]["frames >=1"] = sum(bool(x) for x in per.values())
            s[name]["frames >=2"] = sum(len(x) >= 2 for x in per.values())
            s[name]["zero valid"] = sum(not x for x in per.values())
            s[name]["_per"] = per
        ratios = [c[side]["pt_mode"] / r["house_pt"] for r in rows for c in r["cands"] if v0(c[side]) and c[side].get("pt_mode")]
        s["body pt / house (v0, modal table type)"] = {"median": round(statistics.median(ratios), 4),
                                                        "p10": round(sorted(ratios)[len(ratios) // 10], 4), "n": len(ratios)}
        res[side] = s
    harm = collections.Counter()
    steps = collections.Counter()
    for r in rows:
        for c in r["cands"]:
            b, a = c["before"], c["after"]
            steps[c["step"]] += 1
            if a.get("fit"):
                continue
            harm["over house type"] += (a.get("pt_max") or 0) > r["house_pt"]
            if b.get("fit"):
                harm["unfit before, drawn after"] += 1
                continue
            harm["new collision (tables=True)"] += len(a["hits"]) > len(b["hits"])
            harm["smaller min type"] += (a["min_pt"] or 0) < (b["min_pt"] or 0)
            harm["changed"] += c["step"] != "as drawn"
    res["harm"], res["steps"] = dict(harm), dict(steps)
    for name in ("strict", "gap", "v0"):
        pb, pa = res["before"][name].pop("_per"), res["after"][name].pop("_per")
        res[name + " frames"] = {"gained": sorted(f for f in pb if not pb[f] and pa[f]),
                                 "lost": sorted(f for f in pb if pb[f] and not pa[f])}
    (OUT / "stats.json").write_text(json.dumps(res, indent=1))
    show = json.loads(json.dumps(res))
    for k in ("strict frames", "gap frames", "v0 frames"):
        show[k] = {a: len(b) for a, b in show[k].items()}
    print(json.dumps(show, indent=1))


def _draw(a):
    import wave5_aa as aa
    import wave4_y_validator as y
    from firm_memory import compose as cp
    from firm_memory import render_pptx as rp
    job, ci, name = a
    sid, fam, i, st, z, sl = job
    cand = aa._cands(job)[ci]
    d = OUT / "eye"
    res = {}
    for tag, (s_, sty) in (("before", (cand, st)), ("after", None)):
        if tag == "after":
            b = cp.distribute(cand, st, z)
            s_, sty, opts = b["slide"], b["style"], b["m"]["opts"]
        else:
            opts = cp.measure(cand, st, z)["opts"]
        pptx = d / f"{name}-{tag}.pptx"
        rp.render({"spec": 2, "deck": y.DECK, "slides": [s_]}, pptx, z, style=sty, **opts)
        res[tag] = str(rp.to_png(pptx, d, width=1200)[0])
    return name, res


def eye(n="12"):
    """Registered eye check: n pages that would ship but for their space (v0 before, a band over LIM before) and that
    distribute changed, one per frame, DEV frames left out, seed 20261228. Each pair is shown left/right in a random
    order; the key goes to eye-key.json."""
    import wave4_y_validator as y
    rows = [json.loads(l) for l in (OUT / "sweep.jsonl").read_text().splitlines()]
    jobs = y._job_by_frame()
    rng = random.Random(20261228)
    pool = []
    for r in sorted(rows, key=lambda r: r["frame"]):
        if r["frame"] in DEV:
            continue
        ok = [c["ci"] for c in r["cands"] if v0(c["before"]) and over(c["before"], LIM) and c["step"] != "as drawn"]
        if ok:
            pool.append((r["frame"], rng.choice(ok)))
    pick = sorted(rng.sample(pool, min(int(n), len(pool))))
    (OUT / "eye").mkdir(parents=True, exist_ok=True)
    todo = [(jobs[f], ci, f"p{k + 1:02d}") for k, (f, ci) in enumerate(pick)]
    with multiprocessing.Pool(6) as p:
        drawn = dict(p.imap_unordered(_draw, todo))
    key, pngs, labels = {}, [], []
    for k, (f, ci) in enumerate(pick):
        name = f"p{k + 1:02d}"
        left_after = rng.random() < 0.5
        key[name] = {"frame": f, "ci": ci, "left": "after" if left_after else "before"}
        order = ("after", "before") if left_after else ("before", "after")
        for side, tag in zip("LR", order):
            pngs.append(drawn[name][tag])
            labels.append(f"{name} {side}")
    for k in range(0, len(pngs), 8):  # 4 pairs a sheet, one pair a row
        y.sheet(pngs[k:k + 8], labels[k:k + 8], OUT / f"sheet-eye-{k // 8 + 1}.png", cols=2, w=800)
    (OUT / "eye-key.json").write_text(json.dumps(key, indent=1))
    print(len(pool), "eligible frames;", len(pick), "drawn")


if __name__ == "__main__":
    {"sweep": sweep, "stats": stats, "eye": eye}[sys.argv[1]](*sys.argv[2:])
