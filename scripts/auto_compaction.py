"""AUTO-compaction arm (docs/research/protocols/AUTO-compaction.md): generator hooks for scripts/auto_bench.py and the
arm's analysis. No model calls.

    cd <repo> && env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
        uv run python scripts/auto_compaction.py CMD
      run CONFIG SPLIT     # CONFIG fit95 | compact; SPLIT dev | heldout (bench run, outputs under compaction/)
      analyse SPLIT        # F95, missing, sign test, information retained, guards: best vs fit95 vs compact
      qw ARM               # the 20 wave 4 Q/W real-content pages: ARM w (baseline) | compact
      qwscore              # W's strict primary for both arms
      sheet SPLIT          # before/after contact sheet of compacted frames
"""
import json
import math
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).parent))
import auto_bench as ab  # noqa: E402

from firm_memory import compact  # noqa: E402

OUT = ab.ROOT / "firm-memory-auto/compaction"
BEST = ab.ROOT / "firm-memory-auto/bench/best"


# --- fit of a candidate ------------------------------------------------------------------------------------------
def least_of(c, size, overflow=False):
    """Smallest body size the candidate draws at over the house body pt (the bench's `least`); None if it records
    none (a football field). `overflow`: also return the bench's static overflow count."""
    from firm_memory import render_pptx as rp
    import wave4_w_fit as w
    with tempfile.TemporaryDirectory() as td:
        rp._USED.clear()
        rp.render({"spec": 2, "deck": ab.DECK, "slides": [c["slide"]]}, Path(td) / "c.pptx", tuple(size),
                  style=c["style"], **(c["opts"] or {}))
        used = list(rp._USED)
        over = len(w.overflow(Path(td) / "c.pptx")) if overflow else 0
    lv = min(used) / w.house_pt(c["style"], size) if used else None
    return (lv, over) if overflow else lv


_CACHE = {}


def _cached(slide, house, size):
    """The baseline run's own candidates for this exact frame (gen.jsonl of bench/best), so rung 0 is the baseline's
    output and is not recomputed; None for a frame it did not see (a compacted one)."""
    if not _CACHE:
        src = ab.contents()
        for ln in (BEST / "gen.jsonl").read_text().splitlines():
            r = json.loads(ln)
            g, h, z = r["deck"].split("@")
            _CACHE[(json.dumps(src[r["content"]], sort_keys=True), h, int(z))] = r["cands"]
    return _CACHE.get((json.dumps(slide, sort_keys=True), house, int(size[0])))


def _cands(slide, house, size):
    hit = _cached(slide, house, size)
    if hit is not None:
        return hit
    try:
        c = ab.best_generator(slide, house, size)
    except Exception:  # noqa: BLE001 - as the bench: a frame that cannot be composed has no generated page
        c = []
    if not c:
        try:
            c = ab.fallback(slide, house, size)
        except Exception:  # noqa: BLE001
            c = []
    return c


def _fitting(cands, size, strict=False):
    """Candidates at >= 95% of house type (or recording no type); `strict` (compacted frames, Amendment 2): and no
    static overflow."""
    out = []
    for c in cands:
        try:
            lv, over = least_of(c, size, overflow=True) if strict else (least_of(c, size), 0)
        except Exception:  # noqa: BLE001 - a candidate that does not redraw does not fit
            continue
        if (lv is None or lv >= 0.95) and not over:
            out.append(dict(c, least=lv))
    return out


def fit95_generator(slide, house, size):
    """Control: the baseline's candidates, only the fitting ones when any fit."""
    c0 = _cands(slide, house, tuple(size))
    return _fitting(c0, size) or c0


def compact_generator(slide, house, size):
    """The arm: fit95, then the ladder's rungs on the source frame until one yields a fitting candidate."""
    from firm_memory import compose as cp
    size = tuple(size)
    c0 = _cands(slide, house, size)
    good = _fitting(c0, size)
    if good:
        return [dict(c, rung="none") for c in good]
    prof = ab.best_profile(house)
    err = lambda s: cp.measure(s, prof, size, deck=ab.DECK).get("error")
    for rung, s2, log in compact.ladder(slide, err):
        good = _fitting(_cands(s2, house, size), size, strict=True)
        if good:
            return [dict(c, rung=rung, src2=s2, log=log) for c in good]
    return [dict(c, rung="failed") for c in c0]


