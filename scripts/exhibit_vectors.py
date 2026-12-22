"""Compare filled PDF rectangles across exports of the same layout.

A research diagnostic for chart regressions. Does not validate the underlying
numbers, infer semantic roles or check visibility. PyMuPDF is optional for the CLI.
"""
from collections import defaultdict
from itertools import zip_longest


def _outline(items, box):
    # Office may start a closed path halfway along the first edge.
    if len(items) not in (4, 5) or any(item[0] != "l" for item in items):
        return False
    x0, y0, x1, y1 = box
    previous = items[-1][2]
    length = 0
    for _, a, b in items:
        if a != previous or not (a[0] == b[0] in (x0, x1) or a[1] == b[1] in (y0, y1)):
            return False
        length += abs(a[0] - b[0]) + abs(a[1] - b[1])
        previous = b
    corners = {(x0, y0), (x0, y1), (x1, y0), (x1, y1)}
    return (len(corners) == 4 and corners <= {tuple(item[1]) for item in items}
            and abs(length - 2 * (x1 - x0 + y1 - y0)) < 0.001)


def marks(page):
    for path in page.get_drawings():
        if path["fill"] is None:
            continue
        boxes = [item[1] for item in path["items"] if item[0] == "re"]
        if not boxes and _outline(path["items"], path["rect"]):
            boxes.append(path["rect"])
        for box in boxes:
            if any(abs(a - b) > 0.1 for a, b in zip(box, page.rect)):
                yield tuple(box), path["fill"]


def _signature(items):
    left = min(box[0] for box, _ in items)
    top = min(box[1] for box, _ in items)
    groups = defaultdict(list)
    for box, fill in items:
        relative = tuple(round(v - origin, 2) for v, origin in zip(box, (left, top, left, top)))
        groups[fill].append(relative)
    # A palette change can rename a series. Its collection of marks should stay together.
    return sorted(box for boxes in groups.values() for box in boxes), sorted(sorted(g) for g in groups.values())


def compare(before, after):
    before, after = list(before), list(after)
    if not before or not after:
        return "no marks"
    old, new = _signature(before), _signature(after)
    if old[0] != new[0]:
        return "geometry changed"
    return "same groups" if old[1] == new[1] else "fill groups changed"


if __name__ == "__main__":
    import argparse
    import pymupdf

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    args = parser.parse_args()
    with pymupdf.open(args.before) as src, pymupdf.open(args.after) as dst:
        for number, (a, b) in enumerate(zip_longest(src, dst), 1):
            print(number, "missing page" if a is None or b is None else compare(marks(a), marks(b)))
