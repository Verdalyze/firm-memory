"""Offline selection study. Requires the annotated EDGAR archive, Pillow and NumPy."""
from collections import Counter, defaultdict
import hashlib
import json
import re
from statistics import mean

from PIL import Image
import numpy as np

from research_visual_census import families, question
from research_visual_retrieval import ROOT, bank_name

DROP = set("""a an the of with and as for on in or to by at from
table matrix matrices tables grids grid chart charts graphs graph plot plots scatter dot bubble
range ranges bar bars columns column stacked histogram waterfall bridge line lines football field
time series tornado pie donut doughnut timeline gantt logos heat map heatmap area sensitivity
sensitivities analysis analyses summary overview continued cont preliminary illustrative""".split())


def load():
    meta = {m["accession"]: m["cik"] for m in map(json.loads, (ROOT/"manifest.jsonl").read_text().splitlines())}
    seen, rows = set(), []
    forced = defaultdict(list)
    digest = hashlib.sha256()
    counts = Counter()
    for p in sorted(ROOT.glob("*/*/*.json")):
        counts["input"] += 1
        img = p.with_suffix(".jpg")
        key = hashlib.sha256(img.read_bytes()).digest()
        if key in seen:
            counts["duplicate"] += 1
            continue
        seen.add(key)
        digest.update(key + p.read_bytes())
        page = json.loads(p.read_text())
        tags = families(page["chart_types"])
        q = question(page["slide_type"])
        forms = tags - {"table", "logos"}
        counts["subject"] += bool(q)
        counts["table_only_subject"] += bool(q and "table" in tags and not forms)
        if q and (forms or "table" in tags):
            forced[meta[p.parent.parent.name]].append(not forms)
        if not forms:
            continue
        with Image.open(img) as im:
            grey = np.asarray(im.convert("L").resize((9, 8)))
        dh = int.from_bytes(np.packbits(grey[:, 1:] > grey[:, :-1]).tobytes(), "big")
        words = set(re.findall("[a-z]+", (page["title"] or "").lower())) - DROP
        rows.append(dict(cik=meta[p.parent.parent.name], q=q, bank=bank_name(page.get("bank")),
                         forms=sorted(forms), words=words, dh=dh))
    print("inventory", counts, "digest", digest.hexdigest())
    print("forced chart denominator", sum(map(len, forced.values())), len(forced),
          "macro unsupported", round(100*mean(mean(v) for v in forced.values()), 2))
    return rows


def balanced(pool):
    counts = Counter(r["cik"] for r in pool)
    rates = Counter()
    for row in pool:
        for tag in row["forms"]:
            rates[tag] += 1 / counts[row["cik"]]
    return rates


def score(rows, exclude_bank=False):
    results = defaultdict(list)
    audit = Counter()
    errors = Counter()
    strict = all(r["q"] for r in rows)
    for row in rows:
        group = row["cik"]
        pool = []
        for r in rows:
            if group == r["cik"]:
                continue
            if (r["dh"] ^ row["dh"]).bit_count() <= 2:
                audit["near_pairs"] += 1
                continue
            if exclude_bank and (not row["bank"] or not r["bank"] or row["bank"] == r["bank"]):
                continue
            pool.append(r)
        if exclude_bank and not row["bank"]:
            audit["unknown_bank_excluded"] += 1
            continue
        assert pool
        prior = balanced(pool)
        def similarity(r):
            a, b = row["words"], r["words"]
            return len(a & b) / max(1, len(a | b))
        nearest = {}
        for r in sorted(pool, key=similarity, reverse=True):
            if not similarity(r) or len(nearest) == 5:
                break
            nearest.setdefault(r["cik"], r)
        audit["title_hit"] += bool(nearest)
        matches = list(nearest.values())
        scores = {"base": prior, "single": balanced(matches[:1]) or prior,
                  "five": balanced(matches) or prior}
        if strict:
            subset = [r for r in pool if r["q"] == row["q"]]
            audit["question_hit"] += bool(subset)
            scores["question"] = balanced(subset) or prior
            # Exploratory extension: equal-weight sum of unit-mass form votes.
            mixture = Counter()
            for source in ("five", "question"):
                w = scores[source]
                for label in w:
                    mixture[label] += w[label] / w.total()
            scores["blend"] = mixture
        target = set(row["forms"])
        audit["available"] += bool(target.intersection(prior))
        for method, votes in scores.items():
            ranked = sorted(prior, key=lambda f: (-votes[f], -prior[f], f))
            # Missing second choices are filled using eligible pool frequencies.
            for k in (1, 2):
                match = bool(target.intersection(ranked[:k]))
                results[method, k, group].append(match)
                if method == "question" and k == 1 and not match:
                    errors[row["q"], ranked[0], tuple(row["forms"])] += 1
    groups = sorted({group for _, _, group in results})
    print("different_bank", exclude_bank, "queries", sum(len(results["base", 1, g]) for g in groups),
          "groups", len(groups), audit)
    for method in sorted({m for m, _, _ in results}):
        print(method, *[round(100*mean(mean(results[method, k, g]) for g in groups if results[method, k, g]), 2)
                         for k in (1, 2)])
    if strict:
        for method in ["single", "five", "question", "blend"]:
            delta = [mean(results[method, 1, g])-mean(results["base", 1, g]) for g in groups]
            draws = np.random.default_rng(112).choice(delta, (5000, len(groups))).mean(axis=1)
            print("paired vs default", method, np.round(100*np.quantile(draws, [.025,.975]), 1))
    if errors:
        print("misses", errors.most_common(4))
        print("by issuer", [(g, len(results["base", 1, g]), *[sum(results[m, 1, g])
                             for m in ("base", "single", "five", "question", "blend")]) for g in groups])


if __name__ == "__main__":
    records = load()
    print("issuer bank count",len(set(r["bank"] for r in records if r["bank"])))
    print("multi", sum(len(r["forms"]) > 1 for r in records),
          "tags", Counter(t for r in records for t in r["forms"]))
    score(records)
    strict = [r for r in records if r["q"]]
    for block in (False, True):
        score(strict, block)
