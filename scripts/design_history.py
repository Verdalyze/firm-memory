"""Exploratory design recall. Public PDF observations only, no client store or model."""

import json
import re
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import mean

EDITIONS = {
    "jpm": ["2026-Q1", "2026-Q2", "2026-Q3"],
    "cyber": ["2024-Q1", "2024-Q2", "2024-Q3", "2024-Q4", "2025-Q1", "2025-Q2", "2026-Q3"],
    "chemicals": ["2024-Q3", "2024-Q4", "2025-Q1", "2025-Q3", "2026-Q1", "2026-Q3"],
    "transport": ["2025 year in review", "Fall 2026"],
    "fixed": [f"November {year}" for year in range(2022, 2027)],
}
ROOT = Path("corpus/research")
# In-series chronology, independent of file download order.
BOOKS = {"cyber": [0, 1, 5, 2, 3, 6, 4], "chemicals": [7, 8, 10, 11, 12, 9], "transport": [13, 14]}
ROLES = ["capital", "liquidity", "funding", "borrowings", "lending", "ratings"]


def similarity(a, b):
    x, y = set(a["cells"]), set(b["cells"])
    return len(x & y) / len(x | y) if x | y else 0


def recall(memory, series, role, before, by_role, recent):
    eligible = {
        (e["source"], e["role"]): e
        for e in memory
        if e["series"] == series and e["issue"] < before and (not by_role or e["role"] == role)
    }
    pool = list(eligible.values())
    if not pool:
        return None
    if recent:
        latest = max(e["issue"] for e in pool)
        pool = [e for e in pool if e["issue"] == latest]
    # Always return one attributable example. Break geometry ties toward the latest.
    return max(pool, key=lambda e: (sum(similarity(e, x) for x in pool), e["issue"], e["role"]))


def observe(page, series, role, issue, source, grid):
    w, h = page.rect.width, page.rect.height
    spans = [
        s
        for b in page.get_text("dict", flags=0)["blocks"]
        for line in b["lines"]
        for s in line["spans"]
        if s["text"].strip()
    ]
    title = max(
        (s for s in spans if s["bbox"][1] < h * 0.18 and len(s["text"].strip()) > 5), key=lambda s: s["size"]
    )
    body = Counter()
    cells = set()
    for s in spans:
        x, y, r, b = s["bbox"]
        if not 0.15 <= (y + b) / (2 * h) < 0.90:
            continue
        body[(s["font"], round(s["size"] * 2) / 2)] += len(s["text"].strip())
        row = int((y + b) / (2 * h) * grid)
        cells.update(
            row * grid + c for c in range(max(0, int(x / w * grid)), min(grid, int(r / w * grid) + 1))
        )
    return {
        "series": series,
        "role": role,
        "issue": issue,
        "edition": EDITIONS[series][issue],
        "source": source,
        "page": page.number + 1,
        "canvas": [round(w), round(h)],
        "heading": (title["font"], round(title["size"], 1), f"{title['color']:06X}"),
        "origin": [round(v, 1) for v in title["bbox"][:2]],
        "body": body.most_common(1)[0][0],
        "cells": sorted(cells),
    }


def observations(grid):
    import fitz

    refs = re.findall(
        r"\((https://[^)]+?\.pdf)#page=(\d+)\)", Path("docs/research/adviser-template-history.md").read_text()
    )
    assert len(refs) == 15
    for series, order in BOOKS.items():
        for issue, i in enumerate(order):
            path = ROOT / f"design-history/{i}.pdf"
            with fitz.open(path) as doc:
                yield observe(
                    doc[int(refs[i][1]) - 1],
                    series,
                    series,
                    issue,
                    sha256(path.read_bytes()).hexdigest(),
                    grid,
                )
    for issue, year in enumerate(range(22, 27)):
        path = ROOT / f"type-26/ms{year}.pdf"
        digest = sha256(path.read_bytes()).hexdigest()
        with fitz.open(path) as doc:
            for n, role in enumerate(ROLES, 3):
                yield observe(doc[n - 1], "fixed", role, issue, digest, grid)


