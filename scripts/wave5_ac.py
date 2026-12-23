"""Wave 5 AC: how completely does style_extract.extract_pptx recover a house-style profile from native .pptx?
Protocol: docs/research/protocols/AC-native.md. No model calls.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave5_ac.py CMD [--out DIR]

CMD:
  decks     render the extraction and held-out decks for every profile (per-slide fit check)
  ablate    exercised fields: perturb each leaf of each profile, re-render, keep the ones that change the package
  measure   extract_pptx on every extraction deck; per-field recovery against the source profile
  heldout   generate the held-out random profiles (after the extractor freeze) and measure them
  e2e       re-render the held-out content with renderable(recovered) and compare slide XML / pixels
"""
import copy
import hashlib
import json
import random
import sys
import zipfile
from pathlib import Path

from firm_memory import compose
from firm_memory import render_pptx as rp
from firm_memory import style_extract as se

ROOT = Path(__file__).resolve().parents[1]
RUN = Path(str(Path(__file__).resolve().parents[2]) + "/Firm_Memory_Verdalyze/corpus/bench/runs/"
           "claude-sonnet-5-5-xbank-v3b-native-20261222081803")
AUTO = Path(str(Path(__file__).resolve().parents[2]) + "/firm-memory-style-extract")
OUT = Path(str(Path(__file__).resolve().parents[2]) + "/firm-memory-wave5-ac")
SIZE = (1600, 900)
DECK = {"company": "Northwind Holdings", "firm": "Kestrel Lane Advisory", "date": "December 2026",
        "status": "Preliminary draft"}
SKIP = {"confidence", "measured_from", "font_observed", "slug", "schema", "from_base"}

# A financial summary written for this wave: ratio rows, negatives in both conventions, $ on every row, a subtotal
# and a highlight, so the wave 4 Z table fields and numbers.* have something to act on.
SUMMARY = {"layout": "tables", "title": "Northwind Holdings: summary financials",
           "subtitle": "$ in millions, fiscal years ending December",
           "panels": [{"kind": "table", "title": "Summary financials",
                       "columns": ["$ in millions", "FY2023A", "FY2024A", "FY2025E", "FY2026E"],
                       "rows": [{"cells": ["Revenue", "$1,204.5", "$1,310.2", "$1,402.8", "$1,511.0"]},
                                {"cells": ["% Growth", "4.1%", "8.8%", "7.1%", "7.7%"]},
                                {"cells": ["Gross profit", "$512.3", "$566.0", "$611.9", "$664.8"]},
                                {"cells": ["% Margin", "42.5%", "43.2%", "43.6%", "44.0%"]},
                                {"cells": ["Restructuring", "-$12.4", "-$8.1", "($3.0)", "$0.0"]},
                                {"cells": ["EBITDA", "$198.7", "$221.4", "$240.6", "$262.3"], "style": "subtotal"},
                                {"cells": ["% Margin", "16.5%", "16.9%", "17.2%", "17.4%"]},
                                {"cells": ["Net income", "$88.0", "-$4.2", "$101.5", "$112.9"]},
                                {"cells": ["Implied EV / EBITDA", "9.1x", "8.2x", "7.5x", "6.9x"], "style": "highlight"}]}],
           "footnotes": ["Fiscal 2025 and 2026 are management projections.", "EBITDA excludes stock-based compensation."],
           "source": "Company filings, management projections."}


BRIDGE = {"layout": "tables", "title": "Northwind Holdings: implied equity value",
          "subtitle": "$ in millions, at the midpoint of the DCF range",
          "panels": [{"kind": "labelled", "title": "Enterprise value to equity value",
                      "rows": [{"cells": ["Enterprise value", "1,850.0"]}, {"cells": ["Less: total debt", "420.0"]},
                               {"cells": ["Plus: cash and equivalents", "135.5"]},
                               {"cells": ["Less: non-controlling interests", "22.1"]},
                               {"cells": ["Implied equity value", "1,543.4"]}]},
                     {"kind": "table", "title": "Per share", "columns": ["", "Value"],
                      "rows": [{"cells": ["Diluted shares (mm)", "112.4"]},
                               {"cells": ["Implied value per share", "$13.73"], "style": "highlight"}]}],
          "footnotes": ["Debt and cash as of 30 September 2026."], "source": "Company filings."}


