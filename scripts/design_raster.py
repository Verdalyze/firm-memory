"""V05. Re-score native retrieval on displayed PDF pages. Requires NumPy and PyMuPDF."""

import argparse
import json
from collections import Counter
from pathlib import Path
from statistics import fmean

import numpy as np
import pymupdf

from scripts import design_vintage as v


def page_grid(rgb):
    pixels = rgb.astype(np.int16)
    edges = np.zeros(pixels.shape[:2], dtype=np.int16)
    edges[1:] += np.abs(np.diff(pixels, axis=0)).max(axis=2)
    edges[:, 1:] += np.abs(np.diff(pixels, axis=1)).max(axis=2)
    if not edges.any():
        return None
    channels = []
    for channel in (edges, 255 - pixels.min(axis=2)):
        tiles = channel.reshape(24, 16, 24, 16).sum(axis=(1, 3)).ravel()
        scale = int(tiles.sum())
        channels.append({str(i): int(tiles[i])/scale for i in np.flatnonzero(tiles)})
    return channels


def render(page):
    matrix = pymupdf.Matrix(384 / page.rect.width, 384 / page.rect.height)
    pix = page.get_pixmap(matrix=matrix, colorspace=pymupdf.csRGB, alpha=False)
    rgb = np.frombuffer(pix.samples_mv, np.uint8).reshape(pix.height, pix.width, 3)
    return page_grid(rgb[:384, :384])


def render_file(row, keep_pages):
    totals = [Counter(), Counter()]
    pages = {}
    sizes = Counter()
    used = 0
    with pymupdf.open(row["path"]) as doc:
        for page in doc:
            sizes[round(page.rect.width), round(page.rect.height)] += 1
            if page.number == 0 and row["kind"] in {"deck", "sector"}:
                continue
            unit = render(page)
            if unit is None:
                continue
            used += 1
            if keep_pages:
                pages[str(page.number + 1)] = unit
            for counter, part in zip(totals, unit, strict=True):
                counter.update(part)
        total = len(doc) - int(row["kind"] in {"deck", "sector"})
    signal = [{k: n/used for k, n in c.items()} for c in totals] if used else None
    return dict(sha256=row["sha256"], canvas=sizes.most_common(1)[0][0],
                total=total, used=used, signals=signal, pages=pages)


def compare(source, target):
    return v.overlaps(source, target) if source and target else [0., 0.]


def select_past(rows, target, *, match_canvas):
    past = [r for r in rows if v._scope(r) == v._scope(target) and r["issue"] < target["issue"]]
    if match_canvas and past:
        size = max(past, key=lambda r: r["issue"])["canvas"]
        past = [r for r in past if r["canvas"] == size]
    # Use the original pools and RNG but withhold the entire target signature.
    choices = v.trial(past, target | {"signals": None})
    return {key: choices[key]["prediction"] for key in ("all", "q4", "latest", "random")}


def evaluate(native, rendered):
    data = [r | {"canvas": rendered[r["sha256"]]["canvas"]} for r in native if r["kind"] != "excel"]
    if len(data) != len(rendered) or len(set(r["sha256"] for r in data)) != len(data):
        raise ValueError("incomplete or duplicated PDF panel")
    forecasts = []
    for t in data:
        if not t["issue"].startswith("2026"):
            continue
        predictions = select_past(data, t, match_canvas=False)
        same = select_past(data, t, match_canvas=True)
        predictions.update(canvas=same["all"], both=same["q4"])
        past = {r["issue"]: rendered[r["sha256"]]["signals"] for r in data
                if v._scope(r) == v._scope(t) and r["issue"] < t["issue"]}
        target = rendered[t["sha256"]]["signals"]
        arms = {}
        for name, choice in predictions.items():
            selected = choice if isinstance(choice, list) else [choice]
            units = [past[k] if k is not None else None for k in selected]
            edge, ink = map(fmean, zip(*(compare(unit, target) for unit in units), strict=True))
            arms[name] = dict(prediction=choice, score=edge, ink=ink, covered=bool(target and all(units)))
        forecasts.append({k: t[k] for k in ("publisher", "series", "issue", "kind", "exposure", "sha256")}
                         | {"arms": arms})
    return forecasts


def summarize(rows):
    groups = {"pdf": rows} | {k: [r for r in rows if r["kind"] == k] for k in sorted({r["kind"] for r in rows})}
    out = {}
    for name, group in groups.items():
        result = v.results(group)
        for arm, info in result["arms"].items():
            info["ink"] = fmean(v.by_publisher(group, lambda r: r["arms"][arm]["ink"]).values())
        s = {arm: info["score"] for arm, info in result["arms"].items()}
        result["conditional_gain"] = s["both"] - s["canvas"]
        result["interaction"] = result["conditional_gain"] - result["primary"]["gain"]
        out[name] = result
    return out


def run(panel, native, out, *, keep_pages=False):
    rows = [row for row in panel if row["kind"] != "excel"]
    expected = {r["sha256"]: (v._scope(r), r["issue"], r["exposure"]) for r in rows}
    if {r["sha256"]: (v._scope(r), r["issue"], r["exposure"]) for r in native if r["kind"] != "excel"} != expected:
        raise ValueError("native manifest mismatch")
    out.mkdir(parents=True, exist_ok=False)
    rendered = {}
    with (out / "raster.jsonl").open("x") as stream:
        for i, row in enumerate(rows, 1):
            record = render_file(row, keep_pages)
            print(json.dumps(record, sort_keys=True), file=stream, flush=True)
            record.pop("pages")
            rendered[row["sha256"]] = record
            if i % 10 == 0:
                print(f"rendered {i}/{len(rows)}", flush=True)
    forecasts = evaluate(native, rendered)
    result = summarize([t for t in forecasts if t["exposure"] == "unseen"])
    for name, obj in (("predictions", forecasts), ("summary", result)):
        (out / f"{name}.json").write_text(json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "mapping", "profiles", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--digest", default=v.MANIFEST)
    parser.add_argument("--keep-pages", action="store_true")
    args = parser.parse_args()
    panel = v.load_panel(args.manifest, args.mapping, args.digest)
    native = [json.loads(line) for line in args.profiles.read_text().splitlines()]
    print(run(panel, native, args.out, keep_pages=args.keep_pages)["pdf"]["primary"])
