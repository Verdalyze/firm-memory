"""AUTO-space arm: space allocation for autonomous pages (docs/research/protocols/AUTO-space.md). No model calls.

    cd <repo> && env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
        uv run python scripts/auto_space.py CMD [options]
      learn                                  # bank space targets from the EDGAR fit half (pixel code of auto_bench)
      run --config NAME --split dev|heldout [--lam X] [--no-pair]
                                             # the arm on the AUTO benchmark; outputs under OUT/NAME
      sheet --config NAME --split dev|heldout # before/after contact sheets of changed pages (baseline: bench/best)

The generator renders every candidate once (cached under OUT/cache) and attaches its pixel space ("space"), penalty
("pen") and smallest body type over the house size ("least"). Valid picks are ranked by score - lam * pen in the
chooser; a frame without a valid pick gets the space-solved fallback; the pairer puts two short frames on one page.
"""
import hashlib
import json
import multiprocessing
import os
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import auto_bench as ab  # noqa: E402

from firm_memory import compose as cp  # noqa: E402
from firm_memory import space  # noqa: E402

OUT = ab.ROOT / "firm-memory-auto/space"
CACHE = OUT / "cache"
LAM = float(os.environ.get("AUTO_SPACE_LAM", "0.5"))


# --- learned targets -------------------------------------------------------------------------------------------
def learn():
    """Fill, cover, band and mid-gap quantiles of 240 fit-half analysis pages (first by sha1 of the path)."""
    rows = [str(jpg) for acc, jpg, ann in ab.real_pages() if ab.half(acc) == "fit"]
    sample = sorted(rows, key=lambda p: hashlib.sha1(p.encode()).hexdigest())[:ab.REAL_SAMPLE]
    with multiprocessing.Pool(8) as pool:
        sp = pool.map(ab.space_of, sample)
    q = lambda xs, p: sorted(xs)[min(len(xs) - 1, int(p * len(xs)))]
    res = {"pages": len(sp), **{k: {p: q([s[k] for s in sp], f) for p, f in (("p25", 0.25), ("median", 0.5), ("p75", 0.75),
                                                                             ("p90", 0.9))}
                                for k in ("fill", "cover", "band", "mid_gaps")}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "learned.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    return res


# --- pixel space of a candidate (cached) ------------------------------------------------------------------------
def pixel(c, size):
    """The candidate rendered as the benchmark renders a page, with its pixel space, pen and least."""
    key = hashlib.sha1(json.dumps([c["slide"], c["style"], c["opts"], list(size)], sort_keys=True, default=str)
                       .encode()).hexdigest()[:20]
    out = CACHE / key / "page"
    f = out.with_suffix(".json")
    if f.exists():
        return json.loads(f.read_text())
    r = ab._render_safe((str(out), c, list(size)))
    if "error" not in r:
        r["pen"] = space.penalty(r)
        r["least"] = min(r["used"]) / r["house_pt"] if r.get("used") else None
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(r))
    return r


def _scored(c, size):
    r = pixel(c, size)
    if "error" in r:
        return dict(c, pen=1.0, least=None, space=None)
    return dict(c, pen=r["pen"], least=r["least"], collisions=r["collisions"], overflow=r["overflow"],
                space={k: r[k] for k in ("fill", "cover", "band", "mid_gaps")})


def guard(cands):
    """Amendment 1: valid picks that overflow or collide are dropped when a clean pick exists."""
    clean = [c for c in cands if c.get("space") and not c.get("overflow") and not c.get("collisions")]
    return clean or cands


# --- the generator: space-scored valid picks, or the space-solved fallback ----------------------------------------
def generator(slide, house, size):
    picks = ab.best_generator(slide, house, size)
    if picks:
        return guard([_scored(c, size) for c in picks])
    return solve_fallback(slide, house, size)


