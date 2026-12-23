"""Wave 5 AA: where empty space sits (gap position) and convention checks. No model calls.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave5_aa.py <cmd>
    bands       # pixel band features of real pages and our renders -> bands.jsonl
    explore     # feature summaries on the calibration half + our renders (before pre-registration)
Outputs: <workspace>/firm-memory-wave5-aa/
"""
import json
import multiprocessing
import sys
from pathlib import Path

from firm_memory import style_extract as se
from _workspace import WORKSPACE

ROOT = WORKSPACE
OUT = ROOT / "firm-memory-wave5-aa"
Y = ROOT / "firm-memory-wave4-y"
S = ROOT / "firm-memory-wave4-s"
K = ROOT / "firm-memory-wave3-k" / "sweep4"
MIN_BAND = 0.10
# Y's eye check of its 12 admitted pages (docs/research/2026-12-23-wave4-y-validator.md): these 3 fine, the rest not.
Y_FINE = {"GS6@1056_jp-morgan", "SOHO1.1@1056_morgan-stanley", "SOHO1.4@1056_jp-morgan"}


def _fill(p, y0, y1, xa, xb):
    """Share of the columns xa..xb with ink in rows y0..y1."""
    cols = bytearray(xb - xa)
    for y in range(max(y0, 0), min(y1, p.h)):
        row = p.ink[y]
        for i, v in enumerate(row[xa:xb]):
            if v:
                cols[i] = 1
    return sum(cols) / max(len(cols), 1)


def _runs(flags, lo):
    """(start, end) of runs of True of length >= lo."""
    out, s = [], None
    for i, f in enumerate(list(flags) + [False]):
        if f and s is None:
            s = i
        elif not f and s is not None:
            if i - s >= lo:
                out.append((s, i))
            s = None
    return out


def _line_heights(flags, most):
    """Heights of runs of inked rows no taller than `most` (text lines; fills and rules merged into tall runs are
    left out)."""
    return [e - s for s, e in _runs(flags, 1) if e - s <= most]


def _median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else None


def pixel_bands(path):
    """Every empty horizontal band taller than MIN_BAND of the content height, with where it sits and what it
    separates, plus page-level placement measures. Content area as wave 4 Y (measure_layout)."""
    p = se.Page(path)
    m = se.measure_page(p)
    lay = se.measure_layout(p, m)
    W, H = p.w, p.h
    top, bottom = (int(v * H) for v in lay["content"])
    ch = max(bottom - top, 1)
    xa, xb = int(0.015 * W), int(0.985 * W)
    inked = [any(p.ink[y][xa:xb]) for y in range(top, bottom)]
    ink_rows = [i for i, f in enumerate(inked) if f]
    first, last = (ink_rows[0], ink_rows[-1]) if ink_rows else (0, ch)
    mass = [sum(p.ink[y][xa:xb]) for y in range(top, bottom)]
    tot = sum(mass) or 1
    centre = sum(i * w for i, w in enumerate(mass)) / tot / ch
    boxes = [(b["kind"], b["y"] * H, (b["y"] + b["h"]) * H, b["w"]) for b in lay["boxes"]]
    bands = []
    for s, e in _runs([not f for f in inked], max(1, int(MIN_BAND * ch))):
        pos = "lead" if s == 0 else "tail" if e >= ch else "mid"
        ys, ye = top + s, top + e
        above = max((b for b in boxes if b[2] <= ys + 0.01 * H), key=lambda b: b[2], default=None)
        below = min((b for b in boxes if b[1] >= ye - 0.01 * H), key=lambda b: b[1], default=None)
        strip = int(0.03 * H)
        lines_a = _line_heights(inked[:s], 0.03 * H)
        lines_b = _line_heights(inked[e:], 0.03 * H)
        below_ink = sum(inked[e:]) / ch
        # an exhibit below draws rules, fills or bars: a row inked across >= 35% of the width, or a run of inked rows
        # taller than a text line (3% of the page); notes and source lines are plain text
        rule_b = max((sum(p.ink[y][xa:xb]) / (xb - xa) for y in range(ye, bottom)), default=0.0)
        tall_b = max((b - a for a, b in _runs(inked[e:], 1)), default=0) / H
        bands.append({"below_ink": round(below_ink, 4), "below_rule": round(rule_b, 3), "below_tall": round(tall_b, 4),
                      "line_above": _median(lines_a), "line_below": _median(lines_b), "n_lines_below": len(lines_b),
                      "pos": pos, "h": round((e - s) / ch, 4), "y": round(s / ch, 4),
                      "above": above[0] if above else None, "below": below[0] if below else None,
                      "fill_above": round(_fill(p, ys - strip, ys, xa, xb), 3),
                      "fill_below": round(_fill(p, ye, ye + strip, xa, xb), 3) if pos != "tail" else None})
    # below the notes: an empty run between the notes block and the page foot
    below_notes = None
    if m.get("notes"):
        nb, foot = int(m["notes"]["bottom"] * H), int(0.985 * H)
        r = [not any(p.ink[y][xa:xb]) for y in range(nb, foot)]
        runs = _runs(r, 1)
        below_notes = round(max((e - s for s, e in runs), default=0) / ch, 4)
    return {"bands": bands, "tail_gap": round((ch - 1 - last) / ch, 4), "lead_gap": round(first / ch, 4),
            "centre": round(centre, 4), "extent": round((last - first) / ch, 4), "below_notes": below_notes,
            "content": lay["content"], "notes": bool(m.get("notes")), "n_boxes": len(boxes)}