def content():
    """(name, slide) for the whole content set, in a fixed order: the bench pages, one redraw per wide form
    (first table page that yields it), and the summary page."""
    out = [(f.name.split(".")[0], json.loads(f.read_text())["slides"][0]) for f in sorted(RUN.glob("*.spec.json"))]
    out += [("summary", SUMMARY), ("bridge", BRIDGE)]
    seen = set()
    for name, sl in list(out):
        for tag, red in compose.redrawn(sl, wide=True):
            t = tag.split("+")[0].replace("-side", " side")
            if t in seen or "+" in tag:
                continue
            seen.add(t)
            out.append((f"{name}~{t.replace(' ', '_')}", red))
    return out


def split(items):
    """Extraction deck: positions 0, 1 of every 3; held-out: position 2. The summary page is in both."""
    ext = [x for i, x in enumerate(items) if i % 3 != 2 or x[0] == "summary"]
    held = [x for i, x in enumerate(items) if i % 3 == 2 and x[0] != "summary" or x[0] == "summary"]
    return ext, held


Z_A = {"table": {"band_fill": "F2F2F2", "subtotal_bold": False, "ratio_italic": False, "indent": 0.02,
                 "max_width": 0.8, "header_rule": None},
       "numbers": {"negative": "parens", "dollar": "first_total"}}
Z_B = {"table": {"band_fill": "EAF1FB", "subtotal_bold": True, "ratio_italic": True, "indent": 0.012,
                 "header_rule": ["1F1F1F", 1.5], "row_rule": ["BFBFBF", 0.5]},
       "numbers": {"negative": "minus"}}


def _merge(base, extra):
    out = copy.deepcopy(base)
    for k, v in extra.items():
        out[k] = {**(out.get(k) or {}), **v} if isinstance(v, dict) else v
    return out


def profiles(held=False):
    """{name: profile} for the development set (bundled, auto, Z variants), or the held-out random set."""
    if held:
        return {p.stem: json.loads(p.read_text()) for p in sorted((OUT / "heldout-profiles").glob("*.json"))}
    out = {p.stem: json.loads(p.read_text()) for p in sorted(se.STYLES.glob("*.json"))}
    out.update({p.stem: json.loads(p.read_text()) for p in sorted(AUTO.glob("auto-*.json"))})
    out["goldman-sachs+zA"] = _merge(out["goldman-sachs"], Z_A)
    out["morgan-stanley+zB"] = _merge(out["morgan-stanley"], Z_B)
    return out


def leaves(d, p=""):
    """(path, value) for every leaf the renderer may read; list items are leaves of their own (rules.0.y,
    families.1.0, table.header_rule.1)."""
    if isinstance(d, dict):
        for k, v in d.items():
            if k in SKIP:
                continue
            yield from leaves(v, f"{p}.{k}" if p else k)
    elif isinstance(d, list) and d and (all(isinstance(v, (dict, list)) for v in d) or len(d) == 2):
        for i, v in enumerate(d):
            yield from leaves(v, f"{p}.{i}")
    else:
        yield p, d


def get(d, path):
    for k in path.split("."):
        if isinstance(d, list):
            k = int(k)
            if k >= len(d):
                return None
            d = d[k]
        elif isinstance(d, dict):
            if k not in d:
                return None
            d = d[k]
        else:
            return None
    return d


def put(d, path, v):
    ks = path.split(".")
    for k in ks[:-1]:
        d = d[int(k)] if isinstance(d, list) else d[k]
    k = ks[-1]
    if isinstance(d, list):
        d[int(k)] = v
    else:
        d[k] = v


def perturb(path, v):
    """A different value of the same kind."""
    if isinstance(v, bool):
        return not v
    if isinstance(v, (int, float)):
        return round(v * 1.15 + (0.01 if abs(v) < 0.2 else 0.5), 4)
    if isinstance(v, str) and len(v) == 6 and all(c in "0123456789abcdefABCDEF" for c in v):
        return "7F1F9F" if v.upper() != "7F1F9F" else "1F9F7F"
    if v is None:
        return ["7F1F9F", 0.5] if path.endswith("rule") else "7F1F9F" if "fill" in path or "color" in path else 0.03
    if isinstance(v, str):
        return {"as-is": "upper", "upper": "as-is", "sentence": "upper", "left": "center", "center": "left",
                "right": "left", "none": "firm", "firm": "none", "dash": "solid", "solid": "dash", "parens": "minus",
                "minus": "parens", "first_total": "all", "all": "first_total", "Arial": "Times New Roman",
                "Times New Roman": "Arial"}.get(v, "Arial" if "font" in path else v + "x")
    if isinstance(v, list):
        return v[:-1] if v else [{"y": 0.15, "x0": 0.05, "x1": 0.95, "color": "7F1F9F", "pt": 1.0}]
    return v


