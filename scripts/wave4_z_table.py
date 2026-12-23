"""Wave 4 Z: per-filing table micro-style (docs/research/protocols/Z-table-style.md).

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
      uv run python scripts/wave4_z_table.py dev            # development pages only
    ... agree                                               # attribute agreement on the 20 evaluation pages
    ... render before|after [KEY ...]                       # wave 4 Q's 20 pages, Q's after arm +- extracted fields
    ... compare                                             # layout distance before/after
    ... sheet [KEY ...]                                     # real | before | after
"""
import copy
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median

from firm_memory import style_extract as se

CORPUS = Path(str(Path(__file__).resolve().parents[2]) + "/Firm_Memory_Verdalyze/corpus")
OUT = Path(str(Path(__file__).resolve().parents[2]) + "/firm-memory-wave4-z")
QOUT = Path(str(Path(__file__).resolve().parents[2]) + "/firm-memory-wave4-q")
LABELS = json.loads((Path(__file__).parent / "wave4_z_labels.json").read_text())
EXTRA = {
    "HL": "0001104659-26-120740/tm2628180d1_ex99-cii/tm2628180d1_ex99-ciiimg011",
    "CIBC": "0001213900-26-123393/ea031294901ex99-civ/ea031294901_ex99-c6img38",
    "BARC": "0001213900-26-114469/ea030984401ex99-c2/ea030984401_ex99-c2img13",
    "PJT": "0001193125-26-067535/d95008dex99cii/g95008ex99_c2p27g1",
    "LE": "0001104659-26-134396/tm2630555d2_ex16-cxxi/tm2630555d2_ex16-cxxiimg020",
    "JEF": "0001213900-26-123393/ea031294901ex99-cviii/ea031294901_ex99-c10img5",
}
DEV = ["0001104659-26-134396/tm2630555d2_ex16-cxix", "0001104659-26-120740/tm2628180d1_ex99-cvii",
       "0001104659-25-125664/tm2534188d1_ex99-cii", "0001193125-25-230454/d10665dex99c1",
       "0001213900-26-123393/ea031294901ex99-cvii", "0001193125-26-377697/d75849dex99cviii"]


def meta(jpg):
    try:
        d = json.loads(Path(jpg).with_suffix(".json").read_text())
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def is_table(jpg):
    return "table" in str(meta(jpg).get("chart_types", "")).lower()


def norm_bank(b):
    return "".join(c for c in (b or "").lower() if c.isalpha())[:6]


def page_of(key):
    if key in EXTRA:
        return CORPUS / "edgar" / (EXTRA[key] + ".jpg")
    import wave4_q_teardown as q
    return q.real(key)