# --- run ---------------------------------------------------------------------------------------------------------
def run(config, which):
    ab.OUT = OUT
    gen = {"fit95": "auto_compaction:fit95_generator", "compact": "auto_compaction:compact_generator"}[config]
    return ab.run(config, which, gen, None)


# --- analysis ----------------------------------------------------------------------------------------------------
def _plan(base, which):
    f = base / f"plan-{which}.json"
    if not f.exists():
        f = base / "plan-all.json"
    return json.loads(f.read_text())


def frames(base, which):
    """{(deck, content): row} for every frame of the split: drawn, least, ok (F95), rung, info."""
    src = ab.contents()
    sp = ab.split()
    groups = set(sp["splits"][which])
    gen = {}
    if (base / "gen.jsonl").exists():
        for ln in (base / "gen.jsonl").read_text().splitlines():
            r = json.loads(ln)
            gen[(r["deck"], r["content"])] = r
    out = {}
    for d in _plan(base, which):
        if d["deck"].split("@")[0] not in groups:
            continue
        for s in d["contents"]:
            out[(d["deck"], s)] = {"drawn": False, "ok": False, "rung": None}
        for row in d["pages"]:
            drawn = json.loads(Path(row["out"]).with_suffix(".json").read_text())
            key = (d["deck"], row["content"])
            if "error" in drawn:
                continue
            least = min(drawn["used"]) / drawn["house_pt"] if drawn.get("used") else None
            c = (gen.get(key) or {}).get("cands", [])
            c = c[row["pick"]] if row["pick"] < len(c) else {}
            text = ab._without(drawn["text"], drawn.get("ticks", []))
            a = Counter(t for t in ab.NUM.findall(" ".join(compact.strings(src[row["content"]]))))
            b = Counter(t for t in ab.NUM.findall(" ".join(text)))
            out[key] = {"drawn": True, "least": least, "collisions": drawn["collisions"], "overflow": drawn["overflow"],
                        "ok": least is not None and least >= 0.95 and not drawn["collisions"] and not drawn["overflow"],
                        "rung": c.get("rung"), "src2": c.get("src2"), "log": c.get("log"), "png": drawn["png"],
                        "num_kept": (sum((a & b).values()), sum(a.values())), "fallback": row["fallback"],
                        "sizes": len(drawn["sizes"]), "fill": drawn["fill"], "form": ab.form(row["slide"])}
    return out


def sign_p(diffs):
    """One-sided sign test p (more positive than negative), ties dropped."""
    pos, neg = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
    n = pos + neg
    return sum(math.comb(n, k) for k in range(pos, n + 1)) / 2 ** n if n else 1.0