def _pkg(path):
    """Hash of every XML part except docProps (core.xml carries a timestamp)."""
    z = zipfile.ZipFile(path)
    h = hashlib.sha1()
    for n in sorted(z.namelist()):
        if n.startswith("docProps/"):
            continue
        h.update(n.encode())
        h.update(z.read(n))
    return h.hexdigest()


def render_deck(slides, prof, out):
    rp.render({"spec": 2, "deck": DECK, "slides": slides}, out, SIZE, style=prof)


def fitting(items, prof, td):
    """The items whose page renders under `prof` (a page that does not fit is dropped, as the protocol says)."""
    ok = []
    for name, sl in items:
        try:
            render_deck([sl], prof, td / "one.pptx")
            ok.append((name, sl))
        except (ValueError, KeyError):  # KeyError: a chart panel in the stacked fallback (a renderer gap, logged)
            pass
    return ok


def decks(out=OUT, held=False):
    items = content()
    ext, hold = split(items)
    tag = "heldout" if held else "dev"
    log = {}
    for name, prof in profiles(held).items():
        d = out / tag / name
        d.mkdir(parents=True, exist_ok=True)
        e, h = fitting(ext, prof, d), fitting(hold, prof, d)
        render_deck([s for _, s in e], prof, d / "extract.pptx")
        render_deck([s for _, s in h], prof, d / "held.pptx")
        (d / "profile.json").write_text(json.dumps(prof, indent=1))
        (d / "pages.json").write_text(json.dumps({"extract": [n for n, _ in e], "held": [n for n, _ in h]}, indent=1))
        log[name] = {"extract": f"{len(e)}/{len(ext)}", "held": f"{len(h)}/{len(hold)}"}
        print(name, log[name], flush=True)
    (out / tag / "decks.json").write_text(json.dumps(log, indent=1))


def _pages(d):
    names = json.loads((d / "pages.json").read_text())
    by = dict(content())
    return {k: [by[n] for n in v] for k, v in names.items()}


def ablate(out=OUT, held=False):
    """Exercised leaves per profile: perturbing the leaf changes the extraction deck (or makes a page not fit)."""
    tag = "heldout" if held else "dev"
    res = {}
    for d in sorted(p for p in (out / tag).iterdir() if p.is_dir()):
        prof = json.loads((d / "profile.json").read_text())
        slides = _pages(d)["extract"]
        base = _pkg(d / "extract.pptx")
        ex, idle = [], []
        for path, v in leaves(prof):
            q = copy.deepcopy(prof)
            put(q, path, perturb(path, v))
            try:
                render_deck(slides, q, d / "ablate.pptx")
                changed = _pkg(d / "ablate.pptx") != base
            except (ValueError, KeyError, TypeError, IndexError):
                changed = True
            (ex if changed else idle).append(path)
        res[d.name] = {"exercised": ex, "idle": idle}
        print(d.name, len(ex), "exercised,", len(idle), "idle", flush=True)
    (out / tag / "ablation.json").write_text(json.dumps(res, indent=1))


# ---------- comparison (registered with docs/research/protocols/AC-native.md) ----------

HPT = rp.W * SIZE[1] / SIZE[0] / rp.PT                      # page height in points (540 at 16:9)
RATIO = ("row_pitch", "bar_height", "justify", "air", "max_stretch", "max_width", "width_scale")
NULL_MEANS_NONE = {"table.header_rule", "table.row_rule", "table.last_rule", "table.highlight_rule", "table.key_fill"}


def _is_hex(v):
    return isinstance(v, str) and len(v) == 6 and all(c in "0123456789abcdefABCDEF" for c in v)


