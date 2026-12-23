"""Validation of firm_memory.style_extract (docs/research/2026-12-23-swarm-a-style-extract.md). No model calls.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/style_extract_eval.py CMD [--corpus DIR] [--out DIR]

CMD: insample | heldout | render | survey (MS subtitle colour across decks) | all
"""
import json
import statistics
import sys
from pathlib import Path

from firm_memory import style_extract as se

CORPUS = Path(str(Path(__file__).resolve().parents[2]) + "/Firm_Memory_Verdalyze/corpus")
OUT = Path(str(Path(__file__).resolve().parents[2]) + "/firm-memory-style-extract")
E = "edgar/"
MS = E + "0001140361-25-035726/ny20055352x2_ex16-cii/ny20055352x2_ex16-ciislide{}.jpg"
CT = E + "0001104659-26-120740/tm2628180d1_ex99-cv/tm2628180d1_ex99-cvimg{:03d}.jpg"
GS = E + "0001104659-26-043531/tm2611660d2_ex99-cxiii/tm2611660d2_ex99-cxiiiimg{:03d}.jpg"
JPM = E + "0001104659-26-063825/tm2611054d2_ex99-c3/tm2611054d2_ex99-c3img{:03d}.jpg"
CITI = E + "0001193125-26-362085/d75151dex9916cxxv/g75151ex16cxxvp{}g1.jpg"
CV = E + "0001104659-26-134396/tm2630555d2_ex16-cxxvi/tm2630555d2_ex16-cxxviimg{:03d}.jpg"
PJT = E + "0001193125-26-067535/d95008dex99cii/g95008ex99_c2p{}g1.jpg"
PWP = E + "0001140361-26-039675/ny20082659x2_ex99-c6/ny20082659x2_ex99-c6img{}.jpg"
EVR = E + "0001140361-25-040576/ny20057455x1_exc8/ny20057455x1_exc10img{}.jpg"

# bank -> (hand profile or None, 3 fit pages, held-out pages in the same deck, held-out pages in another deck)
BANKS = {
    "morgan-stanley": ("morgan-stanley", [MS.format(s) for s in (9, 18, 19)], [MS.format(s) for s in (10, 12)],
                       [CT.format(i) for i in (4, 15)]),
    "goldman-sachs": ("goldman-sachs", [GS.format(i) for i in (5, 6, 8)], [GS.format(i) for i in (4, 7)],
                      [E + "0001104659-25-125664/tm2534188d1_ex99-cv/tm2534188d1_ex99-cvimg007.jpg"]),
    "jp-morgan": ("jp-morgan", [JPM.format(i) for i in (5, 6, 7)], [JPM.format(i) for i in (8, 10)], []),
    "citi": ("citi", [CITI.format(p) for p in (11, 14, 18)], [CITI.format(p) for p in (15, 16)], []),
    "centerview": (None, [CV.format(i) for i in (6, 8, 9)], [CV.format(i) for i in (10, 11)], []),
    "pjt": (None, [PJT.format(p) for p in (5, 25, 26)], [PJT.format(p) for p in (24, 27)], []),
    "perella": (None, [PWP.format(i) for i in (10, 15, 17)], [PWP.format(i) for i in (16, 18)], []),
    "evercore": (None, [EVR.format(i) for i in (27, 29, 33)], [EVR.format(i) for i in (35, 31)], []),
}
_CACHE = {}


def m(rel):
    if rel not in _CACHE:
        _CACHE[rel] = se.measure_page(CORPUS / rel)
    return _CACHE[rel]


def hand(slug):
    return json.loads((se.STYLES / f"{slug}.json").read_text())


def get(d, path):
    for k in path.split("."):
        if not isinstance(d, dict) or d.get(k) is None:
            return None
        d = d[k]
    return d


NUM = ["title.top", "title.size", "title.x", "subtitle.size", "subtitle.gap", "margin", "content_top", "body.size",
       "body.row_pitch", "notes.bottom", "notes.size", "notes.x0", "notes.x1", "content_bottom"]
