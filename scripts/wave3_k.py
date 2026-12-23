"""Wave 3, workstream K: clearly different layout variants (docs/research/2026-12-23-wave3-k-distinct.md).

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave3_k.py calib [OUT.json]   # measure vs labels
    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave3_k.py sweep OUTDIR      # old vs distinct
    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave3_k.py render OUTDIR     # PNGs + pair distances
    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave3_k.py board OUTDIR      # board-2 from chosen.json
"""
import json
import multiprocessing
import random
import shutil
import sys
from pathlib import Path

import wave2_j as wj
from firm_memory.house import size_of

import renderer_ceiling as rcl
from firm_memory import collide
from firm_memory import compose as cp
from firm_memory import render_pptx as rp
from _workspace import WORKSPACE

ROOT = WORKSPACE
B, G, J = ROOT / "firm-memory-swarm-b/v4", ROOT / "firm-memory-wave2-g", ROOT / "firm-memory-wave2-j"
# Labelled evidence: (a, b, label, source). same = a person or judge saw one layout; diff = two layouts.
CALIB = [
    (J / "CITI14.a@1600_mo-1.pptx", J / "CITI14.a@1600_mo-2.pptx", "same", "owner pair 3: split only, tie"),
    (B / "MS9-1.pptx", B / "MS9-2.pptx", "same", "swarm B: 3/3 Codex judges, near-identical topology"),
    (G / "LE-DCF/variant1.pptx", G / "LE-DCF/variant3.pptx", "same", "wave 2 G: same skeleton, other widths"),
    (B / "MS19-1.pptx", B / "SOHO4-2.pptx", "same", "swarm B: Codex, same skeleton (other content)"),
    (B / "SOHO3-1.pptx", B / "SOHO1-1.pptx", "same", "swarm B: Codex, same skeleton (other content)"),
    (B / "MS19-1.pptx", B / "MS19-2.pptx", "diff", "swarm B: two distinct variants a majority accepts"),
    (B / "SOHO4-1.pptx", B / "SOHO4-2.pptx", "diff", "swarm B: two distinct variants a majority accepts"),
    (G / "LE-DCF/variant2.pptx", G / "LE-DCF/variant1.pptx", "diff", "wave 2 G: rows12 vs the rows21 skeleton"),
    (G / "LE-DCF/variant2.pptx", G / "LE-DCF/variant3.pptx", "diff", "wave 2 G: rows12 vs the rows21 skeleton"),
    (G / "MO-FF/variant1.pptx", G / "MO-FF/variant2.pptx", "diff?", "wave 2 G author: 'two distinct' (no judge call)"),
]


def calib():
    rows = []
    for a, b, lab, src in CALIB:
        d, t = cp.difference(cp.signature(cp.read(a)), cp.signature(cp.read(b)))
        rows.append({"a": a.stem if a.parent.name != "LE-DCF" and a.parent.name != "MO-FF" else f"{a.parent.name}/{a.stem}",
                     "b": b.stem if b.parent.name not in ("LE-DCF", "MO-FF") else f"{b.parent.name}/{b.stem}",
                     "label": lab, "d": round(d, 3), "terms": {k: round(v, 2) for k, v in t.items()},
                     "fam": [cp.signature(cp.read(x))["family"] for x in (a, b)], "src": src})
        print(f"{rows[-1]['a']:>28} {rows[-1]['b']:>28} {lab:5} d={d:.3f} {rows[-1]['terms']} {rows[-1]['fam']}")
    return rows


def scrub(o):
    """wave2_j.scrub, plus Kroll's former name (KR-COMPS footnotes)."""
    return json.loads(json.dumps(wj.scrub(o)).replace("Duff & Phelps", "the Advisor"))


def contents():
    """(content id, family, frames [(style, size)], slide): J's content sets in J's 10 frames, plus wave 2 G's valid
    specs in their own auto profile at the reference page size."""
    frames = [(st, z) for st in wj.STYLES for z in wj.SHAPES]
    for sid, fam, _, sl in wj.sets():
        yield sid, fam, frames, scrub(sl)
    for d in sorted(G.iterdir()):
        if (d / "spec.json").exists() and (d / "profile.json").exists():
            spec = json.loads((d / "spec.json").read_text())
            yield "G:" + d.name, "wave2-g", [(json.loads((d / "profile.json").read_text()), size_of(d / "real.jpg"))], \
                scrub(spec["slides"][0])


