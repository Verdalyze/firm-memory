"""Offline retrieval test. Use the local NumPy runtime, one split per invocation."""
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

from research_depth import BASE, SINGLE, anchors, estimate

OUT = Path("corpus/research/fusion")
SIZE, BUDGET = 2000, 12
CONCEPTS = {
    "price": r"share price|stock price|per[ -]share|price per|offer|consideration",
    "premium": r"premium|premia|unaffected",
    "target": r"price target|target price|research analyst|analyst target",
    "discount": r"discount rate|wacc|weighted average cost|cost of equity",
    "growth": r"growth|perpetuity",
    "multiple": r"multiple|ebitda|ev ?/|av ?/",
    "cashflow": r"cash flow|dcf|ufcf|terminal",
    "balance": r"net debt|total debt|cash and cash equivalents|fully diluted|outstanding",
    "stat": r"median|mean|average|quartile|percentile",
    "precedent": r"precedent|selected transaction|comparable transaction",
    "peer": r"peer|comparable compan|selected compan|trading compan",
    "dividend": r"dividend|distribution per",
}
TOPICS = {
    "dcf": "discounted cash flow terminal value discount rates perpetuity growth cost capital projections ebitda implied",
    "precedent": "precedent selected transactions comparable multiples ebitda premiums premia acquisition enterprise announced implied",
    "trading": "trading public comparable selected companies peer multiples ebitda enterprise estimates implied",
    "dividend": "dividend discount distributions terminal value equity projections implied",
    "premium": "premiums premia paid transactions unaffected prices trading selected closing implied",
}
GENERAL = "implied value range analysis selected companies transactions discounted cash flow trading multiples share prices premium"
ALIASES = {"keefe, bruyette & woods": "kbw", "bank of america": "bofa securities", "center view partners": "centerview"}
STOP = set("for with from that the this any their were such have will would are has not and may had into shall been its which was other upon than all under".split())
METHODS = ["keywords", "bm25", "lsa", "fusion", "adviser"]
PATTERNS = {name: re.compile(pat, re.I) for name, pat in CONCEPTS.items()}


def tokens(text):
    return [w for w in re.findall("[a-z]{3,}", text.lower()) if w not in STOP]


def concepts(text):
    return {k for k, pat in PATTERNS.items() if pat.search(text)}


def context(text):
    """Use only explicit unit tokens for location-sensitive concept checks."""
    pairs = set()
    for m in SINGLE.finditer(text):
        window = text[max(0, m.start()-200):m.end()+200]
        pairs.update((value, c) for value in anchors(m.group()) for c in concepts(window))
    return pairs


def normalize(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-10)


def rr(scores):
    order = np.argsort(-scores, kind="stable")
    return 1 / (20 + np.argsort(order) + 1)


def index(proxy):
    blocks = [proxy[i:i+SIZE] for i in range(0, len(proxy)-SIZE+1, SIZE)]
    counts = [Counter(tokens(block)) for block in blocks]
    df = Counter(word for doc in counts for word in doc)
    vocab = {word: i for i, (word, freq) in enumerate(df.most_common(4096)) if freq >= 2}
    tf = np.zeros((len(blocks), len(vocab)), dtype=np.float32)
    for row, doc in enumerate(counts):
        for word, count in doc.items():
            if word in vocab:
                tf[row, vocab[word]] = count
    freq = (tf > 0).sum(0)
    bm_idf = np.log1p((len(blocks)-freq+.5)/(freq+.5))
    length = tf.sum(1, keepdims=True)
    bm = bm_idf * tf * 2.2/(tf + 1.2*(.25+.75*length/length.mean()))
    idf = np.log((1+len(blocks))/(1+freq)) + 1
    x = normalize(np.log1p(tf)*idf).astype(np.float32)
    # Randomized truncated SVD with oversampling and two power iterations.
    rng = np.random.default_rng(0)
    y = x @ rng.standard_normal((x.shape[1], 60), dtype=np.float32)
    for _ in range(2):
        q = np.linalg.qr(y, mode="reduced")[0]
        y = x @ (x.T @ q)
    q = np.linalg.qr(y, mode="reduced")[0]
    basis = np.linalg.svd(q.T @ x, full_matrices=False)[2][:48].T
    lsa = normalize(x @ basis)
    values = [anchors(b) for b in blocks]

    def rank(kind, bank):
        topic = next((v for k, v in TOPICS.items() if k in kind.lower()), GENERAL)
        bank = (bank or "").lower()
        adviser = set(tokens(ALIASES.get(bank, bank))) - {"partners", "securities", "company", "llc"}
        words = set(tokens(topic)) | adviser
        ids = [vocab[w] for w in sorted(words) if w in vocab]
        keywords = (tf[:, ids] > 0).sum(1)
        lexical = bm[:, ids].sum(1)
        latent = lsa @ normalize((idf[ids, None]*basis[ids]).sum(0))
        fusion = rr(lexical) + rr(latent)
        # Reward local evidence of the adviser and proximity to financial tables.
        mentions = np.array([len(adviser.intersection(d)) for d in counts])
        nearby = np.convolve(mentions, [1, 2, 1], mode="same")
        signal = np.log1p([len(v) for v in values]) + np.log1p(nearby) + np.log1p(keywords)
        scores = [keywords, lexical, latent, fusion, fusion + rr(signal)]
        return {method: np.argsort(-score, kind="stable")[:BUDGET].tolist()
                for method, score in zip(METHODS, scores, strict=True)}
    return blocks, values, rank


