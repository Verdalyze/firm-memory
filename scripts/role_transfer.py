"""Exploratory role retrieval on supplied public pages. Never uses unpublished inputs."""

import json
import math
import re
from hashlib import sha256
from itertools import combinations
from statistics import mean

from scripts.design_history import BOOKS, ROLES, ROOT, observe, similarity

CYBER = ("team", "summary", "dashboard", "segments", "benchmark", "mna", "financing")
CHEM = ("valuation", "market", "transactions")
REGISTRY = {
    "fixed": (ROLES, [(ROOT / f"type-26/ms{year}.pdf", range(3, 9)) for year in range(22, 27)]),
    "cyber": (
        CYBER,
        [
            (ROOT / f"design-history/{i}.pdf", (2, 3, d, d + 1, d + 2, m, m + 1))
            for i, d, m in zip(
                BOOKS["cyber"], [16, 17, 16, 17, 13, 14, 12], [20, 21, 20, 21, 17, 18, 18], strict=True
            )
        ],
    ),
    "chemicals": (
        CHEM,
        [
            (ROOT / f"design-history/{i}.pdf", p)
            for i, p in zip(
                BOOKS["chemicals"],
                [(5, 6, 7), (5, 6, 7), (5, 4, 6), (6, 5, 7), (6, 5, 7), (6, 5, 7)],
                strict=True,
            )
        ],
    ),
    "jpm": (
        (
            "highlights",
            "results",
            "balance",
            "consumer",
            "commercial",
            "asset",
            "corporate",
            "outlook",
            "gaap",
            "notes",
            "slide_notes",
            "forward",
        ),
        [
            (ROOT / "design-history/jpm-q1.pdf", (2, 3, 4, *range(6, 15))),
            (ROOT / "design-history/jpm-q2.pdf", range(2, 14)),
            (ROOT / "coverage-banks/jp.pdf", range(2, 14)),
        ],
    ),
}


def overlap(a, b):
    pairs = list(zip(a, b, strict=True))
    return sum(min(x, y) for x, y in pairs) / (sum(max(x, y) for x, y in pairs) or 1)


def match(scores, floor):
    ordered = sorted(scores, key=lambda x: x[1], reverse=True)
    if not ordered or ordered[0][1] < floor or (len(ordered) > 1 and ordered[0][1] == ordered[1][1]):
        return None
    return ordered[0][0]


def threshold(impostors):
    return math.nextafter(max(impostors), math.inf)


def heading_words(spans, title):
    size = title["size"]
    group = [title]
    left, y, right, _ = title["bbox"]
    candidates = [s for s in spans if abs(s["size"] - size) < 0.5 and abs(s["bbox"][1] - y) < 0.15 * size]
    for s in sorted(candidates, key=lambda s: abs(s["bbox"][0] - title["bbox"][0])):
        x, _, r, _ = s["bbox"]
        if x <= right + 0.65 * size and r >= left - 0.65 * size and s is not title:
            group.append(s)
            left, right = min(left, x), max(right, r)
    text = " ".join(s["text"] for s in sorted(group, key=lambda s: s["bbox"][0]))
    return set(re.findall(r"[a-z]+&[a-z]+|[a-z]{3,}", text.lower()))


def distinct(words, others):
    return words.difference(*others)


def body_score(t, a):
    return len(t["body_words"] & a["body_words"]) / (len(t["body_words"] | a["body_words"]) or 1)


def diagnostics(t, previous):
    pool = [a for a in previous if a["role"] != t["role"]]
    unique = distinct(t["joined"], [a["joined"] for a in pool])
    all_cases = {}
    for kind, items, words in [
        ("present", previous, t["joined"]),
        ("absent", pool, t["joined"]),
        ("erased", previous, t["joined"] - unique),
        ("swapped", previous, pool[0]["joined"]),
        ("closest", previous, max(pool, key=lambda a: body_score(t, a))["joined"]),
    ]:
        scores = {}
        for a in items:
            heading = len(words & a["joined"]) / (len(words | a["joined"]) or 1)
            exclusive = distinct(a["joined"], [b["joined"] for b in items if b is not a])
            scores[a["role"]] = [
                heading,
                (heading + similarity(t, a) + overlap(t["ink"], a["ink"])) / 3,
                bool(exclusive & words),
                body_score(t, a),
            ]
        all_cases[kind] = scores
    return all_cases


def consensus(pool, title_floor, body_floor):
    title = match([(k, v[0]) for k, v in pool.items()], title_floor)
    body = match([(k, v[3]) for k, v in pool.items()], body_floor)
    return title if title == body else None