def _distinct_count(picks):
    """Size of the largest greedy set of picks that are pairwise clearly different."""
    keep = []
    for p in picks:
        if all(cp.difference(p["sig"], q["sig"])[0] >= cp.DISTINCT for q in keep):
            keep.append(p)
    return len(keep)


def _one(job):
    sid, fam, fi, style, size, slide = job
    old = cp.compose(slide, style=style, size=size, k=4)
    if len(old["picked"]) < 2:  # J's fallback
        old = cp.compose(slide, style=style, size=size, k=4, slack=0.5)
    for p in old["picked"]:
        p["sig"] = cp.signature(cp.measure(p["slide"], style, size))
    new = cp.distinct(slide, style=style, size=size, k=4)
    fname = style if isinstance(style, str) or style is None else "auto"
    return {"content": sid, "family": fam, "frame": fi, "style": fname, "size": list(size),
            "old_picks": len(old["picked"]), "old_distinct": _distinct_count(old["picked"]),
            "new_picks": len(new["picked"]), "pool": new["pool"], "rejected": new["rejected"],
            "picks": [{"slide": p["slide"], "family": p["family"], "form": p["form"], "score": p["score"],
                       "archetypes": sorted(p["archetypes"]), "sig_family": p["sig"]["family"], "opts": p["opts"]}
                      for p in new["picked"]],
            "profile": None if fname != "auto" else style}