def benchmark(sample):
    ids = (BASE / f"set-{sample}.txt").read_text().splitlines()
    tasks = [json.loads((BASE/"tasks"/(tid+".json")).read_text()) for tid in ids]
    assert all(t["approved"] for t in tasks)
    queries = {(t["slide_type"], t["bank"]) for t in tasks}
    archive = {}
    for deal in sorted({t["accession"] for t in tasks}):
        proxy = (Path("corpus/edgar")/deal/"proxy.txt").read_text()
        blocks, values, rank = index(proxy)
        ranked = {q: rank(*q) for q in sorted(queries, key=str)}
        needed = {i for methods in ranked.values() for picked in methods.values() for i in picked}
        archive[deal] = proxy, values, {i: context(blocks[i]) for i in needed}, ranked
    rows = []
    for task in tasks:
        deal, excerpt = task["accession"], task["facts"]
        query = (task["slide_type"], task["bank"])
        proxy = archive[deal][0]
        assert proxy.count(excerpt) == 1
        start = proxy.index(excerpt)
        end = start + len(excerpt)
        gold = anchors(excerpt)
        pairs = context(excerpt)
        targets, contextual = set(), set()
        for item in task["rubric"]:
            a = anchors(item)
            if a and a <= gold:
                targets.update(a)
                contextual.update((v, c) for v in a for c in concepts(item) if (v, c) in pairs)
        assert targets
        row = dict(deal=deal, id=task["id"], count=len(targets), pairs=len(contextual), offsets={}, outside={})
        overlap = {}
        for i in range(start//SIZE, (end-1)//SIZE+1):
            part = proxy[max(start, i*SIZE):min(end, (i+1)*SIZE)]
            overlap[i] = len(part), anchors(part), context(part)
        controls = defaultdict(list)
        for donor, (_, values, nearby, ranked) in archive.items():
            for method, picked in ranked[query].items():
                assert len(set(picked)) == BUDGET
                raw = targets & set().union(*(values[i] for i in picked))
                local = contextual & set().union(*(nearby[i] for i in picked))
                if donor != deal:
                    controls[method+"_wrong"].append(len(raw)/len(targets))
                    if contextual:
                        controls[method+"_wrong_context"].append(len(local)/len(contextual))
                    continue
                spans = [overlap[i] for i in picked if i in overlap]
                supported = targets & set().union(*(v for _, v, _ in spans))
                matched = contextual & set().union(*(p for _, _, p in spans))
                row["offsets"][method] = [i*SIZE for i in picked]
                row["outside"][method] = sorted(raw-supported)
                row[method+"_raw"] = len(raw)/len(targets)
                row[method+"_source"] = len(supported)/len(targets)
                row[method+"_precision"] = sum(n for n, _, _ in spans)/(BUDGET*SIZE)
                if contextual:
                    row[method+"_context"] = len(matched)/len(contextual)
                    row[method+"_local"] = len(local)/len(contextual)
        row.update({k: mean(v) for k, v in controls.items()})
        for method in ("fusion", "adviser"):
            for key in ("source", "context"):
                if "bm25_"+key in row:
                    row[method+"_delta_"+key] = row[method+"_"+key] - row["bm25_"+key]
        rows.append(row)
    keys = sorted({k for r in rows for k, v in r.items() if isinstance(v, float)})
    stats = {k: estimate(rows, k) for k in keys}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/f"{sample}.json").write_text(json.dumps(dict(stats=stats, rows=rows), indent=2))
    print(sample, sum(r["count"] for r in rows), sum(r["pairs"] for r in rows), stats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("sample", choices=["r", "a"])
    benchmark(parser.parse_args().sample)