def _job(a):
    key, path, meta = a
    try:
        return {"key": key, "path": str(path), **meta, "f": pixel_bands(path), "error": None}
    except Exception as e:  # an unreadable page is reported, not dropped
        return {"key": key, "path": str(path), **meta, "f": None, "error": f"{type(e).__name__}: {e}"}


def page_list():
    jobs = []
    for l in (Y / "real-pix.jsonl").read_text().splitlines():
        r = json.loads(l)
        jobs.append((r["page"], r["page"], {"set": "real", "half": r["half"], "accession": r["accession"],
                                            "bank": r["bank"], "type": r["type"]}))
    for r in json.loads((Y / "admitted" / "admitted.json").read_text()):
        jobs.append(("Y:" + r["frame"], r["png"], {"set": "y-admit", "fine": r["frame"] in Y_FINE}))
    man = json.loads((S / "manifest.json").read_text())
    for pid, png in man.items():
        if pid.startswith("R"):
            continue
        defect = pid.split("-")[1] if "-" in pid else "clean"
        jobs.append(("S:" + pid, png, {"set": "s", "defect": defect}))
    for png in sorted((K / "png").glob("*.png")):
        jobs.append(("K:" + png.stem, png, {"set": "k-clean"}))
    return jobs


def bands(only=None):
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = page_list()
    if only:  # a subset (keys listed one per line in a file), written beside the full run
        keep = set(Path(only).read_text().split("\n"))
        jobs = [j for j in jobs if j[0] in keep]
    print(len(jobs), "pages", flush=True)
    with multiprocessing.Pool(8) as pool, open(OUT / ("bands-subset.jsonl" if only else "bands.jsonl"), "w") as f:
        for n, r in enumerate(pool.imap_unordered(_job, jobs), 1):
            f.write(json.dumps(r) + "\n")
            if n % 100 == 0:
                print(n, flush=True)



# --- the registered rule G (docs/research/protocols/AA-gap-position.md) -----------------------------------------------
def exhibit_below(b):
    return b["below_ink"] >= 0.09 and (b["below_rule"] >= 0.40 or b["below_tall"] >= 0.05)


def pix_bands(f):
    """[(position, height)] with mid bands that have no exhibit below re-labelled tail; lead bands dropped."""
    out = []
    for b in f["bands"]:
        pos = b["pos"]
        if pos == "mid" and not exhibit_below(b):
            pos = "tail"
        if pos != "lead":
            out.append((pos, b["h"]))
    return out


def g_fires(bands_, max_mid, max_tail):
    return [f"{p} {h:.3f}" for p, h in bands_ if h > (max_mid if p == "mid" else max_tail)]


def _rows():
    return [r for r in map(json.loads, (OUT / "bands.jsonl").read_text().splitlines()) if r["f"]]


