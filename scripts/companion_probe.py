"""Offline development check on the manual operating_pairings ledger."""
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import NamedTuple

from operating_pairings import BOOKS

DROP = set("""a an the of with and as for on in or to by at from per into since
s cont d cornerstone oak cascade ihs pag pts prism ithaca ulysses
highly illustrative bridge timeline chart table""".split())
# Post hoc split, prompted by the errors on the two Clearwater comparisons.
PLAN_WORDS = {"forecast", "forecasts", "financial", "projections", "budget"}
INPUT_DIGEST = "2fcacd836e0e872c0f29e099257eebf9834c686bb027d410516424ed83d7f1e4"


class Page(NamedTuple):
    issuer: str
    number: int
    role: str
    words: set[str]
    pair: bool


def load(include_strips=False):
    root = Path("corpus/edgar")
    meta = {m["accession"]: m["cik"] for m in map(json.loads, (root / "manifest.jsonl").read_text().splitlines())}
    ciks, images, rows = set(), set(), []
    digest = hashlib.sha256()
    positive = {"metrics", "link", "repeat"}
    if include_strips:
        positive.add("strip")
    for issuer, source, groups in BOOKS:
        ciks.add(meta[source.split("/")[0]])
        packet = Path(f"corpus/research/operating-pairings/{issuer}.json").read_bytes()
        digest.update(packet)
        pages = json.loads(packet)["pages"]
        for role, labels in groups.items():
            for label, indices in labels.items():
                if label in {"redacted", "valuation"}:
                    continue
                for number in indices:
                    ref = pages[number - 1]
                    image = root / source / ref["image"]
                    assert number == ref["number"] and ref["sha256"] not in images
                    assert hashlib.sha256(image.read_bytes()).hexdigest() == ref["sha256"]
                    images.add(ref["sha256"])
                    title = json.loads(image.with_suffix(".json").read_text())["title"]
                    digest.update(json.dumps([issuer, number, title, role, label]).encode())
                    words = set(re.findall("[a-z]+", title.lower())) - DROP
                    rows.append(Page(issuer, number, role, words, label in positive))
    assert len(ciks) == len(BOOKS)
    if digest.hexdigest() != INPUT_DIGEST:
        raise ValueError(f"Different source packets, titles or labels: {digest.hexdigest()}")
    return rows


def rate(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row.issuer].append(row.pair)
    return mean(map(mean, groups.values()))


def role_key(q, heed_detail=True):
    if q.role == "operations" and q.words & PLAN_WORDS:
        if not heed_detail or not q.words & {"detail", "detailed"}:
            return "plan"
    return q.role


def predict(query, rows, heed_detail=True):
    pool = [r for r in rows if r.issuer != query.issuer]
    prior = rate(pool)
    role = rate([r for r in pool if r.role == query.role] or pool)
    key = role_key(query, heed_detail)
    split = rate([r for r in pool if role_key(r, heed_detail) == key] or pool)
    # One vote per issuer. Average tied pages before averaging tied issuers.
    matches = defaultdict(list)
    for r in pool:
        overlap = len(query.words & r.words)
        if overlap:
            matches[r.issuer].append((overlap / len(query.words | r.words), r.pair))
    votes = []
    for candidates in matches.values():
        best = max(candidates)[0]
        votes.append((best, mean(y for s, y in candidates if s == best)))
    cutoff = sorted(votes, reverse=True)[4][0] if len(votes) >= 5 else 0
    title = mean(y for s, y in votes if s >= cutoff) if votes else prior
    return {"prior": prior, "role": role, "title": title, "blend": (role + title) / 2,
            "split": split, "split_blend": (split + title) / 2}, len(votes)


def score(rows, *, other_adviser=False, heed_detail=True, verbose=False):
    by_issuer = defaultdict(list)
    hits = Counter()
    # Bumble's joint advisers are the only overlap between books.
    shared = {"Studios", "Accelerant"}
    for q in rows:
        pool = rows
        if other_adviser and q.issuer in shared | {"Bumble"}:
            exclude = shared if q.issuer == "Bumble" else {"Bumble"}
            pool = [r for r in rows if r.issuer not in exclude]
        p, n = predict(q, pool, heed_detail)
        hits[n] += 1
        by_issuer[q.issuer].append((q.pair, p))
        if verbose and q.role == "operations":
            print(q.issuer, q.number, role_key(q), int(q.pair), round(p["split"], 4))

    methods = list(p)
    losses = {}
    accuracy = {}
    if verbose:
        print(len(rows), "pages", sum(q.pair for q in rows), "paired", rate(rows), "title support", hits)
        print("issuer pairs pages", *methods)
    for issuer, fold in by_issuer.items():
        losses[issuer] = [mean((probs[m] - y)**2 for y, probs in fold) for m in methods]
        accuracy[issuer] = [mean((probs[m] > .5) == y for y, probs in fold) for m in methods]
        if verbose:
            print(issuer, sum(y for y, _ in fold), len(fold), *(round(x, 4) for x in losses[issuer]))
    return [round(mean(col), 5) for metrics in [losses, accuracy] for col in zip(*metrics.values())]


if __name__ == "__main__":
    rows = load()
    print("MSE then accuracy", score(rows, verbose=True))
    plan = [r for r in rows if role_key(r) == "plan"]
    print("plan", len(plan), "pairs", sum(q.pair for q in plan), "issuer mean", rate(plan))
    print("exceptions", [(q.issuer, q.number) for q in plan if not q.pair])
    print("other adviser", score(rows, other_adviser=True))
    print("ignore detail", score(rows, heed_detail=False))
    print("include strips", score(load(include_strips=True)))
    first = {}
    for r in sorted(rows, key=lambda r: r.number):
        first.setdefault((r.issuer, frozenset(r.words)), r)
    print("first masked title per issuer", len(first), score(list(first.values())))
    for issuer, *_ in BOOKS:
        print("remove", issuer, score([r for r in rows if r.issuer != issuer]))