def analyse(which):
    arms = {"best": BEST, "fit95": OUT / "fit95", "compact": OUT / "compact"}
    fr = {k: frames(v, which) for k, v in arms.items() if (v / f"plan-{which}.json").exists() or k == "best"}
    src = ab.contents()
    res = {}
    for k, f in fr.items():
        decks = Counter(d for d, _ in f)
        res[k] = {"frames": len(f), "F95": sum(r["ok"] for r in f.values()), "missing": sum(not r["drawn"] for r in f.values()),
                  "per deck F95": {d: sum(f[(d2, s)]["ok"] for d2, s in f if d2 == d) for d in decks}}
    if "compact" in fr:
        c, b = fr["compact"], fr["best"]
        comp = {k: r for k, r in c.items() if r.get("rung") not in (None, "none", "failed")}
        checks = [compact.kept(src[s], r["src2"]) for (d, s), r in comp.items()]
        nk = [r["num_kept"] for r in comp.values() if r["drawn"]]
        res["compact"].update({
            "rungs": dict(Counter(r.get("rung") for r in c.values())),
            "compacted frames": len(comp),
            "compacted frames F95": sum(r["ok"] for r in comp.values()),
            "spec check pass": sum(ok for ok, _, _ in checks), "spec check fail": [
                (s, lost, words) for ((d, s), r), (ok, lost, words) in zip(comp.items(), checks) if not ok],
            "multiset shortfall tokens": sum(sum(lost.values()) for _, lost, _ in checks),
            "drawn number retention (compacted)": round(sum(a for a, _ in nk) / max(sum(n for _, n in nk), 1), 4),
            "drawn number retention (same frames, best)": round(
                sum(b[k]["num_kept"][0] for k in comp if b[k]["drawn"]) / max(sum(b[k]["num_kept"][1] for k in comp if b[k]["drawn"]), 1), 4),
        })
        for ref in ("best", "fit95"):
            if ref in res:
                dd = [res["compact"]["per deck F95"][d] - res[ref]["per deck F95"][d] for d in res["compact"]["per deck F95"]]
                res["compact"][f"vs {ref}"] = {"F95 diff": res["compact"]["F95"] - res[ref]["F95"],
                                               "decks +/-/=": [sum(x > 0 for x in dd), sum(x < 0 for x in dd), sum(x == 0 for x in dd)],
                                               "sign p (one-sided)": round(sign_p(dd), 4),
                                               "frames gained": sum(fr["compact"][k]["ok"] and not fr[ref][k]["ok"] for k in fr[ref]),
                                               "frames lost": sum(fr[ref][k]["ok"] and not fr["compact"][k]["ok"] for k in fr[ref])}
    for k in res:
        res[k].pop("per deck F95")
    (OUT / f"analyse-{which}.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))
    return res


# --- the 20 real-content pages (wave 4 Q / W) --------------------------------------------------------------------
def _qw():
    import wave4_q_teardown as q
    import wave4_w_fit as w
    q.OUT = ab.ROOT / "firm-memory-wave4-q"  # module paths assume the main checkout's parent
    w.OUT = OUT / "qw"
    w.TMP = OUT / "qw/tmp"
    return q, w


def qw(arm):
    """Draw the 20 pages with W's calibrated profile; arm "compact" walks the ladder on the spec until the page
    draws at profile scale 1.0 with every panel >= 95% of house type."""
    from firm_memory import collide, compose as cp
    from firm_memory import render_pptx as rp
    from firm_memory import house
    q, w = _qw()
    orig = w.spec_of
    for key in q.PAGES:
        prof = w.calibrated(key)
        size = house.size_of(q.OUT / key / "real.jpg")
        out = w.OUT / key
        out.mkdir(parents=True, exist_ok=True)
        spec = orig(key)
        rung, log = "none", []
        w.spec_of = lambda k, s=spec: s
        res = w.draw(key, prof, out / f"{arm}.pptx", floor=(prof.get("fit") or {}).get("body"))
        if arm == "compact" and not (res[1] == 1.0 and res[4] is not None and res[4] >= 0.95):
            def err(sl):
                m = cp.measure(sl, prof, size, deck=spec["deck"])
                return m.get("error")
            for name, sl2, lg in compact.ladder(spec["slides"][0], err):
                s2 = dict(spec, slides=[sl2])
                w.spec_of = lambda k, s=s2: s
                r2 = w.draw(key, prof, out / f"{arm}.pptx", floor=(prof.get("fit") or {}).get("body"))
                if r2[1] == 1.0 and r2[4] is not None and r2[4] >= 0.95:
                    res, rung, log, spec = r2, name, lg, s2
                    break
            else:
                w.spec_of = lambda k, s=spec: s  # nothing fits: draw the page as written
                res = w.draw(key, prof, out / f"{arm}.pptx", floor=(prof.get("fit") or {}).get("body"))
        w.spec_of = orig
        share, scale, opts, e, least = res
        rec = {"share": share, "least": least, "scale": scale, "first_error": e, "house_pt": w.house_pt(prof, size),
               "rung": rung, "log": log, "kept": compact.kept(orig(key)["slides"][0], spec["slides"][0])[:2]}
        if share is not None:
            png = rp.to_png(out / f"{arm}.pptx", out, width=size[0])[0]
            png.rename(out / f"{arm}.png")
            xml = cp.read(out / f"{arm}.pptx")["xml"]
            rec.update(collisions=len(collide.collisions(xml)), overflow=len(w.overflow(out / f"{arm}.pptx")))
        (out / f"{arm}.json").write_text(json.dumps(rec, indent=1, default=str))
        print(key, arm, {k: v for k, v in rec.items() if k != "log"}, flush=True)


def qwscore():
    from firm_memory import house
    q, w = _qw()
    rows = {}
    for key in q.PAGES:
        real = q.measures(q.OUT / key / "real.jpg")
        for arm in ("w", "compact"):
            f = w.OUT / key / f"{arm}.json"
            if not f.exists():
                continue
            log = json.loads(f.read_text())
            r = rows.setdefault(key, {})[arm] = {"least": log["least"], "scale": log["scale"], "rung": log.get("rung")}
            if log["share"] is None:
                r["primary"] = False
                continue
            gap = q.residuals(real, q.measures(w.OUT / key / f"{arm}.png"))["gap_ours"]
            clean = log["scale"] == 1.0 and not log["collisions"] and not log["overflow"] and gap <= house.MAX_GAP
            r.update(gap=round(gap, 3), collisions=log["collisions"], overflow=log["overflow"],
                     primary=bool(clean and log["least"] >= 0.95), kept=log.get("kept"))
    tot = {a: sum(r.get(a, {}).get("primary", False) for r in rows.values()) for a in ("w", "compact")}
    lost = [k for k, r in rows.items() if r.get("w", {}).get("primary") and not r.get("compact", {}).get("primary")]
    gained = [k for k, r in rows.items() if r.get("compact", {}).get("primary") and not r.get("w", {}).get("primary")]
    res = {"primary": tot, "gained": gained, "lost": lost, "pages": rows}
    (w.OUT / "score.json").write_text(json.dumps(res, indent=1, default=str))
    for k, r in rows.items():
        print(k, r)
    print(json.dumps({k: v for k, v in res.items() if k != "pages"}))
    return res


# --- contact sheet (stdlib BMP, then sips to PNG, as wave 4 Q) ------------------------------------------------------
def _grid(rows, out, width=640):
    """rows: [[path or None, ...]]; each row's images side by side, rows stacked; None = grey tile."""
    import struct
    import subprocess
    from firm_memory import fidelity as fd
    grey = lambda h: (width, h, [b"\xdd" * (width * 3)] * h, 3)
    lines, pad = [], b"\xff" * 3 * 12
    for row in rows:
        imgs = [fd._load(Path(p), width) if p else None for p in row]
        hh = max((i[1] for i in imgs if i), default=width * 3 // 4)
        imgs = [i or grey(hh) for i in imgs]
        for y in range(hh):
            ln = b""
            for w_, h, rr, n in imgs:
                r = rr[y] if y < h else b"\xff" * (w_ * n)
                ln += (r if n == 3 else b"".join(r[i:i + 3] for i in range(0, w_ * 4, 4))) + pad
            lines.append(ln)
        lines += [b"\x00" * len(lines[-1])] * 6  # a dark rule between rows
    wt = len(lines[0]) // 3
    lines = [ln + b"\x00" * (-len(ln) % 4) for ln in lines]
    data = b"".join(reversed(lines))
    bmp = Path(str(out) + ".bmp")
    bmp.write_bytes(b"BM" + struct.pack("<IHHI", 54 + len(data), 0, 0, 54)
                    + struct.pack("<IiiHHIIiiII", 40, wt, len(lines), 1, 24, 0, len(data), 2835, 2835, 0, 0) + data)
    subprocess.run(["sips", "-s", "format", "png", str(bmp), "--out", str(out)], check=True, capture_output=True)
    bmp.unlink()


def sheet(which, per=4):
    """Before (baseline page; grey = no page) | after (arm page), for every compacted frame the arm draws; a
    legend file lists the rows."""
    c, b = frames(OUT / "compact", which), frames(BEST, which)
    keys = sorted((k for k, r in c.items() if r.get("rung") not in (None, "none", "failed") and r["drawn"]),
                  key=lambda k: (k[1], k[0]))
    out = OUT / "sheets"
    out.mkdir(parents=True, exist_ok=True)
    legend = []
    for n in range(0, len(keys), per):
        f = out / f"{which}-{n // per + 1:02d}.png"
        part = keys[n:n + per]
        _grid([[b[k].get("png") if b[k]["drawn"] else None, c[k]["png"]] for k in part], f)
        for i, k in enumerate(part):
            bl = b[k].get("least")
            legend.append(f"{f.name} row {i + 1}: {k[0]} {k[1]} rung={c[k]['rung']} least "
                          f"{'missing' if not b[k]['drawn'] else 'n/a' if bl is None else f'{bl:.2f}'} -> "
                          f"{c[k].get('least') or 0:.2f} log={json.dumps(c[k].get('log'))[:300]}")
        print(f)
    (out / f"{which}-legend.txt").write_text("\n".join(legend) + "\n")


if __name__ == "__main__":
    a = sys.argv[1:]
    {"run": lambda: run(a[1], a[2]), "analyse": lambda: analyse(a[1]), "qw": lambda: qw(a[1]),
     "qwscore": qwscore, "sheet": lambda: sheet(a[1])}[a[0]]()
