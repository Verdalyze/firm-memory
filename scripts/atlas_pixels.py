"""Offline image-only candidates for public exhibits. See the atlas pixel study."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import cv2
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.model_selection import GroupKFold

from scripts.visual_atlas import classify

ROOT = Path("corpus/edgar")
OUT = Path("corpus/research/atlas")
FORMS = ["Time series", "Bars", "Range chart", "Stacked bars", "Sensitivity analysis",
         "Peer table", "Share of total", "Operating table"]


def features(image):
    crop = cv2.resize(image, (640, 480), interpolation=cv2.INTER_AREA)[65:440, 16:-16]
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    color = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)[:, :, 1]
    layout = []
    shapes = []
    for binary in (gray < 184, color > 60):
        mask = binary.astype(np.uint8)
        layout.extend(cv2.resize(mask.astype('f'), (6, 4), interpolation=cv2.INTER_AREA).ravel())
        for axis in (0, 1):
            projection = mask.mean(axis=axis)
            layout.extend([projection.mean(), projection.std(), projection.max(),
                           np.abs(np.diff(projection)).mean()])
        for kernel in ((15, 1), (1, 15), (4, 4), (1, 1)):
            opened = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones(kernel, np.uint8))
            _, _, stats, _ = cv2.connectedComponentsWithStats(opened)
            area = stats[1:, cv2.CC_STAT_AREA]
            for condition in (area > 25, area > 150, area > 800):
                rows = stats[1:][condition]
                shapes.append(len(rows))
                if len(rows):
                    x, y, w, h, a = rows.T
                    shapes.extend([w.max(), h.max(), a.max(), np.max(w*h),
                                   np.max(w*h/a), np.mean(a/(w*h))])
                    for values in (x, y, w, h, x+w, y+h):
                        shapes.append(np.bincount(values//3).max())
                else:
                    shapes.extend([0]*12)
    return np.array(layout + shapes, dtype=np.float32)


def read(path):
    return features(cv2.imread(str(path)))


def model(x, y):
    return ExtraTreesClassifier(n_estimators=160, n_jobs=6, random_state=42).fit(x, y)


def scores(fit, x):
    return np.column_stack([p[:, -1] if p.shape[1] > 1 else np.zeros(len(p))
                            for p in fit.predict_proba(x)])


def run():
    cv2.setNumThreads(1)
    OUT.mkdir(parents=True, exist_ok=True)
    paths = sorted(ROOT.glob("*/*/*.jpg"))
    cache = OUT / "pixel-features.npz"
    names = np.array(list(map(str, paths)))
    if cache.exists() and np.array_equal(np.load(cache)["paths"], names):
        x = np.load(cache)["features"]
    else:
        with ThreadPoolExecutor(max_workers=8) as pool:
            x = np.stack(list(pool.map(read, paths)))
        np.savez(cache, paths=names, features=x)
    issuers = {b["accession"]: b["cik"] for b in
               map(json.loads, (ROOT/"manifest.jsonl").read_text().splitlines())}
    train = np.array([p.with_suffix(".json").exists() for p in paths])
    examples = [p for p, use in zip(paths, train) if use]
    groups = [issuers[p.parent.parent.name] for p in examples]
    labels = [classify(json.loads(p.with_suffix(".json").read_text())["chart_types"]) for p in examples]
    y = np.array([[f in fs for f in FORMS] for fs in labels])
    for title, subset in [('layout', x[train,:64]), ('shape', x[train,64:]), ('both', x[train])]:
        preds = np.zeros(y.shape)
        for a, b in GroupKFold(6).split(subset, y, groups):
            preds[b] = scores(model(subset[a], y[a]), subset[b])
        print(title, 'correct/accepted by cutoff')
        for f, actual, pred in zip(FORMS, y.T, preds.T):
            print(f, actual.sum(), *(f'{actual[pred>=t].sum()}/{(pred>=t).sum()}'
                                   for t in (.2, .3, .4, .5, .6, .7, .8)))
    # Coarse layout raised precision for series but lost good bar matches.
    probs = scores(model(x[train], y), x[~train])
    shape_probs = scores(model(x[train,64:], y), x[~train,64:])
    probs[:,1] = shape_probs[:,1]
    candidates = {}
    for path, (series, bars) in zip(names[~train], probs[:,:2]):
        forms = []
        if series >= .5:
            forms.append("Time series")
        if bars >= .7:
            forms.append("Bars")
        if forms:
            candidates[str(path)] = forms
    (OUT/"pixels.json").write_text(json.dumps(candidates, indent=2))
    print(len(candidates), "candidate pages")
    for name in ["Time series", "Bars"]:
        pool = [p for p, values in candidates.items() if name in values]
        if len(pool) >= 20:
            sample = np.random.default_rng(21).choice(pool, 20, replace=False)
            thumbs = [cv2.resize(cv2.imread(str(p)), (188, 133), interpolation=cv2.INTER_AREA)
                      for p in sample]
            sheet = np.vstack([np.hstack(thumbs[i:i+4]) for i in range(0, 20, 4)])
            cv2.imwrite(str(OUT/f"pixel-{name}.jpg"), sheet)


if __name__ == "__main__":
    run()