def fit_pages(target, n=6):
    """Up to n other table pages of the target's book, evenly spaced; other books of the accession and bank if
    fewer than 3. Never the target."""
    target = Path(target)
    own = sorted(p for p in target.parent.glob("*.jpg") if p != target and is_table(p))
    pool = own
    if len(own) < 3:
        bank = norm_bank(meta(target).get("bank"))
        pool = sorted(p for p in target.parent.parent.glob("*/*.jpg")
                      if p != target and is_table(p) and norm_bank(meta(p).get("bank")) == bank)
    return pool[::max(1, len(pool) // n)][:n]


def measured(jpg):
    """measure_table of one page, cached beside the outputs."""
    jpg = Path(jpg)
    cache = OUT / "measures" / (jpg.parent.name + "__" + jpg.stem + ".json")
    if cache.exists():
        return json.loads(cache.read_text())
    m = se.measure_table(jpg)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(m))
    return m


def profile_for(target):
    fits = fit_pages(target)
    ms = [measured(p) for p in fits]
    return se.extract_table(ms, [meta(p).get("text") or "" for p in fits]), fits


KEYS = ["header_fill", "header_rule", "rows", "body_fill", "bold_rows", "italic_rows", "indent", "full_width"]
yn = lambda v: "yes" if v else "no"


def as_labels(lab):
    """Extractor labels in the hand-label vocabulary (A1..A8, N1, N2)."""
    out = [lab.get("header_fill"), lab.get("header_rule"), lab.get("rows")]
    out += [None if lab.get(k) is None else yn(lab[k]) for k in KEYS[3:]]
    out += [lab.get("negative"), lab.get("dollar")]
    return out


def dev():
    for d in DEV:
        pages = sorted(p for p in (CORPUS / "edgar" / d).glob("*.jpg") if is_table(p))
        pages = pages[::max(1, len(pages) // 6)][:6]
        with ProcessPoolExecutor(6) as ex:
            ms = list(ex.map(measured, pages))
        for p, m in zip(pages, ms):
            if not m.get("tables"):
                print(p.stem, "no table")
                continue
            mn = m["main"]
            print(p.stem, m["tables"], as_labels({**m}), "w", m["width"], "eff", mn["header_rule_eff"],
                  "fillc", mn["header_fill_color"], mn["body_fill_color"])
        prof = se.extract_table(ms, [meta(p).get("text") or "" for p in pages])
        print("PROFILE", d, json.dumps(prof["table"]), prof["numbers"], prof["confidence"], "\n")


def agree():
    """Protocol Z measure 1: filing-profile prediction (fit pages only) and the per-page detector against the
    hand labels; pooled and per attribute, with the majority-label baseline."""
    cols = LABELS["cols"]
    rows = {}
    for key, hand in LABELS["pages"].items():
        tgt = page_of(key)
        prof, fits = profile_for(tgt)
        own = measured(tgt)
        det = as_labels({**own, **se.number_format([meta(tgt).get("text") or ""])}) if own.get("tables") else [None] * 10
        rows[key] = {"hand": hand, "pred": as_labels(prof["labels"]), "det": det, "fits": [str(p) for p in fits],
                     "table": prof["table"], "numbers": prof["numbers"], "confidence": prof["confidence"]}
        print(f"{key:10}", " ".join(f"{h[:5]:>5}/{p or '-':<5}"[:12] for h, p in zip(hand, rows[key]["pred"])), flush=True)
    (OUT / "agree.json").write_text(json.dumps(rows, indent=1))
    res = {}
    for arm in ("pred", "det"):
        per, hit, tot = {}, 0, 0
        for j, c in enumerate(cols):
            cells = [(r["hand"][j], r[arm][j]) for r in rows.values() if r["hand"][j] != "?"]
            ok = sum(h == p for h, p in cells)
            per[c] = (ok, len(cells))
            hit, tot = hit + ok, tot + len(cells)
        res[arm] = {"pooled": round(hit / tot, 3), "n": tot, "per": {c: f"{a}/{b} ({a / b:.2f})" for c, (a, b) in per.items()}}
    base_hit = base_tot = 0
    for j, c in enumerate(cols):
        hs = [r["hand"][j] for r in rows.values() if r["hand"][j] != "?"]
        maj = max(set(hs), key=hs.count)
        base_hit, base_tot = base_hit + hs.count(maj), base_tot + len(hs)
        res.setdefault("majority", {})[c] = f"{maj} {hs.count(maj)}/{len(hs)}"
    res["baseline_pooled"] = round(base_hit / base_tot, 3)
    (OUT / "agree-summary.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


# --- measure 2: before/after on wave 4 Q's 20 pages -------------------------------------------------------------
def q_mod():
    import wave4_q_teardown as q
    q.OUT = OUT   # Q's functions read and write under OUT/<key>; spec, real page and auto profile are copied from Q
    return q


def setup(key):
    import shutil
    d = OUT / key
    d.mkdir(parents=True, exist_ok=True)
    for f in ("spec.json", "real.jpg", "profile.json", "refs.features.json"):
        if (QOUT / key / f).exists() and not (d / f).exists():
            shutil.copy(QOUT / key / f, d / f)


def with_table(prof, ext, only=None):
    """The profile with the extracted table and numbers fields written over its own (`only`: a subset of keys)."""
    p = copy.deepcopy(prof)
    t = {k: v for k, v in ext["table"].items() if only is None or k in only}
    n = {k: v for k, v in ext["numbers"].items() if only is None or k in only}
    p["table"] = {**(p.get("table") or {}), **t}
    p["numbers"] = {**(p.get("numbers") or {}), **n}
    return p


RELIABLE = {"header_fill", "header_color", "max_width", "negative"}   # attributes >= 0.70 in measure 1


def render(key, mode):
    """mode before: Q's after arm (house.teardown fixes); after: + extracted table fields; reliable: + only the
    fields whose attribute reached 0.70 in measure 1 (secondary, not registered)."""
    q = q_mod()
    setup(key)
    out = OUT / key
    spec = json.loads((out / "spec.json").read_text())
    spec = {"spec": 2, "deck": dict(spec.get("deck") or {}, firm=q.house.FIRM), "slides": spec["slides"], "receipts": []}
    size = q.house.size_of(out / "real.jpg")
    base = q.fixes(key)
    if mode != "before":
        ext, fits = profile_for(q.real(key))
        (out / "table-profile.json").write_text(json.dumps({"fits": [str(f) for f in fits], **ext}, indent=1))
        base = with_table(base, ext, RELIABLE if mode == "reliable" else None)
    lay = spec["slides"][0].get("layout")
    opts = [{}, {"horizontal_bands": True}] if lay == "football_field" else [{}, {"column_fallback": True}] if lay == "tables" else [{}]
    log = {"errors": []}
    for scale in (1.0, 0.9, 0.8, 0.7, 0.6, 0.5):
        prof = copy.deepcopy(base)
        prof["body"]["size"] = base["body"]["size"] * scale
        for o in opts:
            try:
                q.rp.render(spec, out / f"{mode}.pptx", size, style=prof, **o)
            except (ValueError, KeyError, TypeError, IndexError, ZeroDivisionError, AttributeError) as e:
                log["errors"].append(f"{scale} {o}: {type(e).__name__}: {str(e)[:300]}")
                continue
            png = q.rp.to_png(out / f"{mode}.pptx", out, width=size[0])[0]
            png.rename(out / f"{mode}.png")
            log.update(scale=scale, opts=o)
            (out / f"{mode}.json").write_text(json.dumps(log, indent=1))
            print(key, mode, "scale", scale, o, flush=True)
            return
    (out / f"{mode}.json").write_text(json.dumps(log, indent=1))
    print(key, mode, "NO RENDER", log["errors"][0][:200], flush=True)


def compare(modes=("before", "after", "reliable")):
    q = q_mod()
    rows = {}
    for key in q.PAGES:
        out = OUT / key
        r = {}
        for m in modes:
            if (out / f"{m}.png").exists():
                res = q.residuals(q.measures(out / "real.jpg"), q.measures(out / f"{m}.png"))
                r[m] = {"layout_distance": round(res["layout_distance"], 4), "defects": res["defects"],
                        "tint": round(res["tint"], 4), "solid": round(res["solid"], 4), "rule_count": res["rule_count"],
                        "scale": json.loads((out / f"{m}.json").read_text())["scale"]}
            else:
                r[m] = None
        rows[key] = r
    (OUT / "compare.json").write_text(json.dumps(rows, indent=1))
    auto = {k for k, v in q.PAGES.items() if not v[1]}
    for m in modes[1:]:
        for name, keys in (("all", list(rows)), ("auto", sorted(auto))):
            both = [k for k in keys if rows[k]["before"] and rows[k][m]]
            d = [rows[k][m]["layout_distance"] - rows[k]["before"]["layout_distance"] for k in both]
            lost = [k for k in keys if rows[k]["before"] and not rows[k][m]]
            fill = lambda a: sum("fill" in rows[k][a]["defects"] for k in both)
            rules = lambda a: sum("rules" in rows[k][a]["defects"] for k in both)
            print(f"{m} vs before, {name}: n={len(both)} median diff {median(d):+.4f} closer {sum(x < -0.002 for x in d)} "
                  f"farther {sum(x > 0.002 for x in d)} ties {sum(abs(x) <= 0.002 for x in d)}; lost renders {lost}; "
                  f"median before {median(rows[k]['before']['layout_distance'] for k in both):.3f} -> {median(rows[k][m]['layout_distance'] for k in both):.3f}; "
                  f"fill defects {fill('before')} -> {fill(m)}; rules defects {rules('before')} -> {rules(m)}")
    for k, r in rows.items():
        print(f"{k:10}", "  ".join(f"{m} {r[m]['layout_distance']:.3f} x{r[m]['scale']}" if r[m] else f"{m} none" for m in modes))


def sheet(key, modes=("before", "after", "reliable")):
    q = q_mod()
    import struct, subprocess
    out = OUT / key
    width = 760
    blank = (width, 8, [b"\xff" * (width * 3)] * 8, 3)
    imgs = [q.fd._load(p, width) if p.exists() else blank for p in [out / "real.jpg"] + [out / f"{m}.png" for m in modes]]
    Hh = max(i[1] for i in imgs)
    pad, lines = b"\xff" * 3 * 12, []
    for y in range(Hh):
        line = b""
        for w, h, rows, n in imgs:
            row = rows[y] if y < h else b"\xff" * (w * n)
            line += (row if n == 3 else b"".join(row[i:i + 3] for i in range(0, w * 4, 4))) + pad
        lines.append(line + b"\x00" * (-len(line) % 4))
    Wt = sum(i[0] + 12 for i in imgs)
    data = b"".join(reversed(lines))
    bmp = out / "sheet.bmp"
    bmp.write_bytes(b"BM" + struct.pack("<IHHI", 54 + len(data), 0, 0, 54)
                    + struct.pack("<IiiHHIIiiII", 40, Wt, Hh, 1, 24, 0, len(data), 2835, 2835, 0, 0) + data)
    subprocess.run(["sips", "-s", "format", "png", str(bmp), "--out", str(OUT / f"sheet-{key}.png")], check=True, capture_output=True)
    bmp.unlink()


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "dev":
        dev()
    elif cmd == "agree":
        agree()
    elif cmd == "render":
        import wave4_q_teardown as _q
        for k in args[1:] or list(_q.PAGES):
            render(k, args[0])
    elif cmd == "compare":
        compare()
    elif cmd == "sheet":
        import wave4_q_teardown as _q
        for k in args or list(_q.PAGES):
            sheet(k)
