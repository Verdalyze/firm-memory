"""Exploratory pixel-only transfer from a complete public Soho exhibit."""
import hashlib
from collections import Counter
from contextlib import redirect_stdout
from statistics import mean

import numpy as np
from PIL import Image

from research_visual_retrieval import ROOT

SOURCE = ROOT / "0001140361-25-035726/ny20055352x2_ex16-cii"
ARCHIVE = "5e2ff451ec6816cb9ae20b51ba46f270f5bca9319f7f4dc781573fc66a425536"
FLAGS = "9966489418344423a947c67de92300e1243f56ab2a690782d8228f376f2643b6"


def band(path):
    with Image.open(path) as im:
        w, h = im.size
        return np.asarray(im.crop((0, int(h*.25), w, int(h*.63))).convert("L"))


def votes(gray):
    cols = np.flatnonzero((gray < 246).mean(axis=0) > .95)
    bins = np.rint(cols * 400 / gray.shape[1]).astype(int)
    return set(bins[(bins >= 60) & (bins <= 340)].tolist())


def detect(gray, anchor):
    xs = [x for x in votes(gray) if abs(x-anchor) <= 12]
    if not xs:
        return False, False, False, False
    w = gray.shape[1]
    # Allow an exposed rule or the leading edge of a shaded exhibit.
    gap = any((gray[:, int((x-6)*w/400):int((x-2)*w/400)] < 246).mean() < .10
              for x in xs) if w >= 100 else False
    # Count distinct bands of ink to reject title-only and empty panels.
    strip = gray[:, int(.04*w):int((anchor-12)*w/400)]
    rows = (strip < 180).mean(axis=1) >= .04 if strip.size else np.array([])
    lines = np.count_nonzero(np.diff(rows.astype(int), prepend=0) == 1) >= 6
    return True, gap, lines, gap and lines


def verify_order(pages, digest):
    if hashlib.sha256(b"".join(pages)).hexdigest() != digest:
        raise ValueError("Image order changed. Recheck the audit against the originals.")


def audit(images, predictions, anchor):
    # Load both label sets only after fitting and prediction.
    from divider_transfer import MARKS, sample

    with redirect_stdout(None):
        paths, issuers = sample()
    sample_ids = range(2, len(paths))
    for x in (anchor-40, 100, anchor+40):
        print("control", x, "sample IDs",
              [i for i in sample_ids if detect(band(paths[i]), x)[-1]])
    target = {i for i, (side, start, x, end) in MARKS.items()
              if i in sample_ids and side == "L" and .20 <= (x-start)/(end-start) <= .26}
    flags = [path for path, row in predictions.items() if row[0]]
    verify_order([images[p] for p in flags], FLAGS)

    # Secondary visual review of baseline flags. A broader role than the width labels.
    commentary = {29, 30, 31, 32, 36, 37, *range(40, 48), *range(50, 54),
                  172, 173, 184, 188, 190, 193, 195, 196, 199, 201, 202, 203,
                  255, 258, 261, 263}
    groups = {}
    for i, p in enumerate(flags):
        cik = issuers[p.parent.parent.name]
        if cik != issuers[SOURCE.parent.name]:
            groups.setdefault(cik, set()).add(i)
    external = set.union(*groups.values())
    for i, p in enumerate(flags):
        print(i, "".join(str(int(x)) for x in predictions[p]), p)
    for arm, name in enumerate(("raw", "gap", "lines", "both")):
        selected = {i for i in sample_ids if predictions[paths[i]][arm]}
        print(name, "source controls", [predictions[p][arm] for p in paths[:2]])
        print(name, "prior sample", sorted(selected), "FP", sorted(selected-target),
              "FN", sorted(target-selected))
        hits = {i for i in external if predictions[flags[i]][arm]}
        for cik, ids in groups.items():
            print(name, cik, "usable / selected / usable at baseline",
                  len(hits & ids & commentary), len(ids & hits), len(ids & commentary))
        print(name, "usable", len(hits & commentary), "/", len(hits),
              "mean errors per flagged issuer", mean(len(ids & (hits ^ commentary))
                                                     for ids in groups.values()))
        print("FP", sorted(hits-commentary) if arm else len(hits-commentary),
              "lost", sorted(commentary-hits))


if __name__ == "__main__":
    images = {}
    seen = set()
    for record in sorted(ROOT.glob("*/*/*.json")):
        path = record.with_suffix(".jpg")
        key = hashlib.sha256(path.read_bytes()).digest()
        if key not in seen:
            images[path] = key
            seen.add(key)
    verify_order(images.values(), ARCHIVE)
    book = [path for path in images if path.parent == SOURCE]
    counts = Counter(x for path in book for x in sorted(votes(band(path))))
    anchor = counts.most_common(1)[0][0]
    print(len(images), "images", len(book), "source", counts.most_common(3))
    predictions = {p: detect(band(p), anchor) for p in images}
    audit(images, predictions, anchor)
