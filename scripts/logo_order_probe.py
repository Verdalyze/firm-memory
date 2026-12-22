"""Read-only visual matching of manually bounded logo slots on public SEC pages."""
from collections import Counter, defaultdict
from functools import cache
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

from reference_book import filing


# One-based filing image. Each row gives y bounds, half-width and ordered x centers.
PENSKE = [171, 277, 331, 385]
DSG = [78, 152, 228, 303, 377, 452, 526]
GLOW = [296 + i*53 for i in range(11)]
PJT = [598, 648, 697, 747, 796, 845, 894, 989, 1039, 1089, 1139]
PAGES = {
    "Penske": ("0001140361-26-045394/ny20083135x2_exc7", 57,
               [(314, 336, 25, PENSKE), (314, 336, 25, [x+397 for x in PENSKE]),
                (578, 602, 25, PENSKE), (578, 602, 25, [x+397 for x in PENSKE])]),
    "DSG20": ("0001193125-26-377697/d75849dex99cviii", 20,
              [(241, 269, 34, DSG), (392, 420, 34, DSG)]),
    "DSG21": ("0001193125-26-377697/d75849dex99cviii", 21,
              [(220, 247, 29, [68, 136, 209, 274, 343, 414, 480]),
               (386, 410, 26, [62, 116, 170, 224, 278, 332, 386])]),
    "Glow": ("0001193125-25-230454/d10665dex99c1", 9,
             [(236, 264, 26, GLOW), (498, 525, 26, GLOW)]),
    "Clearwater": ("0001193125-26-067535/d95008dex99cii", 24,
                   [(354, 375, 23, PJT), (606, 625, 23, PJT)]),
}


@cache
def source_page(name):
    source, number, _ = PAGES[name]
    folder = Path("corpus/edgar") / source
    page = filing(folder / "exhibit.htm")[number-1]
    return folder / page["image"], bytes.fromhex(page["sha256"])


def load(name, dx=0, dy=0):
    path, _ = source_page(name)
    slots = PAGES[name][2]
    with Image.open(path) as image:
        return [[image.crop((x-w+dx, y0+dy, x+w+dx, y1+dy)) for x in centers] for y0, y1, w, centers in slots]


def descriptor(image):
    rgb = np.asarray(image.convert("RGB"), dtype=float)
    ink = np.abs(rgb - np.median(rgb, axis=(0, 1)))
    y, x = np.where(ink.max(axis=2) > 65)
    if len(x) < 12:
        return None
    mark = ink[y.min():y.max()+1, x.min():x.max()+1]
    small = Image.fromarray(mark.astype(np.uint8)).resize((64, 24), Image.Resampling.BILINEAR)
    vector = np.asarray(small, dtype=float).ravel()
    return vector / np.linalg.norm(vector)


def classify(a, b, minimum=.75, margin=.08):
    """Return one-based source indices in destination order, or None for review."""
    if len(a) != len(b) or len(a) < 2:
        return None
    vectors = [descriptor(crop) for crop in a+b]
    if any(v is None for v in vectors):
        return None
    similarity = np.array(vectors[len(a):]) @ np.array(vectors[:len(a)]).T
    order = similarity.argmax(axis=1)
    for scores in (similarity, similarity.T):
        runner_up, best = np.sort(scores, axis=1)[:, -2:].T
        if np.any(best < minimum) or np.any(best - runner_up < margin):
            return None
    if not np.array_equal(similarity.argmax(axis=0)[order], np.arange(len(a))):
        return None
    return tuple(int(i)+1 for i in order)


# One-based source slot for each destination, read from the originals before scoring.
CASES = [
    ("Penske", 0, 1, (1, 2, 3, 4)),
    ("Penske", 0, 2, (1, 3, 2, 4)),
    ("Penske", 1, 3, (1, 3, 2, 4)),
    ("Penske", 2, 3, (1, 2, 3, 4)),
    ("DSG20", 0, 1, (1, 2, 3, 4, 5, 6, 7)),
    ("DSG21", 0, 1, (1, 2, 3, 4, 5, 6, 7)),
    ("Glow", 0, 1, (2, 1, 3, 8, 7, 4, 6, 5, 9, 11, 10)),
    ("Clearwater", 0, 1, (1, 2, 6, 3, 5, 4, 7, 9, 10, 8, 11)),
]


def outcome(result, expected):
    if result is None:
        return "abstain"
    return "correct" if result == expected else "wrong"


def main():
    digest = sha256(b"".join(source_page(name)[1] for name in PAGES)).hexdigest()
    if digest != "eba51503ec2f043708d806e259586adee8f5627a9ab234d9fc82253a056e8cb7":
        raise ValueError("Review slot coordinates against changed images")
    original = {name: load(name) for name in PAGES}
    for name, i, j, expected in CASES:
        a, b = original[name][i], original[name][j]
        result = classify(a, b)
        print(name, i, j, result, outcome(result, expected))
    for dx, dy in [(0, 0), (-2, 0), (2, 0), (-4, 0), (4, 0), (0, -2), (0, 2)]:
        moved = {name: load(name, dx, dy) for name in PAGES}
        print("shift", dx, dy, Counter(outcome(classify(original[name][i], moved[name][j]), expected)
                                        for name, i, j, expected in CASES))
    for scale in (.75, .5):
        results = Counter()
        for name, i, j, expected in CASES:
            smaller = [im.resize((round(im.width*scale), round(im.height*scale))) for im in original[name][j]]
            results[outcome(classify(original[name][i], smaller), expected)] += 1
        print("scale", scale, results)
    print("DSG20 to DSG21", Counter(outcome(classify(a, b), (1, 2, 4, 5, 7, 6, 3))
                                  for a in original["DSG20"] for b in original["DSG21"]))

    controls = defaultdict(Counter)
    for name, (a, *_) in original.items():
        blocked = {"blank": [Image.new("RGB", a[0].size, "white")] + a[1:],
                   "duplicate": [a[1]] + a[1:], "missing": a[1:],
                   "foreign": [original["Penske" if name != "Penske" else "Glow"][0][0]] + a[1:]}
        for defect, b in blocked.items():
            controls[defect]["abstain" if classify(a, b) is None else "accepted"] += 1
        for change, b, order in [
            ("intact", a, list(range(1, len(a)+1))),
            ("swap", [a[1], a[0]] + a[2:], [2, 1] + list(range(3, len(a)+1)))
        ]:
            controls[change][outcome(classify(a, b), tuple(order))] += 1
    print(dict(controls))

    # Post hoc correction for the note to the right of the third logo in both rows.
    for trim in range(1, 9):
        crops = [[im if k != 3 else im.crop((trim, 0, im.width, im.height))
                  for k, im in enumerate(row)] for row in original["Glow"]]
        print("Glow trim", trim, classify(*crops))


if __name__ == "__main__":
    main()
