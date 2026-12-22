"""Exploratory comparison of raster typography and role checks on public SEC revisions."""

import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path

from firm_memory.style_extract import cdist, measure_page
from scripts.raster_roles import BOOKS, KEY, ROOT, choose, jaccard, threshold, tokens

SOURCE = {**BOOKS, "i": ("0001104659-26-063825/tm2611054d2_ex99-c", ("4", "5"))}
TARGETS = {**KEY, "i": {j: j for j in (4, 5, 7, 8, 9, 10, 11, 13, 14, 15)}}


def compatible(a, b):
    return bool(
        a
        and b
        and abs(a["top"] - b["top"]) <= 0.015
        and abs(a["x"] - b["x"]) <= 0.015
        and abs(a["cap"] - b["cap"]) <= 0.15 * max(a["cap"], b["cap"])
        and cdist(a["color"], b["color"]) <= 0.1
    )


def decide(pool, allowed, policy, floors):
    if policy == "before":
        pool = {j: v for j, v in pool.items() if j in allowed}
    pick = choose(pool, "both", floors)
    return None if policy == "after" and pick not in allowed else pick


def title(path):
    return measure_page(path)["title"]


def load():
    pages = {}
    for group, (base, suffixes) in SOURCE.items():
        root = ROOT / "ihs" if group == "i" else ROOT
        hashes = json.loads((root / "ocr-map.json").read_text())
        for issue, suffix in enumerate(suffixes):
            packet = json.loads((root / f"{group}{issue}.json").read_text())
            for p in packet["pages"]:
                path = Path("corpus/edgar") / (base + suffix) / p["image"]
                if sha256(path.read_bytes()).hexdigest() != p["sha256"]:
                    raise ValueError(path)
                idx = hashes.index(p["sha256"])
                lines = [line.split("\t") for line in (root / f"{idx}.tsv").read_text().splitlines()[1:]]
                height = int(lines[0][9])
                words = [(int(r[7]) / height, int(r[9]) / height, r[-1]) for r in lines if r[0] == "5"]
                pages[group, issue, p["number"]] = (path, words)
    return pages


def features(words, ink, anchored):
    if anchored:
        heading = tokens(
            " ".join(
                t
                for y, h, t in words
                if ink
                and ink["top"] - 0.4 * ink["cap"] <= y < ink["top"] + 1.6 * ink["cap"]
                and h > 0.5 * ink["cap"]
            )
        )
    else:
        heading = tokens(" ".join(t for y, h, t in words if 0.04 < y < 0.14 and h > 0.016))
    return heading, tokens(" ".join(t for y, h, t in words if 0.2 < y < 0.88))


def run():
    rows = json.loads(Path("corpus/research/design-history/role-scores.json").read_text())
    cal = [v for r in rows if r["series"] == "fixed" for v in r["cases"]["absent"].values()]
    floors = [threshold([v[i] for v in cal]) for i in (0, 3)]
    pages = load()
    with ProcessPoolExecutor(5) as workers:
        inks = dict(zip(pages, workers.map(title, [p for p, w in pages.values()]), strict=True))
    for g, key in TARGETS.items():
        print(g, "missing ink", [n for n in key if not inks[g, 1, n]])
        for anchored in (False, True):
            vals = {k: features(w, inks[k], anchored) for k, (_, w) in pages.items() if k[0] == g}
            for policy in ("plain", "before", "after"):
                result = Counter()
                errors = []
                for n, target in key.items():
                    query = vals[g, 1, n]
                    pool = {
                        j: [jaccard(a, b) for a, b in zip(query, v, strict=True)]
                        for (_, i, j), v in vals.items()
                        if i == 0
                    }
                    allowed = {j for j in pool if compatible(inks[g, 1, n], inks[g, 0, j])}
                    result["unrelated"] += len(pool) - int(target is not None)
                    result["compatible"] += len(allowed - {target})
                    picked = decide(pool, allowed, policy, floors)
                    removed = decide({j: v for j, v in pool.items() if j != target}, allowed, policy, floors)
                    if picked is not None:
                        result["correct" if picked == target else "wrong"] += 1
                    if removed is not None:
                        errors.append((n, removed))
                print(g, anchored, policy, result, errors)


if __name__ == "__main__":
    run()