def fit():
    rows = _rows()
    cal = [pix_bands(r["f"]) for r in rows if r["set"] == "real" and r["half"] == "cal"]
    def smallest(pos, lo):
        t = lo
        while sum(any(p == pos and h > t for p, h in bs) for bs in cal) / len(cal) > 0.025:
            t = round(t + 0.01, 2)
        return t
    lim = {"max_mid": smallest("mid", 0.10), "max_tail": smallest("tail", 0.15)}
    lim["shape_max_mid"] = max(0.10, round(lim["max_mid"] - 0.03, 2))
    lim["shape_max_tail"] = max(0.10, round(lim["max_tail"] - 0.03, 2))
    lim["n_cal"] = len(cal)
    lim["cal_mid_rate"] = sum(any(p == "mid" and h > lim["max_mid"] for p, h in bs) for bs in cal) / len(cal)
    lim["cal_tail_rate"] = sum(any(p == "tail" and h > lim["max_tail"] for p, h in bs) for bs in cal) / len(cal)
    print(json.dumps(lim, indent=1))
    (OUT / "fit.json").write_text(json.dumps(lim, indent=1))


def _shape_bands(pptx):
    from firm_memory import compose as cp
    return cp.rule_values(cp.read(pptx))["bands"]


def test():
    lim = json.loads((OUT / "fit.json").read_text())
    rows = _rows()
    out = {"limits": lim}
    hold = [r for r in rows if r["set"] == "real" and r["half"] == "hold"]
    fires = [r for r in hold if g_fires(pix_bands(r["f"]), lim["max_mid"], lim["max_tail"])]
    by = {}
    for r in hold:
        b = by.setdefault(r["accession"], [0, 0])
        b[0] += 1
        b[1] += r in fires
    out["T1 holdout"] = {"n": len(hold), "fires": len(fires), "rate": round(len(fires) / len(hold), 4),
                         "mid": sum(any(p == "mid" and h > lim["max_mid"] for p, h in pix_bands(r["f"])) for r in hold),
                         "tail": sum(any(p == "tail" and h > lim["max_tail"] for p, h in pix_bands(r["f"])) for r in hold),
                         "by filing": by, "pages": [r["key"] for r in fires]}
    calr = [r for r in rows if r["set"] == "real" and r["half"] == "cal"]
    out["cal fires"] = sum(bool(g_fires(pix_bands(r["f"]), lim["max_mid"], lim["max_tail"])) for r in calr)
    # STRICT's band rule on the same held-out pages, for reference (Y: 61/257)
    out["holdout strict band"] = sum(max([b["h"] for b in r["f"]["bands"]] or [0]) > 0.15 for r in hold)
    mine = {}
    for r in rows:
        if r["set"] in ("y-admit", "s"):
            key = r["key"]
            if r["set"] == "y-admit":
                pptx = Path(r["path"]).with_name(Path(r["path"]).stem.rsplit("-", 1)[0] + ".pptx")
            else:
                pptx = S / "png" / (key[2:] + ".pptx")
            sb = _shape_bands(pptx)
            mine[key] = {"fine": r.get("fine"), "defect": r.get("defect"),
                         "pixel": g_fires(pix_bands(r["f"]), lim["max_mid"], lim["max_tail"]),
                         "shape": g_fires([(p, h) for p, _, h in sb if p != "lead"], lim["shape_max_mid"],
                                          lim["shape_max_tail"]),
                         "shape bands": [[p, round(t, 3), round(h, 3)] for p, t, h in sb]}
    bad = {k: v for k, v in mine.items() if k.startswith("Y:") and not v["fine"]}
    fine = {k: v for k, v in mine.items() if k.startswith("Y:") and v["fine"]}
    out["T2 bad admits caught (shape)"] = f"{sum(bool(v['shape']) for v in bad.values())}/{len(bad)}"
    out["T2 bad admits caught (pixel)"] = f"{sum(bool(v['pixel']) for v in bad.values())}/{len(bad)}"
    out["fine admits flagged (shape)"] = f"{sum(bool(v['shape']) for v in fine.values())}/{len(fine)}"
    band = {k: v for k, v in mine.items() if k.startswith("S:") and v["defect"] == "band"}
    out["T3 seeded band caught (shape)"] = f"{sum(bool(v['shape']) for v in band.values())}/{len(band)}"
    out["seeded sparse caught (shape)"] = sum(bool(v["shape"]) for k, v in mine.items() if v["defect"] == "sparse")
    out["S clean flagged (shape)"] = sum(bool(v["shape"]) for k, v in mine.items() if v["defect"] == "clean")
    out["S other seeds flagged (shape)"] = {k: v["shape"] for k, v in mine.items()
                                            if k.startswith("S:") and v["defect"] not in ("band", "sparse", "clean")
                                            and v["shape"]}
    out["T1 pass"] = out["T1 holdout"]["rate"] <= 0.05
    out["T2 pass"] = sum(bool(v["shape"]) for v in bad.values()) >= 8
    out["T3 pass"] = sum(bool(v["shape"]) for v in band.values()) == 3
    out["pages"] = mine
    (OUT / "test.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "pages"} | {"T1 holdout": {
        k: v for k, v in out["T1 holdout"].items() if k != "pages"}}, indent=1))
    for k, v in mine.items():
        print(k, v["fine"], v["defect"], "pix", v["pixel"], "shape", v["shape"], v["shape bands"])


