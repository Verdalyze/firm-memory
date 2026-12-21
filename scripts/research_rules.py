"""Measure how well table rules survive image resampling in filed exhibits."""
from io import BytesIO
from pathlib import Path
import json

import numpy as np
from PIL import Image

ROOT = Path("corpus/bench")


def rules(image, pooled):
    a = np.asarray(image.convert("L"), dtype=float)
    # A stroke can straddle two rows when exported at fractional coordinates.
    span = 2 if pooled else 1
    values = np.minimum(a[:-2*span], a[2*span:]) - a[span:-span]
    strength = (values > (42 if pooled else 72)).mean(axis=1)
    hits = np.flatnonzero(strength >= .40)
    groups = np.split(hits, np.flatnonzero(np.diff(hits) > 1) + 1)
    return [int(g[np.argmax(strength[g])])+span for g in groups if len(g)]


def match(original, found, tolerance=2):
    i = count = 0
    for y in found:
        while i < len(original) and original[i] < y-tolerance:
            i += 1
        if i < len(original) and original[i] <= y+tolerance:
            i += 1
            count += 1
    return count, len(found), len(original)


def score(totals):
    n, p, r = totals
    return [round(n / k, 3) if k else None for k in (p, r)]


def ink(a,b):
    def channel(im, width):
        return np.array(im.convert("L").resize((width,round(width*17/22)), Image.Resampling.BOX)).flatten()
    return [round(float(np.corrcoef(channel(a,w),channel(b,w))[0,1]),3) for w in (66,264,1056)]


def main():
    for name in ("a","r"):
        ids = (ROOT/f"set-{name}.txt").read_text().splitlines()
        totals = np.zeros((2,2,3),int)
        pages = np.zeros(2,int)
        results = {}
        for tid in ids:
            data = json.loads((ROOT/"tasks"/(tid+".json")).read_text())
            im = Image.open(Path("corpus")/data["slide"]).convert("RGB")
            buf = BytesIO()
            im.save(buf, "JPEG", quality=55)
            jpeg = Image.open(buf)
            small = im.resize(tuple(round(x*.65) for x in im.size)).resize(im.size)
            results[tid] = []
            for i in range(2):
                lines = rules(im,i)
                pages[i] += bool(lines)
                results[tid].append(lines)
                for j,image in enumerate([jpeg,small]):
                    totals[i,j] += match(lines,rules(image,i))
        print(name,len(ids),pages,totals.tolist(),[[score(x) for x in row] for row in totals])
        out = Path("corpus/research/rebuild")
        out.mkdir(parents=True,exist_ok=True)
        (out/f"rules-{name}.json").write_text(json.dumps(results))


if __name__ == "__main__":
    assert match([10,20],[8,11,24]) == (1,3,2)
    main()