def followup(rows):
    calibration = [v for row in rows if row["series"] == "fixed" for v in row["cases"]["absent"].values()]
    floors = [threshold([v[i] for v in calibration]) for i in (0, 3)]
    for group in REGISTRY:
        trials = [r for r in rows if r["series"] == group]
        for mode in ("present", "absent", "erased", "swapped", "closest"):
            choices = [consensus(r["cases"][mode], *floors) for r in trials]
            good = sum(c == r["role"] for c, r in zip(choices, trials, strict=True))
            print(
                "consensus", group, mode, good, len(trials) - good - choices.count(None), choices.count(None)
            )

    for policy in ("joined", "ensemble", "distinct", "body", "minimum"):

        def eligible(features, policy=policy):
            if policy == "body":
                return features[3]
            if policy == "minimum":
                return min(features[0], features[3])
            return (
                features[0]
                if policy == "joined"
                else features[1]
                if policy == "ensemble" or features[2]
                else -1
            )

        floor = threshold(
            [eligible(f) for row in rows if row["series"] == "fixed" for f in row["cases"]["absent"].values()]
            + [0]
        )
        for group in REGISTRY:
            trials = [r for r in rows if r["series"] == group]
            result = []
            for mode in ("present", "absent", "erased", "swapped", "closest"):
                answers = [
                    match([(k, eligible(v)) for k, v in r["cases"][mode].items()], floor) for r in trials
                ]
                correct = sum(a == r["role"] for a, r in zip(answers, trials, strict=True))
                result.append((correct, len(answers) - answers.count(None) - correct))
            print(policy, group, round(floor, 4), result)


def features(page, series, role, issue, digest):
    import fitz

    e = observe(page, series, role, issue, digest, 24)
    w, h = page.rect.width, page.rect.height
    spans = [
        s
        for b in page.get_text("dict", flags=0)["blocks"]
        for l in b["lines"]
        for s in l["spans"]
        if s["bbox"][1] < 0.18 * h and len(s["text"].strip()) > 5
    ]
    title = max(spans, key=lambda s: s["size"])
    e["tokens"] = set(re.findall("[a-z]{3,}", title["text"].lower()))
    e["joined"] = heading_words(spans, title)
    e["body_words"] = {
        token
        for x, y, r, b, text, *_ in page.get_text("words")
        if 0.20 * h < y < 0.88 * h
        for token in re.findall(r"[a-z]+&[a-z]+|[a-z]{3,}", text.lower())
    }
    pix = page.get_pixmap(matrix=fitz.Matrix(239.99 / w, 239.99 / h), colorspace=fitz.csGRAY, alpha=False)
    assert pix.width == pix.height == 240
    pixels = pix.samples
    e["ink"] = [
        sum(255 - c for j in range(10) for c in pixels[i + j * 240 : i + j * 240 + 10])
        for y in range(4, 21)
        for x in range(24)
        for i in [2400 * y + 10 * x]
    ]
    return e


def comparisons():
    import fitz

    for series, (roles, books) in REGISTRY.items():
        previous = []
        for issue, (path, pages) in enumerate(books):
            digest = sha256(path.read_bytes()).hexdigest()
            with fitz.open(path) as doc:
                current = [
                    features(doc[p - 1], series, r, issue, digest) for p, r in zip(pages, roles, strict=True)
                ]
                if series == "jpm" and issue == 0:
                    current.append(features(doc[4], series, "regulatory", issue, digest))
            if previous:
                for t in current:
                    metrics = {}
                    for a in previous:
                        title = len(a["tokens"] & t["tokens"]) / (len(a["tokens"] | t["tokens"]) or 1)
                        metrics[a["role"]] = {
                            "grid": similarity(a, t),
                            "ink": overlap(a["ink"], t["ink"]),
                            "words": title,
                        }
                    yield {
                        "series": series,
                        "issue": t["edition"],
                        "page": t["page"],
                        "source": digest,
                        "prior": previous[0]["source"],
                        "role": t["role"],
                        "scores": metrics,
                        "cases": diagnostics(t, previous),
                    }
            previous = current


def evaluate(rows):
    for n in range(1, 4):
        for keys in combinations(("grid", "ink", "words"), n):
            cases = []
            for row in rows:
                scores = [(role, mean(scores[k] for k in keys)) for role, scores in row["scores"].items()]
                cases.append(
                    (row["series"], row["role"], scores, [(r, s) for r, s in scores if r != row["role"]])
                )
            floor = threshold([s for group, _, _, wrong in cases if group == "fixed" for _, s in wrong])
            for series in REGISTRY:
                data = [(r, s, w) for g, r, s, w in cases if g == series]
                print(
                    "+".join(keys),
                    series,
                    round(floor, 4),
                    len(data),
                    sum(match(s, 0) == r for r, s, w in data),
                    sum(match(s, floor) == r for r, s, w in data),
                    sum(match(s, floor) not in (r, None) for r, s, w in data),
                    sum(match(w, floor) is not None for r, s, w in data),
                )


if __name__ == "__main__":
    pairs = list(comparisons())
    (ROOT / "design-history/role-scores.json").write_text(json.dumps(pairs, indent=2))
    print("features series floor N top1 accepted_correct accepted_wrong false_when_absent")
    evaluate(pairs)
    followup(pairs)
