"""Compare evidence for ordinary tables on public EDGAR images with held-out issuers."""
import json
from pathlib import Path
import re

OUT = Path("corpus/research/atlas")


def text_features(text):
    words = text.split()
    numbers = re.findall(r'(?<!\w)\d[\d,]*(?:\.\d+)?(?:%|x)?(?!\w)', text)
    return [len(numbers), len(numbers)/max(1, len(words)), len(words),
            text.count('$'), text.count('%'), text.count('('), text.count('.'),
            len(set(numbers)), sum('.' in n for n in numbers)]


def table_paths(rows, scores, cutoff):
    return [r['image'] for r, s in zip(rows, scores, strict=True)
            if not r['annotated'] and r['collection']=='Deal books' and s >= cutoff]


def alignment(path):
    import cv2
    import numpy as np
    frame = cv2.imread(path, cv2.IMREAD_REDUCED_GRAYSCALE_2)
    mask = cv2.resize(frame, (900, 675))[80:610,18:-18] < 165
    features = []
    for width in (4, 10):
        merged = cv2.dilate(mask.astype('uint8'), np.ones((1,width), np.uint8))
        stats = cv2.connectedComponentsWithStats(merged)[2][1:]
        x, y, w, h, area = stats.T
        ok = (w >= 8) & (w < 160) & (h >= 4) & (h < 19)
        features.append(ok.sum())
        for v in (x, x+w, x+w//2, y+h, y+h//2):
            counts = np.bincount(v[ok]//4, minlength=1)
            features.extend([counts.max(), (counts>=4).sum(), (counts>=8).sum(),
                             counts[counts>=4].sum()/max(1,len(v[ok]))])
        # Number of baselines with several cells also sharing vertical guides.
        for edge in (x,x+w,x+w//2):
            a = edge[ok]//4
            b = (y+h)[ok]//4
            repeat = np.bincount(a)[a] >= 4
            row = np.bincount(b[repeat], minlength=1)
            features.extend([row.max(), (row>=3).sum(), (row>=5).sum()])
    return features


def run():
    from concurrent.futures import ThreadPoolExecutor
    import cv2
    import numpy as np
    from sklearn.model_selection import GroupKFold
    from scripts.visual_atlas import index
    from scripts.atlas_pixels import model

    cv2.setNumThreads(1)
    rows = sorted([r for r in index(Path('corpus')) if r['collection']=='Deal books'],
                  key=lambda r:r['image'])
    paths = [r['image'] for r in rows]
    cache = OUT/'table-features.npz'
    if cache.exists() and np.array_equal(np.load(cache)['paths'],paths):
        align = np.load(cache)['features']
    else:
        with ThreadPoolExecutor(6) as pool:
            align = np.array(list(pool.map(alignment, paths)))
        np.savez(cache, paths=paths, features=align)
    old = np.load(OUT/'pixel-features.npz')
    lookup = dict(zip(old['paths'],old['features']))
    pixels = np.array([lookup[p] for p in paths])
    counts = np.array([text_features(r.get('body','')) for r in rows])
    train = np.flatnonzero([r['annotated'] for r in rows])
    from scripts.research_visual_census import families
    y = np.array(['table' in families(r['tags']) for r in rows])
    groups = [rows[i]['cik'] for i in train]
    print(len(train), y[train].sum(),flush=True)
    results = {}
    for label, x in [('counts',counts),('alignment',align),('pixels',pixels),
                     ('combined',np.hstack([counts,align,pixels]))]:
        pred = np.zeros(len(rows))
        for a,b in GroupKFold(6).split(train,groups=groups):
            ix = train[a]
            pred[train[b]] = model(x[ix],y[ix]).predict_proba(x[train[b]])[:,1]
        print(label, *(f'{y[pred>=t].sum()}/{(pred>=t).sum()}' for t in [.6,.7,.8,.85,.9,.95]),flush=True)
        ix = np.flatnonzero([not r['annotated'] for r in rows])
        pred[ix] = model(x[train],y[train]).predict_proba(x[ix])[:,1]
        results[label] = pred
    np.savez(OUT/'table-study.npz', paths=paths, train=train, y=y, **results)
    pred = results['combined']
    cutoff = .85
    candidates = table_paths(rows, pred, cutoff)
    (OUT/'tables.json').write_text(json.dumps(candidates, indent=2))
    print(len(candidates), 'new table candidates')

    rng = np.random.default_rng(20261221)
    positive = ix[pred[ix] >= cutoff]
    negative = ix[pred[ix] < cutoff]
    if len(positive) >= 36 and len(negative) >= 12:
        sample = np.r_[rng.choice(positive, 36, replace=False), rng.choice(negative, 12, replace=False)]
        rng.shuffle(sample)
        for k in range(3):
            images = [cv2.resize(cv2.imread(paths[i]), (332,234), interpolation=cv2.INTER_AREA)
                      for i in sample[k*16:(k+1)*16]]
            sheet = np.vstack([np.hstack(images[i:i+4]) for i in range(0,16,4)])
            cv2.imwrite(str(OUT/f'table-audit-{k}.jpg'), sheet)
        print('Below cutoff positions', (1+np.flatnonzero(pred[sample]<cutoff)).tolist())


if __name__ == "__main__":
    run()