# --- the sweep (wave 3 K's 478 frames, Y's driver) with band positions --------------------------------------------------
def _sweep_one(job):
    import wave4_y_validator as y
    from firm_memory import compose as cp
    sid, fam, i, st, z, sl = job
    bank = st if isinstance(st, str) else None
    splits = cp.BANKS.get(bank, cp.BANKS[None])["splits"]
    seen, cands = set(), []
    for fi, (form, base) in enumerate([("as written", sl)] + cp.redrawn(sl)):
        for ci, (fam_, cand) in enumerate(cp.candidates(base, tuple(splits))):
            key = repr(cand)
            if key in seen:
                continue
            seen.add(key)
            m = cp.measure(cand, st, z)
            v = y.values(m, cand)
            bands_ = [] if v.get("fit") else [[p, round(t, 4), round(h, 4)] for p, t, h in cp.rule_values(m)["bands"]]
            cands.append({"form": form, "fi": fi, "ci": ci, "fam": fam_, **v, "bands": bands_})
    return {"frame": y._fid(job), "content": sid, "family": fam, "i": i, "size": list(z), "cands": cands}


def sweep():
    import wave4_y_validator as y
    jobs = y._frames()
    print(len(jobs), "frames", flush=True)
    with multiprocessing.Pool(8) as pool, open(OUT / "sweep.jsonl", "w") as f:
        for n, r in enumerate(pool.imap_unordered(_sweep_one, jobs), 1):
            f.write(json.dumps(r) + "\n")
            f.flush()
            print(n, r["frame"], len(r["cands"]), flush=True)


# --- convention checks: catch on S's seeded pages, false alarms on Q's real specs and clean renders ---------------------
CHECK_OF = {"formats": "formats", "source": "source_units", "colour": "palette", "align": "alignment"}


def _slide_xml(pptx):
    import zipfile
    with zipfile.ZipFile(pptx) as z:
        return z.read("ppt/slides/slide1.xml").decode()


def _run_checks(slide, xml, style):
    from firm_memory import conventions as cv
    r = cv.check(slide=slide, xml=xml, style=style)
    r["formats_spec"] = cv.formats(cv.spec_tables(slide))
    return {k: [list(x) if isinstance(x, tuple) else x for x in v] for k, v in r.items()}


