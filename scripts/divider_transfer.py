"""Inspect original EDGAR images for transfer of the Soho commentary width."""
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import numpy as np
from PIL import Image, ImageDraw

from research_visual_retrieval import ROOT, bank_name

# Manual marks on the contact sheets: commentary side, body start, split, body end.
# Guard the order so revised inputs cannot silently inherit another page's marks.
ORDER = "12b0750c34d47b19349e64c94e18cead146a4ad084ba54696b2fb49bd74390a3"
RULED = (0, 1, 4, 5, 7, 8, 9, 10, 12, 13, 14, 15, 19, 20, 21, 23, 24, 25)
MARKS = {
    **dict.fromkeys(RULED, ("L", 22, 103, 378)),
    11: ("R", 22, 202, 378), 18: ("L", 22, 200, 378),
    28: ("R", 17, 231, 383), 30: ("R", 17, 238, 383),
    33: ("L", 21, 195, 372), 34: ("L", 22, 204, 358),
    37: ("R", 15, 245, 385), 38: ("R", 15, 233, 385),
    41: ("R", 27, 233, 380), 47: ("R", 18, 291, 389),
    50: ("R", 27, 239, 389), 59: ("R", 18, 287, 382),
    **dict.fromkeys((81, 82, 83, 84), ("L", 6, 99, 394)),
    107: ("L", 16, 200, 385), 110: ("L", 16, 110, 385),
}


def sample():
    manifest = {m["accession"]: m["cik"] for m in
                map(json.loads, (ROOT / "manifest.jsonl").read_text().splitlines())}
    selected, controls, seen = [], [], set()
    for path in sorted(ROOT.glob("*/*/*.json")):
        cik = manifest[path.parent.parent.name]
        page = json.loads(path.read_bytes())
        image = path.with_suffix(".jpg")
        if cik == "1846510":
            if image.name in {f"ny20055352x2_ex16-ciislide{i}.jpg" for i in (18, 19)}:
                controls.append(image)
            continue
        key = hashlib.sha256(image.read_bytes()).digest()
        if key in seen:
            continue
        seen.add(key)
        layout = page["layout"].lower()
        if ("left" in layout and "right" in layout
            and re.search("bullet|comment|narrative|prose|text block|paragraph|observations", layout)
            and re.search("table|chart|graph|grid|matrix", layout)):
            bank = bank_name(page["bank"])
            selected.append((bank != "morgan stanley", cik, key, image, bank))
    counts = Counter()
    paths = list(controls)
    print(len(seen), "unique", len(selected), "screened in", len(controls), "controls")
    for other, cik, _, image, bank in sorted(selected):
        if other and counts[cik] >= 4:
            continue
        counts[cik] += int(other)
        print(len(paths), cik, bank, image)
        paths.append(image)
    digest = hashlib.sha256(b"".join(hashlib.sha256(p.read_bytes()).digest() for p in paths))
    if digest.hexdigest() != ORDER:
        raise ValueError("Image order changed. Review the manual marks against the original sample.")
    return paths, manifest


def sheets(paths):
    out = Path("corpus/research/divider-transfer")
    out.mkdir(parents=True, exist_ok=True)
    for start in range(0, len(paths), 20):
        grid = Image.new("RGB", (1640, 1620), "#888888")
        draw = ImageDraw.Draw(grid)
        for i, path in enumerate(paths[start:start+20]):
            x, y = 410 * (i % 4), 324 * (i // 4)
            with Image.open(path) as im:
                grid.paste(im.resize((400, 300)), (x, y+24))
            for tick in range(0, 400, 20):
                draw.line((x+tick, y+16, x+tick, y+23), fill="white")
            draw.text((x+2, y), str(start+i), fill="yellow")
        grid.save(out / f"grid-{start}.png")


def check_rule(path):
    with Image.open(path) as im:
        w, h = im.size
        strip = im.convert("L").crop((round(.24*w), round(.25*h), round(.27*w), round(.63*h)))
    coverage = (np.asarray(strip) < 246).mean(axis=0)
    return (round(.24*w) + coverage.argmax()) * 400/w, coverage.max()


def report(paths, manifest):
    errors = defaultdict(list)
    titles = defaultdict(list)
    for i, (side, start, split, end) in sorted(MARKS.items()):
        path = paths[i]
        cik = manifest[path.parent.parent.name]
        width = 100 * (split-start if side == "L" else end-split) / (end-start)
        print(i, cik, side, round(width, 2))
        if i in RULED or i in (11, 18):
            x, coverage = check_rule(path)
            print("  rule", round(x, 2), round(coverage, 3))
            if (coverage > .99 and abs(x-split) < 1) != (i in RULED):
                raise ValueError(f"Inspect vertical rule on image {i}")
        if i < 2:
            continue
        error = abs(width-23) if side == "L" else float("inf")
        errors[cik].append(error)
        hit = error <= 3
        titles[cik, json.loads(path.with_suffix(".json").read_text())["title"]].append(hit)
    for cik, values in errors.items():
        by_title = [mean(v) for (issuer, _), v in titles.items() if issuer == cik]
        print(cik, sum(e <= 3 for e in values), "/", len(values), "title groups", sum(by_title), "/", len(by_title))
    for tolerance in (2, 3, 5):
        scores = [[e <= tolerance for e in group] for group in errors.values()]
        print("tolerance", tolerance, sum(map(sum, scores)), "/", sum(map(len, scores)),
              "issuer mean", mean(map(mean, scores)))


if __name__ == "__main__":
    images, issuers = sample()
    sheets(images)
    report(images, issuers)