COL = ["title.color", "subtitle.color", "palette.primary", "palette.accent", "palette.tint", "palette.text"]
BOOL = ["title.bold", "subtitle.bold", "notes.columns"]


def compare(auto, ref):
    rows = []
    for f in NUM:
        a, h = get(auto, f), get(ref, f)
        if a is None and h is None:
            continue
        err = None if a is None or h is None else a - h
        rel = None if err is None or not h else err / h
        rows.append({"field": f, "auto": a, "hand": h, "err": err, "rel": rel, "conf": auto["confidence"].get(f)})
    for f in COL:
        a, h = get(auto, f), get(ref, f)
        if a is None and h is None:
            continue
        rows.append({"field": f, "auto": a, "hand": h, "dist": None if not (a and h) else round(se.cdist(a, h), 3),
                     "conf": auto["confidence"].get(f)})
    for f in BOOL:
        a, h = get(auto, f), get(ref, f)
        if a is None and h is None:
            continue
        rows.append({"field": f, "auto": a, "hand": h, "match": a == h, "conf": auto["confidence"].get(f)})
    # header rule and footer rule / band
    ar, hr = auto.get("rules") or [], ref.get("rules") or []
    rows.append({"field": "rules", "auto": [(r["y"], r["color"], r["pt"]) for r in ar],
                 "hand": [(r["y"], r["color"], r["pt"]) for r in hr], "conf": auto["confidence"].get("rules")})
    rows.append({"field": "footer.rule", "auto": get(auto, "footer.rule"), "hand": get(ref, "footer.rule"),
                 "conf": auto["confidence"].get("footer.rule")})
    rows.append({"field": "footer.band", "auto": get(auto, "footer.band"), "hand": get(ref, "footer.band"),
                 "conf": auto["confidence"].get("footer.band")})
    # palette coverage: each hand palette/family colour's distance to the nearest auto colour
    auto_c = list((auto.get("palette") or {}).values()) + [c for f in auto.get("families") or [] for c in f]
    hand_c = [ref["palette"][k] for k in ("primary", "accent", "accent_light", "tint") if ref["palette"].get(k)]
    hand_c += [f[0] for f in ref.get("families") or []]
    near = [min(se.cdist(h, a) for a in auto_c) for h in hand_c] if auto_c else []
    rows.append({"field": "palette.coverage", "hand_n": len(hand_c),
                 "within_0.08": sum(d <= 0.08 for d in near), "median_dist": round(statistics.median(near), 3)
                 if near else None})
    return rows


def insample():
    res = {}
    for bank, (slug, fit, _, _) in BANKS.items():
        if not slug:
            continue
        auto = se.extract([m(p) for p in fit], slug=f"auto-{bank}")
        res[bank] = {"auto": auto, "rows": compare(auto, hand(slug))}
    return res


def heldout():
    res = {}
    for bank, (slug, fit, same, other) in BANKS.items():
        auto = se.extract([m(p) for p in fit], slug=f"auto-{bank}")
        rows = []
        for kind, pages in (("same-deck", same), ("other-deck", other)):
            for p in pages:
                t = m(p)["title"]
                pred = auto.get("title", {})
                r = {"page": Path(p).stem, "kind": kind}
                if t and pred.get("top") is not None:
                    r.update(top_err=round(pred["top"] - t["top"], 4),
                             size_ratio=round(pred["size"] / (t["cap"] / se.CAP), 3),
                             color_dist=round(se.cdist(pred["color"], t["color"]), 3),
                             x_err=round(pred["x"] - t["x"], 4), truth={k: t[k] for k in ("top", "cap", "x", "color")})
                else:
                    r["miss"] = "no title found" if not t else "no prediction"
                if slug:  # the hand profile's prediction on the same page
                    h = hand(slug)["title"]
                    if t:
                        r["hand"] = {"top_err": round(h["top"] - t["top"], 4),
                                     "size_ratio": round(h["size"] / (t["cap"] / se.CAP), 3),
                                     "color_dist": round(se.cdist(h["color"], t["color"]), 3)}
                rows.append(r)
        res[bank] = {"title": auto.get("title"), "conf": {k: v for k, v in auto["confidence"].items()
                                                         if k.startswith("title")}, "rows": rows}
    return res