def judge(path, want, got, absent=False):
    """exact | tol | miss | absent for one exercised leaf. Units: page fractions (|d| <= 0.002), type sizes in em of
    page height (same half point as rendered = exact, within 0.5 pt = tol), line weights in pt (0.1), ratios (5%)."""
    last = path.split(".")[-1]
    if want is None:
        if got is None and (not absent or path not in NULL_MEANS_NONE):
            return "exact"
        return "absent" if absent else "miss"
    if absent or got is None:
        return "absent"
    if isinstance(want, bool) or isinstance(got, bool):
        return "exact" if want is got else "miss"
    if _is_hex(want):
        if not _is_hex(got):
            return "miss"
        if want.upper() == got.upper():
            return "exact"
        return "tol" if se.cdist(want, got) <= 0.02 else "miss"
    if isinstance(want, str) or isinstance(want, list):
        return "exact" if want == got else "miss"
    if not isinstance(got, (int, float)):
        return "miss"
    if isinstance(want, int) and last in ("columns", "max_lines"):
        return "exact" if want == got else "miss"
    if last in ("size", "row_size") :
        q = lambda v: round(v * HPT * 2) / 2
        return "exact" if q(want) == q(got) else "tol" if abs(want - got) * HPT <= 0.5 else "miss"
    if last == "pt" or path.split(".")[-2:-1] in (["header_rule"], ["row_rule"], ["last_rule"], ["highlight_rule"],
                                                    ["rule"]) and last == "1":
        return "exact" if abs(want - got) < 1e-6 else "tol" if abs(want - got) <= 0.1 else "miss"
    if last in RATIO:
        return "exact" if abs(want - got) < 1e-6 else "tol" if abs(want - got) <= 0.05 * abs(want) else "miss"
    return "exact" if abs(want - got) < 1e-4 else "tol" if abs(want - got) <= 0.002 else "miss"


def _has(d, path):
    for k in path.split("."):
        if isinstance(d, list):
            if not k.isdigit() or int(k) >= len(d):
                return False
            d = d[int(k)]
        elif isinstance(d, dict) and k in d:
            d = d[k]
        else:
            return False
    return True


def compare(prof, rec, exercised):
    """{path: (want, got, verdict)} over the exercised leaves of `prof`."""
    out = {}
    for path in exercised:
        want, has = get(prof, path), _has(rec, path)
        got = get(rec, path) if has else None
        out[path] = (want, got, judge(path, want, got, absent=not has))
    return out


def heldout_profiles(out=OUT, seed=20261223, n=3):
    """Random profiles for the confirmatory run: a dev profile's structure with every exercisable value redrawn
    (positions +-0.01, sizes and ratios +-15%, colours random, booleans flipped with p 0.3, Z fields sampled).
    Run only after the extractor freeze."""
    rnd = random.Random(seed)
    dev = profiles()
    d = out / "heldout-profiles"
    d.mkdir(parents=True, exist_ok=True)
    for i in range(n):
        base = copy.deepcopy(dev[rnd.choice(["citi", "goldman-sachs", "jp-morgan", "morgan-stanley"])])
        for path, v in list(leaves(base)):
            if isinstance(v, bool):
                put(base, path, (not v) if rnd.random() < 0.3 else v)
            elif _is_hex(v):
                put(base, path, "%02X%02X%02X" % tuple(rnd.randrange(0, 256) for _ in range(3)))
            elif isinstance(v, float):
                last = path.split(".")[-1]
                if last in ("size", "row_size") or last in RATIO or last == "pt":
                    put(base, path, round(v * rnd.uniform(0.85, 1.15), 4))
                elif 0 < v < 1:
                    put(base, path, round(min(max(v + rnd.uniform(-0.01, 0.01), 0.0), 1.0), 4))
        z = {"table": {"band_fill": rnd.choice([None, "F2F2F2", "EEF3F8"]), "subtotal_bold": rnd.random() < 0.5,
                       "ratio_italic": rnd.random() < 0.5, "indent": rnd.choice([0, 0.01, 0.02]),
                       "max_width": rnd.choice([None, 0.75, 0.9])},
             "numbers": {"negative": rnd.choice([None, "parens", "minus"]),
                         "dollar": rnd.choice([None, "first_total"])}}
        z = {k: {kk: vv for kk, vv in v.items() if vv is not None} for k, v in z.items()}
        base = _merge(base, z)
        base["slug"] = f"random-{i + 1}"
        (d / f"random-{i + 1}.json").write_text(json.dumps(base, indent=1))


