"""Cross-issuer ablation of word, image and blended retrieval on public exhibits."""
import json
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.multiclass import OneVsRestClassifier

from scripts.atlas_pixels import OUT, ROOT, FORMS, classify, model, scores


def predict(train, test, texts, x, y):
    words = TfidfVectorizer(min_df=3, sublinear_tf=True, ngram_range=(1, 2),
                            token_pattern=r'(?u)\b[a-z]{2,}\b')
    classifier = OneVsRestClassifier(LogisticRegression(C=12, solver='liblinear'), n_jobs=1)
    classifier.fit(words.fit_transform(texts[train]), y[train])
    word = classifier.predict_proba(words.transform(texts[test]))
    pixel = scores(model(x[train], y[train]), x[test])
    pixel[:,1] = scores(model(x[train,64:], y[train]), x[test,64:])[:,1]
    return np.stack([word, pixel, (word+pixel)/2])


def export(names, preds, train):
    word, pixel, blend = preds
    candidates = {}
    for form, mask in [
        ('Time series', (blend[:,0] >= .5) & (pixel[:,0] < .5)),
        ('Range chart', word[:,2] >= .4),
        ('Sensitivity analysis', word[:,4] >= .6),
    ]:
        for name in names[~train & mask]:
            candidates.setdefault(str(name), []).append(form)
    (OUT/'fusion.json').write_text(json.dumps(candidates, indent=2))
    print(len(candidates), 'candidate files')


def run():
    cache = np.load(OUT / 'pixel-features.npz')
    names, x = cache['paths'], cache['features']
    data = json.loads((OUT/'text.json').read_text())
    texts = np.array([data.get(path, '') for path in names], dtype=object)
    issuers = {b['accession']: b['cik'] for b in
               map(json.loads, (ROOT/'manifest.jsonl').read_text().splitlines())}
    tags = [Path(path).with_suffix('.json') for path in names]
    train = np.array([p.exists() for p in tags])
    labels = [classify(json.loads(p.read_text())['chart_types']) if p.exists() else [] for p in tags]
    y = np.array([[f in fs for f in FORMS] for fs in labels])
    groups = [issuers[p.parent.parent.name] for p in tags if p.exists()]
    preds = np.zeros((3, *y.shape))
    indexes = np.flatnonzero(train)
    for a, b in GroupKFold(6).split(indexes, groups=groups):
        preds[:,indexes[b]] = predict(indexes[a], indexes[b], texts, x, y)
    preds[:,~train] = predict(indexes, ~train, texts, x, y)
    export(names, preds, train)
    for title, result in zip(['word', 'pixel', 'blend'], preds):
        print(title)
        for f, actual, pred in zip(FORMS, y[train].T, result[train].T):
            print(f, *(f'{actual[pred>=t].sum()}/{(pred>=t).sum()}'
                       for t in (.3, .4, .5, .6, .7, .8)))


if __name__ == '__main__':
    run()
