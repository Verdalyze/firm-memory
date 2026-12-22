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

ROOT = Path("<workspace>")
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


if __name__ == "__main__":
    {"bands": bands}[sys.argv[1]](*sys.argv[2:])