def measure(out=OUT, held=False, label="current"):
    tag = "heldout" if held else "dev"
    abl = json.loads((out / tag / "ablation.json").read_text())
    res, tot = {}, {"exact": 0, "tol": 0, "miss": 0, "absent": 0}
    for name, a in abl.items():
        d = out / tag / name
        prof = json.loads((d / "profile.json").read_text())
        rec = se.extract_pptx(d / "extract.pptx")
        (d / f"recovered-{label}.json").write_text(json.dumps(rec, indent=1))
        cmp_ = compare(prof, rec, a["exercised"])
        res[name] = {k: list(v) for k, v in cmp_.items()}
        c = {v: sum(1 for x in cmp_.values() if x[2] == v) for v in tot}
        for k in tot:
            tot[k] += c[k]
        n = sum(c.values())
        print(f"{name:22s} {(c['exact'] + c['tol']) / n:.3f}  {c}", flush=True)
    n = sum(tot.values())
    print(f"{'POOLED':22s} {(tot['exact'] + tot['tol']) / n:.3f}  {tot}")
    (out / tag / f"measure-{label}.json").write_text(json.dumps({"pooled": tot, "fields": res}, indent=1))


def misses(out=OUT, held=False, label="current"):
    """Failures by field path across profiles."""
    tag = "heldout" if held else "dev"
    res = json.loads((out / tag / f"measure-{label}.json").read_text())["fields"]
    by = {}
    for name, f in res.items():
        for path, (want, got, v) in f.items():
            if v in ("miss", "absent"):
                key = ".".join("N" if k.isdigit() else k for k in path.split("."))
                by.setdefault(key, []).append((name, want, got, v))
    for k in sorted(by, key=lambda k: -len(by[k])):
        print(len(by[k]), k, by[k][:2])


def e2e(out=OUT, held=False, label="current"):
    """Held-out pages re-rendered with renderable(recovered) against the source profile: identical slide XML, and
    pages the recovered profile cannot draw."""
    tag = "heldout" if held else "dev"
    res = {}
    for d in sorted(p for p in (out / tag).iterdir() if p.is_dir()):
        prof = json.loads((d / "profile.json").read_text())
        rec = se.renderable(json.loads((d / f"recovered-{label}.json").read_text()), base="neutral")
        same = fail = 0
        pages = _pages(d)["held"]
        for sl in pages:
            render_deck([sl], prof, d / "a.pptx")
            try:
                render_deck([sl], rec, d / "b.pptx")
            except (ValueError, KeyError, TypeError):
                fail += 1
                continue
            a, b = (zipfile.ZipFile(d / f).read("ppt/slides/slide1.xml") for f in ("a.pptx", "b.pptx"))
            same += a == b
        res[d.name] = {"pages": len(pages), "identical": same, "recovered_fails": fail}
        print(d.name, res[d.name], flush=True)
    (out / tag / f"e2e-{label}.json").write_text(json.dumps(res, indent=1))


NATIVE = Path(str(Path(__file__).resolve().parents[2]) + "/firm-memory-native-decks")


def _png(path, w, h, px):
    """Write an RGB pixel list (rows of bytes) as a PNG with zlib only."""
    import struct
    import zlib
    raw = b"".join(b"\x00" + bytes(r) for r in px)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def sketch(els, cx, cy, path, W=1200):
    """A geometry sketch of one parsed slide: fills, lines, and each text line as a bar of its run colour and cap
    height (no glyphs). For looking at layout and colour of an untrusted deck without opening it in an app."""
    H = round(W * cy / cx)
    px = [bytearray(b"\xff" * (3 * W)) for _ in range(H)]
    rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) if h else (0, 0, 0)

    def rect(x0, y0, x1, y1, c):
        x0, x1 = max(0, int(x0 * W / cx)), min(W, max(int(x0 * W / cx) + 1, int(x1 * W / cx)))
        y0, y1 = max(0, int(y0 * H / cy)), min(H, max(int(y0 * H / cy) + 1, int(y1 * H / cy)))
        for y in range(y0, y1):
            px[y][3 * x0:3 * x1] = bytes(c) * (x1 - x0)
    for e in els:
        if e["kind"] == "sp" and e["fill"]:
            rect(e["x"], e["y"], e["x"] + e["w"], e["y"] + e["h"], rgb(e["fill"]))
        if e["kind"] == "tbl":
            y = e["y"]
            for r in e["rows"]:
                x = e["x"]
                for c, cw in zip(r["cells"], e["cols"]):
                    if c["fill"]:
                        rect(x, y, x + cw, y + r["h"], rgb(c["fill"]))
                    if c["B"][0]:
                        rect(x, y + r["h"], x + cw, y + r["h"] + c["B"][1] * 12700, rgb(c["B"][0]))
                    t = se._cell_text(c)
                    ru = next((q for p in c["paras"] for q in p["runs"] if q["t"].strip()), None)
                    if t and ru and ru["sz"]:
                        tw = min(cw - 91440, len(t) * ru["sz"] * 0.5 * 12700)
                        rect(x + 45720, y + r["h"] / 2 - ru["sz"] * 0.35 * 12700, x + 45720 + tw,
                             y + r["h"] / 2 + ru["sz"] * 0.35 * 12700, rgb(ru["color"] or "000000"))
                    x += cw
                y += r["h"]
    for e in els:
        if e["kind"] == "ln":
            rect(e["x1"], e["y1"], max(e["x2"], e["x1"] + 12700), max(e["y2"], e["y1"] + e["pt"] * 12700), rgb(e["color"]))
        if e["kind"] == "sp":
            y = e["y"] + (e["tIns"] if e["anchor"] == "t" else 0)
            for p in e["paras"]:
                ru = next((q for q in p["runs"] if q["t"].strip()), None)
                sz = (ru or {}).get("sz") or 18
                if ru:
                    tw = min(e["w"], len(p["text"]) * sz * 0.5 * 12700)
                    x0 = e["x"] + (e["w"] - tw if p["algn"] == "r" else (e["w"] - tw) / 2 if p["algn"] == "ctr" else e["lIns"])
                    rect(x0, y + 0.2 * sz * 12700, x0 + tw, y + 0.9 * sz * 12700, rgb(ru["color"] or "000000"))
                y += sz * 1.2 * 12700
    _png(path, W, H, px)