def brief(memory, series, role, before):
    """Project a public observation and its predecessor for a trusted local caller."""
    current = recall(memory, series, role, before, True, True)
    if not current:
        return None
    previous = recall(memory, series, role, current["issue"], True, True)
    fields = ("canvas", "heading", "origin", "body")

    def project(row):
        if row is None:
            return None
        out = {k: row[k] for k in ("source", "page", "issue", *fields)}
        out["edition"] = row.get("edition")
        out["heading_check"] = row.get("heading_check", "unchecked")
        return out

    return {
        "series": series,
        "role": role,
        "current": project(current),
        "previous": project(previous),
        "changed": [k for k in fields if previous and previous[k] != current[k]],
        "use": "Public example only. Canvas and origin in points. Heading is font, points and RGB. Body is dominant font and size. Check changes against the source and defer to approved house rules.",
    }


def stress(events):
    fixed = [e for e in events if e["series"] == "fixed"]
    targets = [e for e in fixed if e["issue"]]
    # Reorder the prior deck by one position. No access to target geometry for generation.
    for mode in ("intact", "rotate", "omit"):
        for policy in ("page", "role", "observed_grid", "grid_half"):
            hits = abstain = 0
            scores = []
            for t in targets:
                pool = [p for p in fixed if p["issue"] == t["issue"] - 1]
                if mode == "rotate":
                    pool = pool[1:] + pool[:1]
                if mode == "omit":
                    pool = [p for p in pool if p["role"] != t["role"]]
                if policy == "page":
                    idx = t["page"] - 3
                    a = pool[idx] if idx < len(pool) else None
                elif policy == "role":
                    a = recall(pool, "fixed", t["role"], t["issue"], True, True)
                else:
                    # Ingestion diagnostic only, since a new slide has no observed grid yet.
                    a = max(pool, key=lambda p: similarity(p, t))
                    if policy == "grid_half" and similarity(a, t) < 0.5:
                        a = None
                abstain += a is None
                hits += bool(a and a["role"] == t["role"])
                scores.append(similarity(a, t) if a else 0)
            print(mode, policy, "hits", hits, "abstain", abstain, "overlap", round(mean(scores), 3))
    for series in BOOKS:
        ordered = sorted((e for e in events if e["series"] == series), key=lambda e: e["issue"])
        for gap in (1, 2):
            pairs = list(zip(ordered[2 - gap :], ordered[2:]))
            if pairs:
                print(
                    series,
                    "lag",
                    gap,
                    len(pairs),
                    {k: sum(p[k] == t[k] for p, t in pairs) for k in ("heading", "canvas", "origin", "body")},
                )


def evaluate(events):
    for scoped in (False, True):
        for recent in (False, True):
            for series in [*BOOKS, "fixed"]:
                pairs = []
                for target in events:
                    if target["series"] != series or target["issue"] == 0:
                        continue
                    prior = recall(events, series, target["role"], target["issue"], scoped, recent)
                    pairs.append((prior, target))
                hits = {
                    field: sum(a[field] == b[field] for a, b in pairs)
                    for field in ("heading", "body", "role")
                }
                print(
                    series,
                    int(scoped),
                    int(recent),
                    len(pairs),
                    hits["heading"],
                    hits["body"],
                    hits["role"],
                    round(mean(similarity(a, b) for a, b in pairs), 3),
                )


def check_ink(events):
    import fitz

    from scripts.type_evidence import observe as probe

    paths = {
        sha256(p.read_bytes()).hexdigest(): p
        for p in [*(ROOT / "design-history").glob("*.pdf"), *(ROOT / "type-26").glob("ms??.pdf")]
    }
    for e in events:
        with fitz.open(paths[e["source"]]) as doc:
            page = doc[e["page"] - 1]
            candidate, _ = probe(page)
            if not candidate or not candidate["face"]:
                status = "unverified"
            elif (
                candidate["face"] != e["heading"][0]
                or abs(candidate["size_pt_at_960"] * page.rect.width / 960 - e["heading"][1]) > 0.1
            ):
                status = "native_disagreement"
            else:
                status = candidate["status"]
            e["heading_check"] = status
    print("heading checks", Counter(e["heading_check"] for e in events))


if __name__ == "__main__":
    for grid in (12, 24, 48):
        events = list(observations(grid))
        print("grid", grid, "series role recent N heading body roleHits similarity")
        evaluate(events)
        stress(events)
        if grid == 24:
            if "--check-ink" in sys.argv:
                check_ink(events)
            (ROOT / "design-history/brief.json").write_text(
                json.dumps(brief(events, "cyber", "cyber", 5), indent=2)
            )
            (ROOT / "design-history/observations.json").write_text(json.dumps(events, indent=2))