def sweep(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    jobs = [(sid, fam, i, st, z, sl) for sid, fam, frames, sl in contents() for i, (st, z) in enumerate(frames)]
    rows = []
    with multiprocessing.Pool(12) as pool, open(out / "sweep.jsonl", "w") as f:
        for r in pool.imap_unordered(_one, jobs):
            f.write(json.dumps(r) + "\n")
            f.flush()
            rows.append(r)
            print(r["content"], r["style"], r["size"], "old", r["old_picks"], r["old_distinct"], "new", r["new_picks"],
                  flush=True)
    return summary(rows)


def summary(rows):
    by = {}
    for r in rows:
        b = by.setdefault(r["content"], {"old_any": 0, "old_distinct": 0, "new": 0})
        b["old_any"] = max(b["old_any"], r["old_picks"])
        b["old_distinct"] = max(b["old_distinct"], r["old_distinct"])
        b["new"] = max(b["new"], r["new_picks"])
    n = len(by)
    s = {"contents": n, "old >=2 strict": sum(b["old_any"] >= 2 for b in by.values()),
         "old >=2 clearly different": sum(b["old_distinct"] >= 2 for b in by.values()),
         "new >=2 clearly different": sum(b["new"] >= 2 for b in by.values()),
         "new >=3 clearly different": sum(b["new"] >= 3 for b in by.values()), "by": by}
    print({k: v for k, v in s.items() if k != "by"})
    return s


def _render(job):
    vid, slide, style, size, opts, png_dir = job
    spec = {"spec": 2, "deck": rcl.DECK, "slides": [slide]}
    pptx = Path(png_dir) / f"{vid}.pptx"
    rp.render(spec, pptx, tuple(size), style=style, **opts)
    png = rp.to_png(pptx, png_dir, width=1600)[0]
    m = cp.read(pptx)
    return vid, str(png), cp.signature(m), collide.collisions(m["xml"])


def render(out):
    """Every pick of every frame with 2+ picks as PPTX and PNG, and the difference of every pair within a frame."""
    out = Path(out)
    rows = [json.loads(l) for l in (out / "sweep.jsonl").read_text().splitlines()]
    png_dir = out / "png"
    png_dir.mkdir(exist_ok=True)
    picks, jobs = {}, []
    for r in rows:
        if r["new_picks"] < 2:
            continue
        style = r["profile"] if r["style"] == "auto" else r["style"]
        fid = f"{r['content']}@{r['size'][0]}_{r['style'] or 'default'}".replace(":", "-")
        for j, p in enumerate(r["picks"], 1):
            vid = f"{fid}-{j}"
            picks[vid] = {"vid": vid, "frame": fid, "content": r["content"], "family": r["family"], "style": r["style"],
                          "size": r["size"], **{k: p[k] for k in ("form", "family", "score", "archetypes")},
                          "layout_family": p["family"]}
            jobs.append((vid, p["slide"], style, r["size"], p["opts"], str(png_dir)))
    sigs = {}
    with multiprocessing.Pool(8) as pool:
        for vid, png, sig, hits in pool.imap_unordered(_render, jobs):
            picks[vid]["png"], sigs[vid], picks[vid]["collisions"] = png, sig, hits
            print(vid, flush=True)
    pairs = []
    for a in picks.values():
        for b in picks.values():
            if a["frame"] == b["frame"] and a["vid"] < b["vid"]:
                d, t = cp.difference(sigs[a["vid"]], sigs[b["vid"]])
                pairs.append({"a": a["vid"], "b": b["vid"], "frame": a["frame"], "content": a["content"],
                              "d": round(d, 3), "terms": {k: round(v, 2) for k, v in t.items()}})
    (out / "picks.json").write_text(json.dumps(picks, indent=1))
    (out / "pairs.json").write_text(json.dumps(pairs, indent=1))
    print(len(picks), "picks;", len(pairs), "pairs")


HUMAN = ROOT / "firm-memory-human-pairs"
SEED = 20261224
PAGE = open(Path(__file__).with_name("wave3_k_board.html")).read() if Path(__file__).with_name("wave3_k_board.html").exists() else ""


def axis(pr, picks):
    """Which way the pair differs, most visible first: form (table vs chart vs bridge), lead block, arrangement, split."""
    t = pr["terms"]
    if picks[pr["a"]]["form"] != picks[pr["b"]]["form"]:
        return "form"
    return "lead" if t["lead"] > 0 else "arrangement" if t["family"] > 0 else "split"


def board(out, repeats=6):
    """Blind board from OUT/chosen.json ([{"a", "b"}], looked at one by one): images renamed at random, sides at
    random, `repeats` pairs shown again later with sides swapped. Key written outside the board folder."""
    out = Path(out)
    picks = json.loads((out / "picks.json").read_text())
    pairs = {(p["a"], p["b"]): p for p in json.loads((out / "pairs.json").read_text())}
    chosen = json.loads((out / "chosen.json").read_text())
    rng = random.Random(SEED)
    dest = HUMAN / "board-2"
    if dest.exists():
        shutil.rmtree(dest)
    (dest / "img").mkdir(parents=True)
    names = rng.sample(range(300, 999), 2 * len(chosen))
    img = {}
    for n, c in zip(range(0, len(names), 2), chosen):
        for vid, nm in ((c["a"], names[n]), (c["b"], names[n + 1])):
            img[vid] = str(nm)
            shutil.copy(picks[vid]["png"], dest / "img" / f"{nm}.png")
    base = []
    for c in chosen:
        a, b = (c["a"], c["b"]) if rng.random() < 0.5 else (c["b"], c["a"])
        pr = pairs[tuple(sorted((c["a"], c["b"])))]
        base.append({"A": a, "B": b, "repeat_of": None, "d": pr["d"], "axis": axis(pr, picks)})
    rng.shuffle(base)
    order = list(base)
    for src in rng.sample(range(len(base) // 2), repeats):  # repeat a pair from the first half, at least 8 later
        rep = dict(base[src], A=base[src]["B"], B=base[src]["A"], repeat_of=src + 1)
        at = order.index(base[src]) + rng.randint(8, 14)
        order.insert(min(at, len(order)), rep)
    key, q = [], []
    for i, r in enumerate(order, 1):
        q.append({"q": i, "a": img[r["A"]], "b": img[r["B"]]})
        orig = order.index(base[r["repeat_of"] - 1]) + 1 if r["repeat_of"] else None
        key.append({"q": i, "A": r["A"], "B": r["B"], "repeat_of_q": orig, "difference": r["d"], "axis": r["axis"],
                    "content": picks[r["A"]]["content"], "style": picks[r["A"]]["style"],
                    "forms": [picks[r["A"]]["form"], picks[r["B"]]["form"]],
                    "families": [picks[r["A"]]["layout_family"], picks[r["B"]]["layout_family"]]})
    (dest / "index.html").write_text(PAGE.replace("__Q__", json.dumps(q)))
    (HUMAN / "board-2-key.json").write_text(json.dumps({"seed": SEED, "key": key}, indent=1))
    print(len(q), "questions,", repeats, "swapped repeats ->", dest)


if __name__ == "__main__":
    if sys.argv[1] == "board":
        board(sys.argv[2])
        sys.exit()
    if sys.argv[1] == "render":
        render(sys.argv[2])
        sys.exit()
    if sys.argv[1] == "sweep":
        s = sweep(sys.argv[2])
        Path(sys.argv[2], "summary.json").write_text(json.dumps(s, indent=1))
        sys.exit()
    out = {"calib": calib}[sys.argv[1]]()
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps(out, indent=1))