def native(out=OUT):
    """Part 2: each external deck's recovered profile, a sketch of its densest slide, its thumbnail, and one new
    page drawn in the recovered style for Kestrel Lane Advisory."""
    d = out / "native"
    d.mkdir(parents=True, exist_ok=True)
    summary = {}
    for f in sorted(NATIVE.glob("*/*.pptx")):
        slug = f.parent.name
        prof = se.extract_pptx(f)
        (d / f"{slug}-profile.json").write_text(json.dumps(prof, indent=1))
        deck = se._read_pptx(f)
        i = max(range(len(deck["slides"])), key=lambda k: sum(1 for e in deck["slides"][k] if e["kind"] in ("sp", "tbl", "ln")))
        sketch(deck["slides"][i], deck["cx"], deck["cy"], d / f"{slug}-source-sketch-s{i + 1}.png")
        z = zipfile.ZipFile(f)
        if "docProps/thumbnail.jpeg" in z.namelist():
            (d / f"{slug}-thumbnail.jpeg").write_bytes(z.read("docProps/thumbnail.jpeg"))
        # the neutral base puts its notes (bottom 0.96) over its own page number (0.95): end them above it
        base = copy.deepcopy(se.NEUTRAL)
        base["notes"]["bottom"] = min(0.935, ((prof.get("footer") or {}).get("y") or 1) - 0.01)
        rec = se.renderable(prof, base=base)
        got = None
        for name, sl in (("summary", SUMMARY), ("bridge", BRIDGE)):
            try:
                render_deck([sl], rec, d / f"{slug}-kestrel.pptx")
                got = name
                break
            except (ValueError, KeyError, TypeError) as e:
                summary.setdefault(slug, {})[f"fail_{name}"] = str(e)[:120]
        if got:
            rp.to_png(d / f"{slug}-kestrel.pptx", d)
            sketch(se._read_pptx(d / f"{slug}-kestrel.pptx")["slides"][0], deck["cx"], deck["cy"],
                   d / f"{slug}-kestrel-sketch.png")
        fields = [k for k, _ in leaves({k: v for k, v in prof.items() if k not in ("font_observed",)}) if k]
        summary.setdefault(slug, {}).update({"slides": len(deck["slides"]), "sketched_slide": i + 1,
                                             "leaves": len(fields), "rendered": got,
                                             "sections": sorted(k for k, v in prof.items() if v and k not in SKIP)})
        print(slug, summary[slug], flush=True)
    (d / "summary.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1]
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else OUT
    held = "--held" in sys.argv
    label = sys.argv[sys.argv.index("--label") + 1] if "--label" in sys.argv else "current"
    {"decks": lambda: decks(out, held), "ablate": lambda: ablate(out, held),
     "measure": lambda: measure(out, held, label), "misses": lambda: misses(out, held, label),
     "genheld": lambda: heldout_profiles(out), "e2e": lambda: e2e(out, held, label),
     "native": lambda: native(out)}[cmd]()
