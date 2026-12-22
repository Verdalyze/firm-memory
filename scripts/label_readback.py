"""Exploratory single-table diagnostic for vertical drift in PDF exports."""

from collections import defaultdict
from itertools import pairwise


def align_rows(entries, words, tolerance=0.004):
    """Infer row boundaries from unique single-line left labels, without using amounts."""
    labels = [(r, box) for kind, r, _, _, box in entries if kind == "label"]
    if len(labels) < 2:
        raise ValueError("Include at least two row labels")
    left, _, right, _ = labels[0][1]
    lines = defaultdict(list)
    current = float("-inf")
    for x, y, token in sorted(words, key=lambda w: w[1]):
        if left <= x < right:
            if y - current > tolerance:
                current = y
            lines[current].append((x, token))
    candidates = defaultdict(list)
    for y, line in lines.items():
        candidates["".join(token for _, token in sorted(line))].append(y)
    centers = []
    for label, (a, _, c, _) in labels:
        matches = candidates["".join(label.split())]
        if (a, c) != (left, right) or len(matches) != 1 or (centers and matches[0] <= centers[-1]):
            raise ValueError(f"Missing, ambiguous or unordered label {label!r}")
        centers.append(matches[0])
    edges = [centers[0] - (centers[1] - centers[0]) / 2]
    edges.extend((x + y) / 2 for x, y in pairwise(centers))
    edges.append(centers[-1] + (centers[-1] - centers[-2]) / 2)
    bounds = dict(zip((r for r, _ in labels), pairwise(edges), strict=True))
    return [
        (kind, r, year, v, (a, bounds[r][0], c, bounds[r][1])) for kind, r, year, v, (a, _, c, _) in entries
    ]