def solve_fallback(slide, house, size):
    """Of the frame as written, the frame with rows stretched and up to 4 RELAXED-space picks: the lowest pen that
    adds no collision over the frame as written. Marked fallback (not valid)."""
    prof = ab.best_profile(house)
    raw = ab.fallback(slide, house, size)
    opts = list(raw)
    d = cp.distribute(slide, prof, tuple(size), tighten=())
    if d and not d["m"].get("error"):
        opts.append({"slide": d["slide"], "score": -1.0, "sig": cp.signature(d["m"]), "style": d["style"],
                     "opts": d["m"]["opts"], "fallback": True, "solve": "stretch " + d["step"]})
    res = cp.distinct(slide, k=4, style=prof, size=tuple(size), bank=house, wide=True, balance="stretch",
                      limits=dict(cp.RELAXED, tables=True))
    opts += [{"slide": p["slide"], "score": -1.0, "sig": p["sig"], "style": p.get("style", prof), "opts": p["opts"],
              "fallback": True, "solve": "relaxed"} for p in res["picked"]]
    scored = [s for s in (_scored(c, size) for c in opts) if s["space"] is not None]
    as_written = next((s for s in scored if not s.get("solve")), None)
    ok = [s for s in scored if s["collisions"] <= (as_written["collisions"] if as_written else 0)
          and s["overflow"] <= (as_written["overflow"] if as_written else 0)]
    return [min(ok, key=lambda s: s["pen"])] if ok else raw


# --- the chooser: variety (deck.choose) on score - lam * pen ------------------------------------------------------
def chooser(pages):
    for pg in pages:
        for c in pg["candidates"]:
            if "pen" in c and not c.get("fallback"):
                c["score"] = c["score"] - LAM * c["pen"]
    return ab.best_chooser(pages)


# --- the pairer: two short adjacent frames on one page --------------------------------------------------------------
def _best(u):
    return min((c for c in u[2] if c.get("space")), key=lambda c: c["pen"], default=None)


def _pair_deck(job):
    did, h, z, units = job
    best = [_best(u) for u in units]
    short = [b is not None and b["space"]["fill"] < space.TARGET["fill_p25"] for b in best]
    merged = {}

    def ok(i):
        if not (short[i] and short[i + 1]):
            return False
        m = space.pair(units[i][1], units[i + 1][1])
        if m is None:
            return False
        bar = min(best[i]["pen"], best[i + 1]["pen"])
        cands = [c for c in generator(m, h, z) if not c.get("fallback") and (c.get("least") or 0) >= 0.95
                 and c["pen"] < bar]
        if not cands:
            return False
        merged[i] = (f"{units[i][0]}+{units[i + 1][0]}", m, cands, units[i][3] + units[i + 1][3])
        return True

    pairs = dict(space.greedy_pairs(len(units), ok))
    out, i = [], 0
    while i < len(units):
        if i in pairs:
            out.append(merged[i])
            i += 2
        else:
            out.append(units[i])
            i += 1
    return out


def pairer(jobs):
    with multiprocessing.Pool(8) as pool:
        return dict(zip([j[0] for j in jobs], pool.map(_pair_deck, jobs)))


def no_pairer(jobs):
    return {j[0]: j[3] for j in jobs}


# --- driver --------------------------------------------------------------------------------------------------------
def run(config, which, pair=True):
    ab.OUT = OUT
    return ab.run(config, which, "auto_space:generator", "auto_space:chooser",
                  pair_spec="auto_space:pairer" if pair else None)


def changed(config, which, seed=20261223, n=12):
    """Held-out (or dev) frames whose page changed against the baseline: pairs first (up to 4), then a seeded draw."""
    plan = json.loads((OUT / config / f"plan-{which}.json").read_text())
    base = json.loads((ab.ROOT / "firm-memory-auto/bench/best/plan-all.json").read_text())
    groups = set(ab.split()["splits"][which])
    bmap = {(d["deck"], r["content"]): r for d in base for r in d["pages"]}
    pairs, singles = [], []
    for d in plan:
        if d["deck"].split("@")[0] not in groups:
            continue
        for r in d["pages"]:
            if "covers" in r:
                pairs.append((d["deck"], r, [bmap.get((d["deck"], s)) for s in r["covers"]]))
            elif bmap.get((d["deck"], r["content"])) and bmap[(d["deck"], r["content"])]["slide"] != r["slide"]:
                singles.append((d["deck"], r, [bmap[(d["deck"], r["content"])]]))
    rng = random.Random(seed)
    pick = rng.sample(pairs, min(4, len(pairs)))
    pick += rng.sample(singles, min(n - len(pick), len(singles)))
    return pick


