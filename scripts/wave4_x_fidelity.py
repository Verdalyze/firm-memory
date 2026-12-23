"""Wave 4 X: fidelity v2. Protocol docs/research/protocols/X-fidelity-v2.md.

  env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
    uv run python scripts/wave4_x_fidelity.py faces          # typeface pairs: one pptx, Arial vs the measured face
  ... validate dev|test                                      # AUCs and every control, v1 and v2
  ... recompute                                              # waves G, L, Q, T, N under v1 and v2

Outputs go to OUT. No model calls.
"""
import json
import random
import re
import shutil
import sys
import tempfile
import zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).parent))
import fidelity_validate as fv  # noqa: E402
from firm_memory import fidelity as fd  # noqa: E402
from _workspace import WORKSPACE

ROOT = WORKSPACE
OUT = ROOT / "firm-memory-wave4-x"
CORPUS = ROOT / "Firm_Memory_Verdalyze" / "corpus"
SEED = 20261223
# Wave 3 N: the measured face of each non-Arial bank, as drawn (the open substitute LibreOffice can use).
FACE = {"CV": "Cabin", "KR": "Nunito Sans", "MQ": "Lato", "CITI": "Work Sans"}
WAVES = {"G": ROOT / "firm-memory-wave2-g", "L": ROOT / "firm-memory-wave3-l", "Q": ROOT / "firm-memory-wave4-q",
         "T": ROOT / "firm-memory-wave4-t"}
DEV_WAVES = ("Q", "N")


# --- typeface pairs -------------------------------------------------------------------------------------------------

def face_sources():
    """(wave, key, pptx) for every rendered page of a non-Arial bank in G, L, Q and T (probes and scratch decks out)."""
    out = []
    for w, d in WAVES.items():
        for p in sorted(d.rglob("*.pptx")):
            if p.name in ("probe.pptx", "x.pptx") or "run1" in p.parts or "blind" in p.parts:
                continue
            key = next((part for part in p.relative_to(d).parts if part.split("-")[0] in FACE), None)
            if key:
                out.append((w, key, p))
    return out


def with_face(src: Path, dst: Path, face: str) -> Path:
    """A copy of the deck with every latin typeface (slides and theme) set to `face` and no render substitutes:
    the same boxes, sizes and text, another face."""
    with zipfile.ZipFile(src) as z, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as o:
        for n in z.namelist():
            data = z.read(n)
            if n.endswith(".xml") and (n.startswith("ppt/slides/") or n.startswith("ppt/theme/")
                                       or n.startswith("ppt/slideLayouts/") or n.startswith("ppt/slideMasters/")):
                data = re.sub(rb'(<a:latin typeface=")[^"]*(")', rb"\g<1>" + face.encode() + rb"\g<2>", data)
            if n == "docProps/custom.xml":
                data = re.sub(rb'(name="RenderSubstitutes"><vt:lpwstr>).*?(</vt:lpwstr>)', rb"\g<1>{}\g<2>", data, flags=re.S)
            o.writestr(n, data)
    return dst


def _render_pair(job):
    from firm_memory import render_pptx as rp
    w, key, src = job
    stem = f"{w}-{key}-{'-'.join(Path(src).relative_to(WAVES[w]).parts[:-1] + (Path(src).stem,)).replace('/', '-')}"
    stem = re.sub(r"[^A-Za-z0-9-]", "_", stem)
    res = {"wave": w, "key": key, "src": str(src), "face": FACE[key.split("-")[0]]}
    with tempfile.TemporaryDirectory() as td:
        for tag, face in (("arial", "Arial"), ("face", res["face"])):
            deck = with_face(Path(src), Path(td) / f"{stem}-{tag}.pptx", face)
            try:
                png = rp.to_png(deck, Path(td) / tag)[0]
            except Exception as e:  # a deck LibreOffice cannot draw is reported, not fatal
                res["error"] = str(e)[:200]
                return res
            res[f"{tag}_png"] = str(shutil.copy(png, OUT / "faces" / f"{stem}-{tag}.png"))
    return res


def faces():
    (OUT / "faces").mkdir(parents=True, exist_ok=True)
    jobs = face_sources()
    with ThreadPoolExecutor(4) as ex:
        rows = list(ex.map(_render_pair, jobs))
    (OUT / "faces.json").write_text(json.dumps(rows, indent=1))
    print(len(rows), "pairs,", sum("error" in r for r in rows), "errors")