def conventions():
    import copy
    import wave4_s_board3 as s
    from firm_memory import conventions as cv
    out = {"S": {}, "K": {}, "Q": {}}
    for pid, base, defect, sev, prm in s.pages():
        slide, style, size, opts = s.base_spec(s.BASES[base])
        slide = copy.deepcopy(slide)
        if defect in s.SPEC_SEEDS:
            slide = s.SPEC_SEEDS[defect](slide, sev, prm)
        out["S"][pid] = {"defect": defect or "clean", "severity": sev,
                         **_run_checks(slide, _slide_xml(S / "png" / f"{pid}.pptx"), style)}
    for line in (K / "sweep.jsonl").read_text().splitlines():
        r = json.loads(line)
        for j, p in enumerate(r["picks"], 1):
            name = f"{r['content'].replace(':', '-')}@{r['size'][0]}_{r['style'] or 'default'}-{j}"
            pptx = K / "png" / f"{name}.pptx"
            if pptx.exists():
                style = r["profile"] if r["style"] == "auto" else r["style"]
                out["K"][name] = _run_checks(p["slide"], _slide_xml(pptx), style)
    for d in sorted((ROOT / "firm-memory-wave4-q").iterdir()):
        if (d / "spec.json").exists():
            sl = json.loads((d / "spec.json").read_text())["slides"][0]
            out["Q"][d.name] = {"formats_spec": [list(x) for x in cv.formats(cv.spec_tables(sl))],
                                "source_units": cv.source_units(sl),
                                "alignment_spec": [list(x) for x in cv.alignment_spec(sl)]}
    summ = {}
    fires = lambda recs, k: sum(bool(v.get(k)) for v in recs)
    for defect, key in CHECK_OF.items():
        row = {}
        for sev in ("mild", "strong"):
            pg = [v for v in out["S"].values() if v["defect"] == defect and v["severity"] == sev]
            row[f"seed {sev}"] = pg[0].get(key) if pg else None
        if key == "formats":
            row["seed (spec) mild/strong"] = [v["formats_spec"] for v in out["S"].values() if v["defect"] == "formats"]
        others = [v for v in out["S"].values() if v["defect"] != defect]
        row["other S pages firing"] = f"{fires(others, key)}/{len(others)}"
        row["K clean firing"] = f"{fires(out['K'].values(), key)}/{len(out['K'])}"
        qkey = {"formats": "formats_spec", "source_units": "source_units", "alignment": "alignment_spec"}.get(key)
        row["Q real firing"] = f"{fires(out['Q'].values(), qkey)}/{len(out['Q'])}" if qkey else "n/a"
        if key == "formats":
            row["K clean firing (spec)"] = f"{fires(out['K'].values(), 'formats_spec')}/{len(out['K'])}"
        summ[defect] = row
    out["summary"] = summ
    (OUT / "conventions.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(summ, indent=1))


def gap_fails(c, lim):
    """Y's `fails` with the band rule replaced by G (shape limits); lim max_tail None = no tail limit (post hoc)."""
    import wave4_y_validator as y
    out = [r for r in y.fails(c, dict(y.STRICT, max_band=9.9)) if r != "orphan band"]
    if c.get("fit"):
        return out
    for p, _, h in c["bands"]:
        if (p == "mid" and h > lim["max_mid"]) or (p == "tail" and lim["max_tail"] is not None and h > lim["max_tail"]):
            out.append("orphan band")
            break
    return out


CALS = {"gap": {"max_mid": 0.10, "max_tail": 0.39}, "mid-only (post hoc)": {"max_mid": 0.10, "max_tail": None}}


def sweep_stats():
    import wave4_y_validator as y
    rows = [json.loads(l) for l in (OUT / "sweep.jsonl").read_text().splitlines()]
    tests = {"strict": lambda c: y.fails(c, y.STRICT)} | {k: (lambda c, v=v: gap_fails(c, v)) for k, v in CALS.items()}
    valid, out = {}, {}
    for name, f in tests.items():
        valid[name] = {r["frame"]: [i for i, c in enumerate(r["cands"]) if not f(c)] for r in rows}
        v = valid[name]
        out[name] = {"frames": len(rows), ">=1 valid": sum(len(x) >= 1 for x in v.values()),
                     ">=2 valid": sum(len(x) >= 2 for x in v.values()), "zero valid": sum(not x for x in v.values()),
                     "valid candidates": sum(map(len, v.values()))}
        rej = {}
        for r in rows:
            for c in r["cands"]:
                for k in f(c)[:1]:
                    rej[k] = rej.get(k, 0) + 1
        out[name]["rejections (first rule)"] = rej
    for name in CALS:
        out[name]["gained frames"] = sorted(f for f, x in valid["strict"].items() if not x and valid[name][f])
        out[name]["lost frames"] = sorted(f for f, x in valid["strict"].items() if x and not valid[name][f])
        out[name]["candidates newly valid"] = sum(len(set(valid[name][f]) - set(valid["strict"][f])) for f in valid["strict"])
        out[name]["candidates newly rejected"] = sum(len(set(valid["strict"][f]) - set(valid[name][f])) for f in valid["strict"])
    (OUT / "sweep-stats.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: {a: (len(b) if isinstance(b, list) else b) for a, b in v.items()} for k, v in out.items()}, indent=1))


def _cands(job):
    """The sweep's candidate list for a frame, in the sweep's order."""
    from firm_memory import compose as cp
    sid, fam, i, st, z, sl = job
    bank = st if isinstance(st, str) else None
    splits = cp.BANKS.get(bank, cp.BANKS[None])["splits"]
    seen, out = set(), []
    for form, base in [("as written", sl)] + cp.redrawn(sl):
        for fam_, cand in cp.candidates(base, tuple(splits)):
            if repr(cand) not in seen:
                seen.add(repr(cand))
                out.append(cand)
    return out


def _draw(a):
    import wave4_y_validator as y
    from firm_memory import compose as cp
    from firm_memory import render_pptx as rp
    job, idx, lim, d, tag = a
    sid, fam, i, st, z, sl = job
    if idx is None:
        cand = cp.distinct(sl, style=st, size=z, k=1, limits=lim)["picked"][0]["slide"]
    else:
        cand = _cands(job)[idx]
    opts = cp.measure(cand, st, z)["opts"]
    name = f"{tag}-{y._fid(job).replace(':', '-')}" + ("" if idx is None else f"-c{idx}")
    pptx = Path(d) / f"{name}.pptx"
    rp.render({"spec": 2, "deck": y.DECK, "slides": [cand]}, pptx, z, style=st, **opts)
    png = rp.to_png(pptx, d, width=1600)[0]
    return name, str(png), cp.rule_values(cp.read(pptx))["bands"]


def eye(n="12"):
    """Registered eye check: newly admitted (best GAP pick of gained frames) and newly rejected (STRICT-valid
    candidates G now blocks), up to n each, seed 20261227; plus, post hoc, newly admitted under mid-only."""
    import random
    import wave4_y_validator as y
    from firm_memory import compose as cp
    st = json.loads((OUT / "sweep-stats.json").read_text())
    rows = {r["frame"]: r for r in map(json.loads, (OUT / "sweep.jsonl").read_text().splitlines())}
    jobs = y._job_by_frame()
    rng = random.Random(20261227)
    gained = sorted(rng.sample(st["gap"]["gained frames"], min(int(n), len(st["gap"]["gained frames"]))))
    rej = [(f, i) for f, r in rows.items() for i, c in enumerate(r["cands"])
           if not y.fails(c, y.STRICT) and gap_fails(c, CALS["gap"])]
    rej = sorted(rng.sample(rej, min(int(n), len(rej))))
    extra = [f for f in st["mid-only (post hoc)"]["gained frames"] if f not in st["gap"]["gained frames"]]
    extra = sorted(rng.sample(extra, min(int(n), len(extra))))
    mid_only = dict(cp.STRICT, max_mid=CALS["gap"]["max_mid"], max_tail=9.9)
    d = OUT / "eye"
    d.mkdir(exist_ok=True)
    todo = [(jobs[f], None, cp.GAP, str(d), "admit") for f in gained] + \
           [(jobs[f], i, cp.GAP, str(d), "reject") for f, i in rej] + \
           [(jobs[f], None, mid_only, str(d), "midonly") for f in extra]
    res = []
    with multiprocessing.Pool(6) as pool:
        for name, png, b in pool.imap_unordered(_draw, todo):
            res.append({"name": name, "png": png, "bands": b})
            print(name, b, flush=True)
    res.sort(key=lambda r: r["name"])
    (d / "eye.json").write_text(json.dumps(res, indent=1))
    for tag in ("admit", "reject", "midonly"):
        rs = [r for r in res if r["name"].startswith(tag)]
        if rs:
            y.sheet([r["png"] for r in rs], [f"{i + 1}. {r['name'][:60]} " + " ".join(f"{p[0]}{h:.2f}" for p, _, h in r["bands"])
                                             for i, r in enumerate(rs)], OUT / f"sheet-{tag}.png")


if __name__ == "__main__":
    {"bands": bands, "fit": fit, "test": test, "sweep": sweep, "conventions": conventions, "sweep-stats": sweep_stats, "eye": eye}[sys.argv[1]](*sys.argv[2:])