def _tile(path, row_pairs, w=760):
    """One PNG (Chrome) of rows [(caption, left images, right images)]; images stack inside their side."""
    from firm_memory.generate import render
    rows, y = [], 0
    for cap, left, right in row_pairs:
        def col(imgs, x):
            return (f'<div style="position:absolute;left:{x}px;top:{y + 22}px;width:{w}px">' + "".join(
                f'<img src="file://{i}" style="width:{w}px;display:block;border:1px solid #999;margin-bottom:6px">'
                for i in imgs) + "</div>")
        hgt = max(len(left), len(right)) * (w * 0.78 + 8) + 30
        rows.append(f'<div style="position:absolute;left:8px;top:{y}px;font:14px Arial">{cap}</div>'
                    + col(left, 8) + col(right, w + 28))
        y += hgt
    html = Path(path).with_suffix(".html")
    html.write_text(f'<!doctype html><body style="margin:0;background:#ddd">{"".join(rows)}</body>')
    render(html, Path(path), (2 * w + 40, int(y)))


def sheet(config, which, seed=20261223):
    """Blinded before/after sheets of the changed sample, 3 items a sheet: sides drawn at random; key kept apart."""
    items = changed(config, which, seed)
    rng = random.Random(seed + 1)
    d = OUT / config / f"sheets-{which}"
    d.mkdir(parents=True, exist_ok=True)
    key, rows = [], []
    for n, (deck, after, befores) in enumerate(items, 1):
        b = [str(Path(x["out"]).with_suffix(".png")) for x in befores if x]
        a = [str(Path(after["out"]).with_suffix(".png"))]
        left_after = rng.random() < 0.5
        rows.append((f"item {n:02d}", a if left_after else b, b if left_after else a))
        key.append({"item": n, "deck": deck, "content": after["content"], "after": "left" if left_after else "right",
                    "pair": "covers" in after})
    for k in range(0, len(rows), 3):
        _tile(d / f"blind-{k // 3 + 1}.png", rows[k:k + 3])
    (OUT / config / f"eye-key-{which}.json").write_text(json.dumps(key, indent=1))
    print(f"{len(items)} items -> {d}")


def before_after(config, which, decks):
    """Unblinded sheets for the record: each named deck, baseline pages left, arm pages right."""
    plan = {d["deck"]: d for d in json.loads((OUT / config / f"plan-{which}.json").read_text())}
    base = {d["deck"]: d for d in json.loads((ab.ROOT / "firm-memory-auto/bench/best/plan-all.json").read_text())}
    d = OUT / config / f"sheets-{which}"
    d.mkdir(parents=True, exist_ok=True)
    for deck in decks:
        png = lambda r: str(Path(r["out"]).with_suffix(".png"))
        _tile(d / f"deck-{deck.replace(':', '-')}.png",
              [(f"{deck}: baseline (left) | AUTO-space (right)", [png(r) for r in base[deck]["pages"]],
                [png(r) for r in plan[deck]["pages"]])], w=520)


# --- the registered comparison (protocol bars H1-H7) -----------------------------------------------------------------
def _pages(plan_file, groups):
    """{deck: [page record]} with each page's render measures, frames covered and fallback flag."""
    out = {}
    for d in json.loads(Path(plan_file).read_text()):
        if d["deck"].split("@")[0] not in groups:
            continue
        rows = []
        for r in d["pages"]:
            j = json.loads(Path(r["out"]).with_suffix(".json").read_text())
            if "error" in j:
                continue
            rows.append(dict(j, fallback=r["fallback"], covers=r.get("covers", [r["content"]])))
        out[d["deck"]] = {"frames": len(d["contents"]), "pages": rows}
    return out


def sign_test(wins, losses):
    """One-sided P(X >= wins) for X ~ Binomial(wins + losses, 1/2)."""
    from math import comb
    n = wins + losses
    return sum(comb(n, k) for k in range(wins, n + 1)) / 2 ** n if n else 1.0