# --- controls (protocol: 800 px page, body region from heading bottom + 0.01 H to 0.85 H) ---------------------------

WHITE = (255, 255, 255)


def _pixels(path):
    w, h, rows, n = fd._load(path)
    return w, h, [[(row[x * n + 2], row[x * n + 1], row[x * n]) for x in range(w)] for row in rows], (w, h, rows, n)


def _ink(p):
    lo, hi = min(p), max(p)
    return lo < 215 or hi - lo > 60


def body_region(img, w, h, px):
    hd = fd._heading(*img)
    bottom = hd["top"] + hd["height"] if hd["top"] is not None else None
    # deviation logged in the write-up: a heading run cut off by the 30% search limit has merged into the body
    if bottom is None or bottom >= 0.29:
        bottom = 0.18
    y0 = int(bottom * h + 0.01 * h)
    y1 = int(0.85 * h)
    xs = [x for x in range(w) if any(_ink(px[y][x]) for y in range(0, h, 2))]
    return y0, y1, (xs[0] if xs else 0), (xs[-1] + 1 if xs else w)


def _scale_block(block, s):
    """Area-average downscale of a block of pixel rows by s (0 < s < 1)."""
    bh, bw = len(block), len(block[0])
    nh, nw = max(1, round(bh * s)), max(1, round(bw * s))
    out = []
    for j in range(nh):
        a0, a1 = int(j / s), max(int(j / s) + 1, min(bh, int((j + 1) / s)))
        row = []
        for i in range(nw):
            b0, b1 = int(i / s), max(int(i / s) + 1, min(bw, int((i + 1) / s)))
            cells = [block[y][x] for y in range(a0, a1) for x in range(b0, b1)]
            k = len(cells)
            row.append(tuple(sum(c[q] for c in cells) // k for q in range(3)))
        out.append(row)
    return out


def control(src, dst: Path, kind):
    """The protocol's controls: shrink (body region to 70% at its top-left), shrink_bbox (whole inked bbox to 70%),
    band (0.25 H white band centred in the body region), density (every second inked row run of the body erased)."""
    w, h, px, img = _pixels(src)
    px = [list(r) for r in px]
    y0, y1, x0, x1 = body_region(img, w, h, px)
    if kind in ("shrink", "shrink_bbox"):
        if kind == "shrink_bbox":
            m = fd.measure_loaded(img)
            x0, y0, x1, y1 = (int(m["bbox"][0] * w), int(m["bbox"][1] * h), int(m["bbox"][2] * w), int(m["bbox"][3] * h))
        small = _scale_block([r[x0:x1] for r in px[y0:y1]], 0.7)
        for y in range(y0, y1):
            for x in range(x0, x1):
                px[y][x] = WHITE
        for j, row in enumerate(small):
            px[y0 + j][x0:x0 + len(row)] = row
    elif kind == "band":
        c, half = (y0 + y1) // 2, int(0.125 * h)
        for y in range(max(y0, c - half), min(y1, c + half)):
            px[y] = [WHITE] * w
    elif kind == "density":
        inked = [any(_ink(p) for p in px[y][x0:x1]) for y in range(y0, y1)]
        for k, (a, b) in enumerate(fd._runs(inked)):
            if k % 2:
                for y in range(y0 + a, y0 + b):
                    px[y] = [WHITE] * w
    fv._write_bmp(dst, w, h, [bytearray(c for p in row for c in (p[2], p[1], p[0])) for row in px])
    return dst


def _safe(fn, *a):
    try:
        return fn(*a)
    except Exception as e:  # a page that cannot be read is reported, not fatal
        print("skip", a[:1], e, file=sys.stderr)
        return None


def _control_features(job):
    src, kind, d = job
    dst = Path(d) / f"{Path(src).stem}-{kind}.{'png' if kind == 'w1600' else 'bmp'}"
    if kind == "w1600":
        f = fd.features(fv.resized_copy(src, dst, 1600))
    elif kind in ("grey", "hue", "title", "jitter"):
        f = fd.features(fv._transform(src, dst, kind))
    else:
        f = fd.features(control(src, dst, kind))
    keep = OUT / "controls" / dst.name.replace(".bmp", ".png")
    if not keep.exists() and kind in ("shrink", "band", "density", "shrink_bbox"):
        import subprocess
        subprocess.run(["sips", "-s", "format", "png", str(dst), "--out", str(keep)], capture_output=True)
    return f


def feature_cache(paths, name="features.json"):
    cache = OUT / name
    have = json.loads(cache.read_text()) if cache.exists() else {}
    todo = sorted({str(p) for p in paths} - set(have))
    with ProcessPoolExecutor(8) as ex:
        for p, f in zip(todo, ex.map(_safe, [fd.features] * len(todo), todo)):
            have[p] = f
    cache.write_text(json.dumps(have))
    return have


# --- frames: the references and floor each page is scored against ---------------------------------------------------

def split(P):
    """{page path: "dev" | "test"}: per bank, half (rounded down) dev by the registered seed."""
    rnd, out = random.Random(SEED), {}
    for b in sorted(P):
        pages = sorted(p for p, *_ in P[b])
        dev = set(rnd.sample(pages, len(pages) // 2))
        out.update({p: "dev" if p in dev else "test" for p in pages})
    return out


def wave_task(wave, key):
    import wave2_g_pipeline as g
    if wave == "G" or (wave == "N" and key != "CITI14"):
        return g.task_of(key)
    if wave in ("L", "T"):
        import wave3_l_fit as l
        return l.task_of(key)
    if wave == "Q":
        import wave4_q_teardown as q
        return q.task_of(key)
    raise KeyError((wave, key))


def wave_refs(wave, key):
    """(reference page paths, bank) a wave scored `key` against: G's `references` (never the target, never its
    type) for G, L, T, Q and N's G pages; for CITI14 (N, swarm E) the Citi pages of the target's filing."""
    if wave == "N" and key == "CITI14":
        import renderer_ceiling as rc
        rc.CORPUS = CORPUS
        tid = rc.PAGES[key][0]
        target = str(rc.page_path(tid))
        return [p for p in fv.template_pages(CORPUS, "-".join(tid.split("-")[:3]), "citi") if p != target], "citi", target
    import wave2_g_pipeline as g
    t = wave_task(wave, key)
    return g.references(t)[1], fv.norm_bank(t["bank"]), str(CORPUS / t["slide"])


# --- scoring engine: any set of terms, so design candidates can be compared on dev ------------------------------------

# Typical spreads, as fidelity.SCALE: the pool's IQR / 1.35 is floored at a third of these (body_bottom's IQR is ~0).
FLOOR_DEFAULTS = {**fd.SCALE, "gap": 0.03, "dark": 0.03, "ink": 0.03, "row_fill": 0.1, "body_bottom": 0.03, "lower": 0.1, "bands": 3,
                  "foot_rule_85": 0.03, "rules_foot_85": 1, "foot_rule_90": 0.03, "rules_foot_90": 1}
CONTROLS = ("shrink", "shrink_bbox", "band", "density", "grey", "hue", "title", "jitter", "w1600")


def derive(f):
    """Candidate footer-rule variants from the stored rule positions (protocol: redefine or drop foot terms)."""
    if f is None or "rules_y" not in f:
        return f
    for z in (0.85, 0.9):
        foot = [y for y in f["rules_y"] if y > z]
        f[f"foot_rule_{int(z * 100)}"], f[f"rules_foot_{int(z * 100)}"] = (foot[-1] if foot else None), len(foot)
    return f


def scale_of(fs, keys):
    out = {}
    for k in keys:
        v = sorted(f[k] for f in fs if f.get(k) is not None)
        iqr = (v[3 * len(v) // 4] - v[len(v) // 4]) / 1.35 if v else 0
        out[k] = max(iqr, FLOOR_DEFAULTS[k] / 3)
    return out


def make_dist(keys, S):
    """Distance over `keys` (scalar terms) plus v1's title-colour and palette terms."""
    def dist(a, b):
        terms = [fd._term(a[k], b[k], S[k]) for k in keys]
        ca, cb = a["title_rgb"], b["title_rgb"]
        terms.append((0.0 if ca is cb else 1.0) if ca is None or cb is None else
                     min(sum((p - q) ** 2 for p, q in zip(ca, cb)) ** 0.5 / 441.67 / 0.25, 1))
        pa, pb = sum(a["palette"]), sum(b["palette"])
        terms.append(0.0 if not (pa or pb) else 1.0 if not (pa and pb) else
                     sum(abs(p - q) for p, q in zip(a["palette"], b["palette"])) / 2)
        return sum(terms) / len(terms)
    return dist


def set_d(f, refs, dist):
    ds = sorted(dist(f, r) for r in refs)
    return ds[len(ds) // 2]


def span(refs, floor, dist):
    return {"ceiling": median(set_d(r, refs[:i] + refs[i + 1:], dist) for i, r in enumerate(refs)),
            "floor": median(set_d(f, refs, dist) for f in floor)}


def pct(f, refs, fc, dist):
    return fd.progress(set_d(f, refs, dist), fc["ceiling"], fc["floor"])


def load(which):
    """Pool, features (pool + every template page + controls + face pairs) for the pages of `which`."""
    P = fv.pool(CORPUS)
    sp = split(P)
    pages = [x for b in P for x in P[b]]
    tmpl = {(acc, b): fv.template_pages(CORPUS, acc, b) for b in P for _, _, acc, _ in P[b]}
    F = feature_cache({p for p, *_ in pages} | {q for v in tmpl.values() for q in v})
    jobs = [(p, k) for b in P for p, *_ in P[b] if sp[p] in which for k in CONTROLS]
    C = control_cache(jobs)
    pairs = face_pairs(which)
    F = feature_cache(set(F) | {q for r in pairs for q in (r["arial_png"], r["face_png"], *r["refs"], r["target"])})
    for f in [*F.values(), *C.values()]:
        derive(f)
    return P, sp, tmpl, F, C, pairs


def control_cache(jobs):
    cache = OUT / "controls.json"
    have = json.loads(cache.read_text()) if cache.exists() else {}
    todo = [(p, k) for p, k in jobs if f"{p}|{k}" not in have]
    (OUT / "controls").mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td, ProcessPoolExecutor(8) as ex:
        for (p, k), f in zip(todo, ex.map(_safe, [_control_features] * len(todo), [(p, k, td) for p, k in todo])):
            have[f"{p}|{k}"] = f
    cache.write_text(json.dumps(have))
    return have


def face_pairs(which):
    """Typeface pairs of the split: dev = wave 3 N's refitted pairs and wave 4 Q; test = waves G, L, T."""
    rows = []
    if "dev" in which:
        for key in ("CITI14", "CV-FF", "MQ-FF", "KR-PREC"):
            refs, bank, target = wave_refs("N", key)
            rows.append({"wave": "N", "key": key, "arial_png": str(ROOT / f"firm-memory-wave3-n/{key}-before.png"),
                         "face_png": str(ROOT / f"firm-memory-wave3-n/{key}-after.png"), "refs": refs, "bank": bank,
                         "target": target})
    for r in json.loads((OUT / "faces.json").read_text()):
        if "error" in r or ("dev" if r["wave"] in DEV_WAVES else "test") not in which:
            continue
        refs, bank, target = wave_refs(r["wave"], r["key"])
        rows.append({**r, "refs": refs, "bank": bank, "target": target})
    return rows


def evaluate(keys, which, data, S=None, quiet=False, dist=None, auc_on=None):
    """keys/S: a design candidate; or dist: a frozen distance. auc_on: the splits whose page pairs enter the AUCs
    (default `which`; the registered test AUC is on the full pool)."""
    P, sp, tmpl, F, C, pairs = data
    pool_f = [F[p] for b in P for p, *_ in P[b]]
    if dist is None:
        S = S or scale_of(pool_f, keys)
        dist = make_dist(keys, S)
    auc_items = [(b, p, acc) for b in P for p, _, acc, _ in P[b] if sp[p] in (auc_on or which)]
    items = [(b, p, acc) for b in P for p, _, acc, _ in P[b] if sp[p] in which]
    same, other, cross = [], [], []
    for i in range(len(auc_items)):
        for j in range(i + 1, len(auc_items)):
            (bi, pi, ai), (bj, pj, aj) = auc_items[i], auc_items[j]
            d = dist(F[pi], F[pj])
            (cross if bi != bj else same if ai == aj else other).append(d)
    res = {"keys": list(keys or []), "scale": S, "auc_same_filing": fd.auc(same, cross), "auc_other_filing": fd.auc(other, cross),
           "controls": {}, "faces": []}
    floors = {}
    for b, p, acc in items:
        refs = [F[q] for q in tmpl[(acc, b)] if q != p and F.get(q)]
        if b not in floors:
            floors[b] = fv.floor_set(P, F, b)
        fc = span(refs, floors[b], dist)
        base = pct(F[p], refs, fc, dist)
        row = {"base": base}
        for k in CONTROLS:
            c = C.get(f"{p}|{k}")
            row[k] = None if c is None else pct(c, refs, fc, dist) - base
        res["controls"][p] = row
    for r in pairs:
        refs = [F[q] for q in r["refs"] if F.get(q)]
        floor = floors.get(r["bank"]) or fv.floor_set(P, F, r["bank"])
        fc = span(refs, floor, dist)
        a, f = pct(F[r["arial_png"]], refs, fc, dist), pct(F[r["face_png"]], refs, fc, dist)
        res["faces"].append({"wave": r["wave"], "key": r["key"], "src": r.get("src"), "arial": a, "face": f,
                             "delta": f - a, "real": pct(F[r["target"]], refs, fc, dist)})
    if not quiet:
        summarise(res)
    return res


def verdict(out):
    """The protocol's requirements, v2 against v1."""
    a, b = out["v1"]["summary"], out["v2"]["summary"]
    beats = lambda k: b[k]["lower"] > a[k]["lower"] or (b[k]["lower"] == a[k]["lower"] == 1 and b[k]["median"] < a[k]["median"])
    req = {"1 AUC same filing >= 0.85": b["auc_same_filing"] >= 0.85,
           "2 shrink lower >= 90% and beats v1": b["shrink"]["lower"] >= 0.9 and beats("shrink"),
           "3 typeface |d| <= 10 on >= 90%, median <= 5, < v1": b["face"]["within10"] >= 0.9 and
           b["face"]["median_abs"] <= 5 and b["face"]["median_abs"] < a["face"]["median_abs"],
           "4 band lower >= 90% and beats v1": b["band"]["lower"] >= 0.9 and beats("band"),
           "5 density lower >= 90% and beats v1": b["density"]["lower"] >= 0.9 and beats("density"),
           "6 grey, hue <= -20; w1600 |median| <= 5": b["grey"]["median"] <= -20 and b["hue"]["median"] <= -20 and
           abs(b["w1600"]["median"]) <= 5}
    for k, v in req.items():
        print("PASS" if v else "FAIL", k)
    return req


def summarise(res):
    ctl = res["controls"]
    out = {"auc_same_filing": round(res["auc_same_filing"], 3), "auc_other_filing": round(res["auc_other_filing"], 3)}
    for k in CONTROLS:
        ds = [r[k] for r in ctl.values() if r[k] is not None]
        out[k] = {"n": len(ds), "lower": round(sum(d < 0 for d in ds) / len(ds), 3), "median": round(median(ds), 1)}
    fa = [abs(r["delta"]) for r in res["faces"]]
    out["face"] = {"n": len(fa), "median_abs": round(median(fa), 1), "within10": round(sum(d <= 10 for d in fa) / len(fa), 3),
                   "max_abs": round(max(fa), 1)}
    print(json.dumps(out))
    return out


# --- recomputation of waves G, L, Q, T and N under v1 and v2 ------------------------------------------------------

def recompute():
    import wave2_g_pipeline as g
    import wave3_l_fit as l
    import wave4_q_teardown as q
    import wave4_t_generator as t
    E_SCALE = json.loads((ROOT / "firm-memory-fidelity/validation.json").read_text())["scale"]
    P = fv.pool(CORPUS)
    jobs = []  # (wave, key, label, png, published v1 or None)
    for key in g.TASKS:
        r = json.loads((WAVES["G"] / key / "result.json").read_text())
        jobs.append(("G", key, "real", WAVES["G"] / key / "real.jpg", r["real"].get("style_pct")))
        jobs += [("G", key, f"v{i}", v["png"], v.get("style_pct")) for i, v in enumerate(r["variants"], 1)]
    for key in l.TASKS:
        if (WAVES["L"] / key / "result.json").exists():
            r = json.loads((WAVES["L"] / key / "result.json").read_text())
            jobs.append(("L", key, "real", WAVES["L"] / key / "real.jpg", r["real"].get("style_pct")))
            jobs += [("L", key, f"v{i}", v["png"], v.get("style_pct")) for i, v in enumerate(r["variants"], 1)
                     if r["valid"]]
    for arm in "abc":
        for key in t.KEYS:
            r, _, d = t.final(arm, key)
            if r and r["valid"] and r["variants"]:
                jobs.append(("T", key, arm, r["variants"][0]["png"], r["variants"][0].get("style_pct")))
    for mode in ("before", "after"):
        diff = json.loads((WAVES["Q"] / f"diff-{mode}.json").read_text())
        for key, r in diff.items():
            if r.get("style_pct") is not None:
                jobs.append(("Q", key, mode, WAVES["Q"] / key / f"{mode}.png", r["style_pct"]))
                jobs.append(("Q", key, "real", WAVES["Q"] / key / "real.jpg", r["real_style_pct"]))
    n_pub = json.loads((ROOT / "firm-memory-wave3-n/fid/CITI14.json").read_text())
    for key in ("CITI14", "CV-FF", "MQ-FF", "KR-PREC"):
        pub = json.loads((ROOT / f"firm-memory-wave3-n/fid/{key}.json").read_text()) if key else n_pub
        for mode in ("before", "after"):
            jobs.append(("N", key, mode, ROOT / f"firm-memory-wave3-n/{key}-{mode}.png",
                         (pub.get(f"{key}-{mode}.png") or {}).get("pct")))
    jobs = list({(w, k, lab, str(png)): pub for w, k, lab, png, pub in jobs}.items())
    frames = {(w, k): wave_refs(w, k) for (w, k, *_), _ in jobs}
    F = feature_cache({p for (*_, png), _ in jobs for p in [png]} | {r for refs, *_ in frames.values() for r in refs}
                      | {p for b in P for p, *_ in P[b]})
    v1 = lambda a, b: fd.style_distance(a, b, E_SCALE)
    v2 = lambda a, b: fd.style_distance(a, b, fd.SCALE_V2, version=2)
    spans = {}
    rows = []
    for (w, k, lab, png), pub in sorted(jobs):
        refs_p, bank, _ = frames[w, k]
        refs = [F[r] for r in refs_p if F.get(r)]
        row = {"wave": w, "key": k, "label": lab, "png": png, "published": pub}
        for name, d in (("v1", v1), ("v2", v2)):
            if (w, k, name) not in spans:
                spans[w, k, name] = span(refs, fv.floor_set(P, F, bank), d)
            row[name] = round(pct(F[png], refs, spans[w, k, name], d), 1) if F.get(png) else None
        rows.append(row)
    (OUT / "recompute.json").write_text(json.dumps({"rows": rows, "spans": {"|".join(k): v for k, v in spans.items()}},
                                                   indent=1))
    for r in rows:
        print(f"{r['wave']} {r['key']:10} {r['label']:6} pub {r['published']!s:>6} v1 {r['v1']!s:>6} v2 {r['v2']!s:>6}")


def flips():
    """The headline numbers of each wave from recompute.json, v1 (as recomputed) beside v2."""
    import wave2_g_pipeline as g
    import wave4_q_teardown as q
    import wave4_t_generator as t
    rows = json.loads((OUT / "recompute.json").read_text())["rows"]
    at = lambda w, k, lab, v: next((r[v] for r in rows if (r["wave"], r["key"], r["label"]) == (w, k, lab)), None)
    out = {}
    for v in ("v1", "v2"):
        o = out[v] = {}
        # G: ranking (style % / 100 + compose score) on the two-survivor football fields, medians
        for key in ("CV-FF", "MO-FF", "LE-DCF"):
            r = json.loads((WAVES["G"] / key / "result.json").read_text())
            ranked = sorted(((at("G", key, f"v{i}", v) / 100 + x["compose_score"], f"v{i}", x["family"])
                             for i, x in enumerate(r["variants"], 1)), reverse=True)
            o[f"G {key} rank"] = [(lab, fam, round(k, 3)) for k, lab, fam in ranked]
        o["G LE-DCF v1 vs real"] = (at("G", "LE-DCF", "v1", v), at("G", "LE-DCF", "real", v))
        o["G variants median"] = median(r[v] for r in rows if r["wave"] == "G" and r["label"] != "real")
        o["G real median"] = median(r[v] for r in rows if r["wave"] == "G" and r["label"] == "real")
        o["L variants median"] = median(r[v] for r in rows if r["wave"] == "L" and r["label"] != "real")
        o["L real median"] = median(r[v] for r in rows if r["wave"] == "L" and r["label"] == "real")
        o["L LE-FF"] = at("L", "LE-FF", "v1", v)
        both = [k for k in q.PAGES if at("Q", k, "before", v) is not None and at("Q", k, "after", v) is not None]
        for name, keys in (("13", both), ("test", [k for k in both if k in q.TEST])):
            o[f"Q {name} before/after/real median"] = (len(keys), *(round(median(at("Q", k, m, v) for k in keys), 1)
                                                                  for m in ("before", "after", "real")))
        o["Q CV-COMPS real/before/after"] = [at("Q", "CV-COMPS", m, v) for m in ("real", "before", "after")]
        o["Q CV-PREC real/before/after"] = [at("Q", "CV-PREC", m, v) for m in ("real", "before", "after")]
        o["Q pages after > before"] = sum(at("Q", k, "after", v) > at("Q", k, "before", v) for k in both)
        o["Q pages after < before"] = sum(at("Q", k, "after", v) < at("Q", k, "before", v) for k in both)
        st = {}
        for arm in "abc":
            for key in t.KEYS:
                r, _, _ = t.final(arm, key)
                st[arm, key] = None if r is None else (at("T", key, arm, v) if r["valid"] and r["variants"] else 0)
        for arm in "abc":
            o[f"T {arm} valid-only median"] = median(x for k in t.KEYS if (x := st[arm, k]))
        for arm in "bc":
            keys = [k for k in t.KEYS if st["a", k] is not None and st[arm, k] is not None]
            o[f"T {arm}-a style boot"] = (len(keys), t.boot([st[arm, k] - st["a", k] for k in keys]))
        o["T critic a->c"] = {k: (at("T", k, "a", v), at("T", k, "c", v)) for k in ("LE-FF", "LE-PREC", "MQ-PREC", "EV-COMPS")}
        o["T 4-task b vs a"] = {k: (at("T", k, "a", v), at("T", k, "b", v)) for k in ("LE-PREC", "KR-PREC2", "LE-FF", "MQ-SUM")}
        o["N before->after"] = {k: (at("N", k, "before", v), at("N", k, "after", v)) for k in ("CITI14", "CV-FF", "MQ-FF", "KR-PREC")}
    (OUT / "flips.json").write_text(json.dumps(out, indent=1))
    for k in out["v1"]:
        print(f"{k}\n   v1 {out['v1'][k]}\n   v2 {out['v2'][k]}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "faces":
        faces()
    elif cmd == "validate":  # the registered test run: frozen v1 and v2, test controls and pairs, AUC on the full pool
        which = tuple(sys.argv[2].split(","))
        data = load(which)
        E_SCALE = json.loads((ROOT / "firm-memory-fidelity/validation.json").read_text())["scale"]
        out = {}
        for name, dist in (("v1", lambda a, b: fd.style_distance(a, b, E_SCALE)),
                           ("v2", lambda a, b: fd.style_distance(a, b, fd.SCALE_V2, version=2))):
            print(name)
            r = evaluate(None, which, data, dist=dist, auc_on=("dev", "test"), quiet=True)
            r["summary"] = summarise(r)
            out[name] = r
        (OUT / f"validate-{'-'.join(which)}.json").write_text(json.dumps(out, indent=1, default=str))
        verdict(out)
    elif cmd == "recompute":
        recompute()
    elif cmd == "flips":
        flips()
    elif cmd == "explore":  # dev only: v1 and the design candidates
        data = load(("dev",))
        E_SCALE = json.loads((ROOT / "firm-memory-fidelity/validation.json").read_text())["scale"]
        print("v1, E's frozen scale")
        evaluate(fd.STYLE_KEYS, ("dev",), data, S=E_SCALE)
        for keys in json.loads(sys.argv[2]) if len(sys.argv) > 2 else []:
            print(keys)
            evaluate(keys, ("dev",), data)
