"""Offline raster audit specific to IHS C3 image 4. Pixel errors use source resolution.

Usage: python -m scripts.ihs_geometry source.jpg candidate.png
rgb is Euclidean distance in 8-bit sRGB. A missing or reordered bar invalidates
the aggregate. Geometry cannot verify the underlying forecasts or their units.
"""
import argparse
import json

import numpy as np
from PIL import Image

PANELS = {
    "revenue": (50,180,660,335),
    "ebitda": (671,180,1290,335),
    "ebitdaal": (50,444,660,600),
    "ufcf": (671,444,1290,600),
}


def raster(source):
    if isinstance(source, Image.Image):
        return np.asarray(source.convert("RGB"))
    with Image.open(source) as image:
        return np.asarray(image.convert("RGB"))


def intervals(mask):
    return np.flatnonzero(np.diff(np.r_[False,mask,False])).reshape(-1,2)


def bars(image, window, source_shape):
    h,w = image.shape[:2]
    sy,sx = source_shape[0]/h, source_shape[1]/w
    x0,y0,x1,y1 = np.rint(np.array(window)*[w/1333,h/749,w/1333,h/749]).astype(int)
    crop = image[y0:y1,x0:x1]
    r,g,b = crop.astype(int).transpose(2,0,1)
    green = (g-r > 25) & (g-b > 10) & (g > 65) & (g < 210)
    gray = (np.ptp(crop, axis=2) < 18) & (g > 65) & (g < 205)
    result = []
    for label,mask in (("green",green),("gray",gray)):
        # Require a contiguous vertical run to reject labels and gridlines.
        length = max(2, round(h*28/749))
        sums = np.cumsum(np.pad(mask, ((1,0),(0,0))), axis=0)
        columns = (sums[length:]-sums[:-length] == length).any(axis=0)
        for left,right in intervals(columns):
            if right-left < w*5/1333:
                continue
            filled = mask[:,left:right].mean(axis=1) >= .65
            spans = [(a,z) for a,z in intervals(filled) if z-a >= length]
            for top,bottom in spans:
                color = np.median(crop[top:bottom,left:right],axis=(0,1))
                result.append(dict(series=label,x=(x0+(left+right)/2)*sx,width=(right-left)*sx,
                                   baseline=(y0+bottom)*sy,height=(bottom-top)*sy,rgb=color.tolist()))
    return sorted(result,key=lambda r:r["x"])


def valid(rows):
    return [r["series"] for r in rows] == ["green","gray"]*6


def gaps(rows):
    return [b["x"]-a["x"]-(a["width"]+b["width"])/2 for a,b in zip(rows[::2],rows[1::2])]


def compare(source, candidate):
    a,b = raster(source),raster(candidate)
    panels = {}
    for key,window in PANELS.items():
        reference = bars(a,window,a.shape)
        if not valid(reference):
            raise ValueError(f"Reference must have six green/gray pairs in {key}")
        rows = bars(b,window,a.shape)
        counts = {s:sum(r["series"] == s for r in rows) for s in ("green","gray")}
        panel = panels[key] = dict(counts=counts,ordered=valid(rows),reference=reference,candidate=rows)
        if not valid(rows):
            continue
        errors = {k: np.abs([v[k]-u[k] for u,v in zip(reference,rows)])
                  for k in ("x","width","baseline","height")}
        errors["rgb"] = np.linalg.norm(np.subtract([v["rgb"] for v in rows],
                                                   [u["rgb"] for u in reference]),axis=1)
        errors["gap"] = np.abs(np.subtract(gaps(rows),gaps(reference)))
        panel["mae"] = {k:float(v.mean()) for k,v in errors.items()}
        panel["max"] = {k:float(v.max()) for k,v in errors.items()}
    complete = all(p["ordered"] for p in panels.values())
    mae = {k:sum(p["mae"][k] for p in panels.values())/4
           for k in panels["revenue"]["mae"]} if complete else None
    return dict(complete=complete,bars=sum(len(p["candidate"]) for p in panels.values()),
                aspect_ratio_change=b.shape[1]*a.shape[0]/(b.shape[0]*a.shape[1])-1,
                mae=mae,panels=panels)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("candidate")
    args = parser.parse_args()
    print(json.dumps(compare(args.source,args.candidate),indent=2))