def compare(config, which, base_plan=None):
    ref = ab.load_reference()["space (check sample)"]
    tgt = {"fill": ref["fill"]["median"], "cover": ref["cover"]["median"], "band": ref["band"]["p75"]}
    groups = set(ab.split()["splits"][which])
    arms = {"baseline": _pages(base_plan or ab.ROOT / "firm-memory-auto/bench/best/plan-all.json", groups),
            "arm": _pages(OUT / config / f"plan-{which}.json", groups)}
    res = {}
    for name, decks in arms.items():
        ps = [p for d in decks.values() for p in d["pages"]]
        n = len(ps)
        res[name] = {
            "pages": n, "frames": sum(d["frames"] for d in decks.values()),
            "fill < real p25 (share)": round(sum(p["fill"] < ref["fill"]["p25"] for p in ps) / n, 3),
            "fill (median)": round(sorted(p["fill"] for p in ps)[n // 2], 3),
            "band > real p75 (share)": round(sum(p["band"] > ref["band"]["p75"] for p in ps) / n, 3),
            "band > 0.15 (pages)": sum(p["band"] > 0.15 for p in ps),
            "mid-gap pages": sum(p["mid_gaps"] > 0 for p in ps),
            "collision pages": sum(p["collisions"] > 0 for p in ps), "overflow pages": sum(p["overflow"] > 0 for p in ps),
            "frames with a valid page": sum(len(p["covers"]) for p in ps if not p["fallback"]),
            "missing frames": sum(d["frames"] for d in decks.values()) - sum(len(p["covers"]) for p in ps),
            "fallback pages": sum(p["fallback"] for p in ps), "paired pages": sum(len(p["covers"]) > 1 for p in ps),
            "deck pen": {k: sum(space.penalty(p, tgt) for p in d["pages"]) / max(len(d["pages"]), 1) for k, d in decks.items()}}
    b, a = res["baseline"], res["arm"]
    wins = sum(a["deck pen"][k] < b["deck pen"][k] - 1e-9 for k in a["deck pen"])
    losses = sum(a["deck pen"][k] > b["deck pen"][k] + 1e-9 for k in a["deck pen"])
    bars = {
        "H1 fill": a["fill < real p25 (share)"] <= b["fill < real p25 (share)"] * 2 / 3 and a["fill (median)"] >= b["fill (median)"],
        "H2 bands": a["band > real p75 (share)"] <= b["band > real p75 (share)"] * 2 / 3 and a["band > 0.15 (pages)"] <= b["band > 0.15 (pages)"] / 2,
        "H3 mid gaps": a["mid-gap pages"] <= b["mid-gap pages"] / 2,
        "H4 no new collisions": a["collision pages"] <= b["collision pages"] and a["overflow pages"] <= b["overflow pages"],
        "H5 coverage": a["frames with a valid page"] >= b["frames with a valid page"] and a["missing frames"] <= b["missing frames"],
        "H7 decks": {"wins": wins, "losses": losses, "p": round(sign_test(wins, losses), 4), "pass": sign_test(wins, losses) < 0.05}}
    for r in res.values():
        r["deck pen (mean)"] = round(sum(r["deck pen"].values()) / len(r["deck pen"]), 4)
        r.pop("deck pen")
    out = {"targets (check half)": tgt, **res, "bars": bars}
    (OUT / config / f"compare-{which}.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    opt = lambda k, dflt=None: args[args.index(k) + 1] if k in args else dflt
    if args[0] == "learn":
        learn()
    elif args[0] == "run":
        if "--lam" in args:
            os.environ["AUTO_SPACE_LAM"] = opt("--lam")
            LAM = float(opt("--lam"))
        run(opt("--config"), opt("--split"), pair="--no-pair" not in args)
    elif args[0] == "compare":
        compare(opt("--config"), opt("--split"))
    elif args[0] == "sheet":
        sheet(opt("--config"), opt("--split"))
    elif args[0] == "decks":
        before_after(opt("--config"), opt("--split"), args[args.index("--decks") + 1].split(","))