def survey():
    """Morgan Stanley subtitle colour on every page of five Cherry Tree decks, the Soho deck and its siblings."""
    import glob
    decks = {f"cherry-tree {d}": f"{E}0001104659-26-120740/tm2628180d1_ex99-{d}/*.jpg"
             for d in ("cv", "cvi", "cvii", "cviii", "cix")}
    decks.update({f"soho {d}": f"{E}0001140361-25-035726/ny20055352x2_ex16-{d}/*.jpg"
                  for d in ("cii", "ciii", "civ", "cv", "cvi")})
    out = {}
    for name, pat in decks.items():
        vals = []
        for f in sorted(glob.glob(str(CORPUS / pat))):
            s = se.measure_page(f)["subtitle"]
            if not s or not s["color"]:
                continue
            r, g, b = se._rgb(s["color"])
            if b - r >= 80 and b >= 150:  # the cyan-blue subtitle, not black or grey second lines
                vals.append((Path(f).stem, s["color"], round(s["cap"] * 1000, 1)))
        med = se._hex([statistics.median(se._rgb(v[1])[i] for v in vals) for i in range(3)]) if vals else None
        out[name] = {"n": len(vals), "median": med, "values": vals,
                     "spread": round(max(se.cdist(v[1], med) for v in vals), 3) if vals else None,
                     "dist_1E90C8": round(se.cdist(med, "1E90C8"), 3) if med else None,
                     "dist_009FD9": round(se.cdist(med, "009FD9"), 3) if med else None}
        print(name, json.dumps({k: v for k, v in out[name].items() if k != "values"}), flush=True)
    return out


def render(out: Path):
    """The four renderer-ceiling oracles in the auto profile (renderable over a neutral base) vs the hand one."""
    import renderer_ceiling as rc
    from firm_memory import render_pptx as rp
    from firm_memory.fidelity import heading_match, measure
    rc.CORPUS = CORPUS
    autos = {b: se.extract([m(p) for p in BANKS[b][1]], slug=f"auto-{b}") for b in
             ("morgan-stanley", "goldman-sachs", "citi")}
    res = {}
    for key, bank in (("MS9", "morgan-stanley"), ("GS6", "goldman-sachs"), ("MS19", "morgan-stanley"),
                      ("CITI14", "citi")):
        tid, sl = rc.v2(key)
        real = rc.page_path(tid)
        size = rc.size_of(real)
        spec = {"spec": 2, "deck": rc.DECK, "slides": [sl]}
        row = {}
        prof = se.renderable(autos[bank], base="neutral")
        (out / f"auto-{bank}.json").write_text(json.dumps(prof, indent=1))
        for name, style in (("hand", bank), ("auto", prof)):
            pptx = out / f"{key}-{name}.pptx"
            try:
                rp.render(spec, pptx, size, style=style)
                png = rp.to_png(pptx, out, width=size[0])[0]
                mm = measure(png)
                row[name] = {"png": str(png), "dark": round(mm["dark"], 3), "gap": round(mm["gap"], 3),
                             **{k: (round(v, 3) if isinstance(v, float) else v)
                                for k, v in heading_match(real, png).items()}}
            except ValueError as e:
                row[name] = {"error": str(e)}
        res[key] = row
        print(key, json.dumps(row), flush=True)
    return res


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--corpus" in args:
        i = args.index("--corpus")
        CORPUS = Path(args[i + 1])
        del args[i:i + 2]
    if "--out" in args:
        i = args.index("--out")
        OUT = Path(args[i + 1])
        del args[i:i + 2]
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = args[0] if args else "all"
    for c in (("insample", "heldout", "render", "survey") if cmd == "all" else (cmd,)):
        r = render(OUT) if c == "render" else globals()[c]()
        (OUT / f"{c}.json").write_text(json.dumps(r, indent=1, default=str))
        print("wrote", OUT / f"{c}.json")
