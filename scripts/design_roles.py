"""V07. Find analytical exhibits using prior approved pages. No target labels are accepted."""

import argparse
import json
import re
from collections import Counter
from math import fsum, log1p
from pathlib import Path
from statistics import fmean

from scripts.design_vintage import load_panel, overlaps


def words(value):
    return Counter(re.findall(r"[^\W\d_]{3,}", value.casefold()))


def bm25(query, documents):
    mean = fmean(d.total() for d in documents.values()) if documents else 0
    if not mean:
        return {}
    df = Counter(word for doc in documents.values() for word in doc if word in query)
    idf = {term: log1p((len(documents)-n+.5)/(n+.5)) for term, n in df.items()}
    scores = {}
    for page, doc in documents.items():
        norm = 1.2 * (.25 + .75 * doc.total()/mean)
        scores[page] = fsum(idf[word] * n*2.2/(n+norm) for word, n in doc.items() if word in idf)
    return scores


def ranks(scores):
    groups = Counter(scores.values())
    if len(groups) < 2:
        return {}
    start = 1
    by_score = {}
    for score in sorted(groups, reverse=True):
        by_score[score] = start + (groups[score] - 1)/2
        start += groups[score]
    return {page: by_score[value] for page, value in scores.items()}


def _fuse(*channels):
    useful = [c for c in channels if c]
    if not useful:
        return {}
    return ranks({page: fsum(1/(60+c[page]) for c in useful) for page in useful[0]})


def _top(order):
    pages = sorted(order, key=lambda p: (order[p], p))[:3]
    return {"pages": pages, "tie": len(pages) > 1 and order[pages[0]] == order[pages[1]]}


def propose(query, text, grids, old):
    task = ranks(bm25(query, text))
    position, trusted, edge = {}, {}, {}
    if old is not None:
        index, content, grid = old
        if index in text:
            position = {index: 1}
        trusted = ranks(bm25(content, text))
        if grid:
            edge = ranks({i: overlaps([grid], [grids.get(i, {})])[0] for i in text})
    two = _fuse(task, trusted) if old else {}
    three = _fuse(task, trusted, edge) if old else {}
    proposed = _top(three)["pages"]
    review = {}
    if proposed:
        top = proposed[0]
        if (_top(trusted)["pages"][:1] == _top(edge)["pages"][:1] == [top]
                and top in _top(task)["pages"]):
            review = {top: 1}
    return {name: _top(order) for name, order in dict(position=position, task=task, trusted=trusted,
                                                       edge=edge, two=two, three=three, review=review).items()}


def anchors(panel, approved):
    source = {row["sha256"]: row for row in panel}
    chosen = {}
    for key, number in approved.items():
        row = source.get(key)
        if not row or row["issue"] >= "2026Q1" or type(number) is not int or number < 2:
            raise ValueError("expected a prior interior page")
        scope = row["publisher"], row["series"]
        if scope not in chosen or source[chosen[scope][0]]["issue"] < row["issue"]:
            chosen[scope] = key, number
    return chosen


def _read(path, approved=None):
    import pymupdf
    from scripts.design_raster import render

    with pymupdf.open(path) as doc:
        pages = [approved] if approved else range(2, len(doc) + 1)
        text, edges = {}, {}
        for number in pages:
            page = doc[number-1]
            text[number] = words(page.get_text("text", flags=0))
            grid = render(page)
            if grid:
                edges[number] = grid[0]
    return text, edges


def predict(panel, approved, tasks):
    examples = {}
    by_hash = {r["sha256"]: r for r in panel}
    for scope, (key, page) in anchors(panel, approved).items():
        text, edges = _read(by_hash[key]["path"], page)
        examples[scope] = (page, text[page], edges.get(page))
    for row in panel:
        if not row["issue"].startswith("2026"):
            continue
        scope = row["publisher"], row["series"]
        tokens, grids = _read(row["path"])
        result = propose(words(tasks[scope]), tokens, grids, examples.get(scope))
        yield {"sha256": row["sha256"], "series": row["series"], "issue": row["issue"], "arms": result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "mapping", "approved", "tasks", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--digest", required=True)
    args = parser.parse_args()
    panel = load_panel(args.manifest, args.mapping, args.digest)
    tasks = {(r["publisher"], r["series"]): r["role"] for r in map(json.loads, args.tasks.read_text().splitlines())}
    approved = json.loads(args.approved.read_text())
    with args.out.open("x") as f:
        for record in predict(panel, approved, tasks):
            print(json.dumps(record, sort_keys=True), file=f)
