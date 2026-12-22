"""Exploratory local gap measurements on normalized, preserved page images."""
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

from research_visual_census import families, question
from research_visual_retrieval import ROOT


def metrics(image):
    grey = np.asarray(image.convert("L").resize((800, 500), Image.Resampling.LANCZOS),
                      dtype=np.int16)[90:450, 40:760]
    contrast = np.maximum(np.abs(np.diff(grey, axis=1, prepend=grey[:, :1])),
                          np.abs(np.diff(grey, axis=0, prepend=grey[:1])))
    scores = []
    for threshold in (35, 55):
        edges = (contrast >= threshold).astype(np.int32)
        area = np.pad(edges.cumsum(0, dtype=np.int32).cumsum(1, dtype=np.int32), ((1, 0), (1, 0)))
        for w, h in [(32, 15), (64, 25), (96, 40), (100, 8), (16, 50)]:
            count = (area[h::4, w::4] - area[:-h:4, w::4]
                     - area[h::4, :-w:4] + area[:-h:4, :-w:4])
            scores.append(float(100 * (count == 0).mean()))
        scores.append(float(100 * edges.mean()))
    return scores


def main():
    meta = {m["accession"]: m["cik"] for m in map(json.loads, (ROOT/"manifest.jsonl").read_text().splitlines())}
    groups = defaultdict(lambda: defaultdict(list))
    seen = set()
    digest = hashlib.sha256()
    for p in sorted(ROOT.glob("*/*/*.json")):
        page = json.loads(p.read_bytes())
        tags = families(page["chart_types"]) - {"logos"}
        if not tags or not question(page["slide_type"]):
            continue
        path = p.with_suffix(".jpg")
        key = hashlib.sha256(path.read_bytes()).digest()
        if key in seen:
            continue
        seen.add(key)
        digest.update(key + p.read_bytes())
        cik = meta[p.parent.parent.name]
        with Image.open(path) as im:
            values = metrics(im)
            groups["wide" if im.width/im.height >= 1.6 else "narrow"][cik].append(values)
        groups["all"][cik].append(values)
        if tags == {"table"}:
            groups["table"][cik].append(values)
        if question(page["slide_type"]) in {"Financial summary", "Forecasts"}:
            groups["finance"][cik].append(values)

    seam = Path("corpus/research/seam/second")
    for prefix in ("original", "final"):
        for i in range(3, 31):
            path = seam/f"{prefix}-{i:02}.png"
            digest.update(hashlib.sha256(path.read_bytes()).digest())
            with Image.open(path) as im:
                values = metrics(im)
            groups[prefix]["seam"].append(values)
            if i in (4, 9, 17, 20, 24, 26, 28, 29):
                groups[prefix+" table"]["seam"].append(values)
            if i in (5, 23, 24, 25, 26):
                groups[prefix+" finance"]["seam"].append(values)
            if prefix == "final":
                print(path.name, np.round(values[:6], 2))
    for i in (4, 6, 7, 8, 10):
        path, = ROOT.glob(f"0001104659-26-063825/*/*-c3img{i:03}.jpg")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
        with Image.open(path) as im:
            values = metrics(im)
        print(path.name, np.round(values[:6], 2))
        groups["IHS"]["ihs"].append(values)
    for label, group in groups.items():
        medians = [np.median(v, axis=0) for v in group.values()]
        print(label, sum(map(len, group.values())), len(group),
              np.round(np.median(medians, axis=0), 2),
              "middle half of medians", np.round(np.percentile(medians, [25,75], axis=0)[:, 1], 2))
    print(digest.hexdigest())


if __name__ == "__main__":
    main()
