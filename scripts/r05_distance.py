"""Exploratory R05 image distance vs reviewer stability, using only the OpenAI replay."""
import json
from pathlib import Path
from statistics import mean, median

from PIL import Image, ImageChops, ImageStat

BASE = Path("corpus/research/r05")
META = Path("docs/research/wave2-j")


def distance(image, grid):
    """L1 distance between tile ink densities divided by total ink on both slides."""
    width = (image.width - 6) // 2
    if image.width != width * 2 + 6:
        raise ValueError("Incorrect R05 frame width")
    left, right = [image.crop((x, 0, x + width, image.height)).convert("L").resize(grid, Image.Resampling.BOX)
                   for x in (0, width + 6)]
    ink = sum(ImageStat.Stat(ImageChops.invert(im)).sum[0] for im in (left, right))
    return ImageStat.Stat(ImageChops.difference(left, right)).sum[0] / ink


def report(grid, pairs, family):
    scores = {}
    for i, pair in enumerate(pairs):
        if pair["repeat_of"] is None:
            with Image.open(BASE / f"{i:02}.png") as image:
                scores[i] = distance(image, grid)
    indices = sorted(scores, key=lambda i: (scores[i], i))
    print(grid, "median", round(median(scores.values()), 5))
    votes = json.loads((BASE / "reverse/comparison.json").read_text())
    stable = {v["index"]: v["stable"] for v in votes}
    assert len(stable) == len(votes) == 68 and scores.keys() == stable.keys()
    assert all(v["id"] == pairs[v["index"]]["id"] for v in votes)
    contrasts = []
    for key in [None, *sorted(set(family.values()))]:
        groups = [[stable[i] for i in half if key is None or key == family[pairs[i]["left"]]]
                  for half in (indices[:34], indices[34:])]
        if key is None or grid == (40, 30):
            print(key or "all", *(f"{sum(g)}/{len(g)}" for g in groups))
        if key is not None and all(groups):
            contrasts.append(mean(groups[1]) - mean(groups[0]))
    print("Mean within-family change", round(mean(contrasts), 4), "across", len(contrasts), "families")


if __name__ == "__main__":
    pairs = json.loads((META / "pairs.json").read_text())
    family = {v["vid"]: v["family"] for v in json.loads((META / "variants.json").read_text())}
    for grid in [(40, 30), (20, 15), (80, 60)]:
        report(grid, pairs, family)
