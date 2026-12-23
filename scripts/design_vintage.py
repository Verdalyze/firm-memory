"""Frozen V01 edition replay. See docs/research/protocols/V01.md for policy and limits."""
import argparse
import csv
import json
import random
import re
from collections import defaultdict
from hashlib import sha256
from math import fsum
from pathlib import Path
from statistics import fmean

from scripts.design_signals import book_profile, pdf_units, xlsx_units

MANIFEST = "932b4bcf6411eba3df5b3f74665ae4c6c541bc83036951fdb47ab75020b111bd"
CHANNELS = ("face", "size", "color", "geometry")


def _quarter(issue):
    if not re.fullmatch(r"[0-9]{4}Q[1-4]", issue):
        raise ValueError("unknown fiscal edition")
    return int(issue[:4]) * 4 + int(issue[-1])


def _scope(row):
    return row["publisher"], row["series"], row["kind"]


def load_panel(manifest, mapping, digest=MANIFEST):
    if sha256(manifest.read_bytes()).hexdigest() != digest:
        raise ValueError("input manifest changed")
    locations = json.loads(mapping.read_text())
    with manifest.open() as f:
        rows = list(csv.DictReader(f))
    hashes, issues = set(), set()
    for row in rows:
        key, h = (_scope(row), _quarter(row["issue"])), row["sha256"]
        if key in issues or h in hashes:
            raise ValueError("duplicate issue or source")
        issues.add(key)
        hashes.add(h)
        path = mapping.parent / locations[h]
        if sha256(path.read_bytes()).hexdigest() != h:
            raise ValueError("source changed")
        row["path"] = path
    return rows


def overlaps(a, b):
    return [100 * fsum(min(n, y.get(k, 0)) for k, n in x.items()) for x, y in zip(a, b, strict=True)]


def score(a, b):
    return fmean(overlaps(a, b))


def select(pool, similarities=None, *, original_ties=False):
    if not pool:
        return None
    if similarities is None:
        similarities = _scores(pool)
    if original_ties:
        return max(pool, key=lambda a: (fsum(similarities[a["issue"], b["issue"]] for b in pool), a["issue"]))
    means = {a["issue"]: fmean(similarities[a["issue"], b["issue"]] for b in pool) for a in pool}
    # Normalized counts can sum to one minus a floating-point rounding error.
    best = max(means.values())
    return max((a for a in pool if best - means[a["issue"]] <= 1e-10), key=lambda a: a["issue"])


def _scores(rows):
    return {(a["issue"], b["issue"]): score(a["signals"], b["signals"]) for a in rows for b in rows}


def trial(data, target, *, original_ties=False):
    origin = _quarter(target["issue"])
    prior = sorted([e for e in data if _scope(e) == _scope(target)
                    and _quarter(e["issue"]) < origin and e["signals"]], key=lambda e: e["issue"])
    pools = {"all": prior, "latest": prior[-1:], "older": [e for e in prior if _quarter(e["issue"]) < origin - 4]}
    for q in (1, 2, 4, 8):
        pools[f"q{q}"] = [e for e in prior if _quarter(e["issue"]) >= origin - q]
    similarities = _scores(prior)
    rng = random.Random(target["sha256"])
    def representative(pool):
        return select(pool, similarities, original_ties=original_ties)

    choices = {arm: [representative(pool)] for arm, pool in pools.items()}
    choices["random"] = [representative(rng.sample(prior, len(pools["q4"]))) for _ in range(100)]
    # Only now use the target design. An abstention or unusable target remains in the denominator.
    out = {}
    for arm, predictions in choices.items():
        chosen = [p["issue"] if p else None for p in predictions]
        values = [overlaps(p["signals"], target["signals"]) if p and target["signals"] else [0.] * 4
                  for p in predictions]
        parts = list(map(fmean, zip(*values, strict=True)))
        out[arm] = {"prediction": chosen[0] if arm != "random" else chosen,
                    "count": len(pools["q4" if arm == "random" else arm]),
                    "covered": bool(predictions[0] and target["signals"]),
                    "parts": dict(zip(CHANNELS, parts, strict=True)), "score": fmean(parts)}
    return out


def by_publisher(rows, metric):
    series = defaultdict(lambda: defaultdict(list))
    for r in rows:
        series[r["publisher"]][r["series"]].append(metric(r))
    return {firm: fmean(fmean(v) for v in series[firm].values()) for firm in sorted(series)}


def summarize(rows, arm):
    delta = by_publisher(rows, lambda r: r["arms"][arm]["score"] - r["arms"]["all"]["score"])
    gains = list(delta.values())
    n = len(gains)
    rng = random.Random(20261223)
    resampled = sorted(fmean(rng.choices(gains, k=n)) for _ in range(10000))
    loo = [fmean(gains[:i] + gains[i+1:]) for i in range(n)] if n > 1 else []
    return {"gain": fmean(gains), "by_publisher": delta, "ci": [resampled[249], resampled[9749]],
            "loo": [min(loo), max(loo)] if loo else []}


def results(rows):
    summary = {}
    for arm in rows[0]["arms"]:
        def stat(r):
            return r["arms"][arm]["score"]
        good = [r for r in rows if r["arms"][arm]["covered"]]
        paired = [r for r in good if r["arms"]["all"]["covered"]]
        summary[arm] = {"n": len(rows), "covered": len(good), "score": fmean(by_publisher(rows, stat).values()),
                        "paired_n": len(paired), "paired_gain": fmean(by_publisher(
                            paired, lambda r: stat(r) - r["arms"]["all"]["score"]).values()) if paired else None}
    return {"arms": summary, "primary": summarize(rows, "q4")}


def run(panel, out, year="2026", *, original_ties=False, checks=()):
    out.mkdir(parents=True, exist_ok=False)
    with (out / "profiles.jsonl").open("x") as stream:
        for i, row in enumerate(panel, 1):
            path = row.pop("path")
            try:
                if row["kind"] == "excel":
                    units = xlsx_units(path, content="content" in checks, palette="palette" in checks)
                else:
                    units = pdf_units(path, row["kind"], painted="painted" in checks, orient="orient" in checks)
                signals, total, used = book_profile(units)
                row.update(signals=signals, total=total, used=used)
                if not signals:
                    row["failure"] = "no eligible units"
            except Exception as error:
                row.update(signals=None, failure=type(error).__name__)
            print(json.dumps(row, sort_keys=True), file=stream, flush=True)
            if i % 20 == 0:
                print(f"read {i}/{len(panel)}", flush=True)
    forecasts = []
    for target in panel:
        if target["issue"][:4] == year:
            arms = trial(panel, target, original_ties=original_ties)
            forecasts.append({k: v for k, v in target.items() if k != "signals"} | {"arms": arms})
    groups = defaultdict(list)
    for row in forecasts:
        groups[row["exposure"]].append(row)
        groups[row["exposure"] + "-" + row["kind"]].append(row)
    summary = {key: results(rows) for key, rows in sorted(groups.items())}
    for name, obj in (("predictions", forecasts), ("summary", summary)):
        (out / f"{name}.json").write_text(json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("mapping", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--digest", default=MANIFEST, help="frozen manifest hash, defaults to V01")
    parser.add_argument("--original-ties", action="store_true", help="replay the initial floating-point comparisons")
    parser.add_argument("--check", action="append", choices=("content", "palette", "painted", "orient"),
                        default=[], help="optional extraction sensitivity, repeat to combine checks")
    args = parser.parse_args()
    panel = load_panel(args.manifest, args.mapping, args.digest)
    print(run(panel, args.out, original_ties=args.original_ties, checks=args.check)["unseen"])
