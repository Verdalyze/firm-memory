"""Fit a common text style to alternating table rows and verify on untouched rows."""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

BASE = Path("corpus/research/rebuild")
ROOT = Path("corpus/research/typefit")
DX = np.arange(-6, 7)
DY = np.arange(-2, 3)


def read(path):
    return np.asarray(Image.open(path).convert("L"), dtype=np.float32)


def glyph(a):
    ink = np.maximum(0, np.median(a, axis=(-1,-2), keepdims=True) - a - 7)
    norm = np.sqrt(np.sum(ink**2, axis=(-1,-2), keepdims=True))
    return ink / np.maximum(norm, 1)


def cell(a, r, top=0):
    mid = round(r["y"] + r["h"]/2) - top
    left, right = round(r["x"]), round(r["x"] + r["w"])
    return glyph(a[...,mid-6:mid+6,left:right])


def estimate(target, images, cells, top):
    costs = np.empty((len(cells),len(images),len(DY),len(DX)))
    for i,r in enumerate(cells):
        ref = cell(target,r)
        candidate = cell(images,r,top)
        for j,y in enumerate(DY):
            shifted = np.roll(candidate,y,axis=1)
            for k,x in enumerate(DX):
                costs[i,:,j,k] = 1-(np.roll(shifted,x,axis=2)*ref).sum(axis=(1,2))
    return costs


def choose(costs,default,mode):
    loss = costs.mean(axis=0)
    if mode in ["font","base"]:
        dx,dy = [0]*len(loss),0
        index = int(loss[:,:,2,6].mean(axis=0).argmin()) if mode=="font" else default
    else:
        # Average over rows before selecting the horizontal shift of each column.
        per_face = loss.min(axis=3).mean(axis=0)
        index = default if mode=="position" else int(per_face.min(axis=1).argmin())
        j = int(per_face[index].argmin())
        dy = int(DY[j])
        dx = DX[loss[:,index,j,:].argmin(axis=1)].tolist()
    return dict(index=index,dx=dx,dy=dy)


def fit(root,d,target):
    images = np.stack([read(root/f"{i}.png") for i in range(len(d["options"]))])
    cells = d["data"]
    cols = 1+max(r["col"] for r in cells)
    default = 9 if cells[0]["size"]=="9.5px" else 0
    train = [r for r in cells if r["row"]%2==0]
    costs = estimate(target,images,train,d["clip"]["y"])
    costs = costs.reshape(-1,cols,*costs.shape[1:])
    fits = {mode:choose(costs,default,mode) for mode in ["base","font","position","joint"]}
    votes = [choose(c[None],default,"joint")["index"] for c in costs]
    winner = Counter(votes).most_common(1)[0][0]
    fits["vote"] = choose(costs,winner,"position")
    (root/"fits.json").write_text(json.dumps(fits,indent=2))


def verify(root,d,target):
    cells = d["data"]
    for mode,fit in json.loads((root/"fits.json").read_text()).items():
        a = read(root/(mode+".png"))
        errors = [1-(cell(target,r)*cell(a,r)).sum() for r in cells if r["row"]%2]
        print(root.name,mode,len(errors),round(float(np.mean(errors)),4),d["options"][fit["index"]],fit["dx"],fit["dy"])


if __name__ == "__main__":
    for path in sorted(ROOT.glob("*/cases.json")):
        data = json.loads(path.read_text())
        ref = read(BASE/data["folder"]/"reference.png")
        (verify if "verify" in sys.argv else fit)(path.parent,data,ref)
