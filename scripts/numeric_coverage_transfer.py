"""Count-only audit of additional public chart pages. No packets or OCR text are written."""
from collections import Counter, defaultdict
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
from statistics import mean
from itertools import product
import json

from body_scale_probe import ROOT, sources
from reference_book import filing
from reference_density import coverage, scan
from research_visual_census import families


def pages():
    ciks = {m["accession"]: m["cik"] for m in map(json.loads, (ROOT / "manifest.jsonl").read_text().splitlines())}
    seen = {sha256(path.read_bytes()).hexdigest() for group, _, path in sources() if group != "seam"}
    selected = defaultdict(list)
    counts = Counter()
    packets = {}
    for path in sorted(ROOT.glob("*/*/*.json")):
        issuer = ciks[path.parts[-3]]
        if issuer == "1944057":
            continue
        tags = families(json.loads(path.read_text())["chart_types"]) - {"table", "timeline", "logos", "sensitivity"}
        if not tags:
            continue
        image = path.with_suffix(".jpg")
        key = sha256(image.read_bytes()).hexdigest()
        if key in seen:
            counts["prior_or_duplicate"] += 1
            continue
        seen.add(key)
        folder = path.parent
        if folder not in packets:
            try:
                packets[folder] = {p["image"]: (i, p) for i, p in enumerate(filing(folder / "exhibit.htm"), 1)}
            except (ValueError, OSError):
                packets[folder] = {}
        if image.name not in packets[folder]:
            counts["unavailable"] += 1
            continue
        number, page = packets[folder][image.name]
        assert page["sha256"] == key
        selected[issuer].append((key, image, number, page["text"]))
    print("eligible", sum(map(len, selected.values())), len(selected), counts)
    return selected


def measure(item):
    issuer, (_, image, number, source) = item
    ocr = scan(image.read_bytes())
    result = coverage(source, ocr)
    a, b = result["source_distinct"], result["ocr_distinct"]
    # Intersection from the same tokenizer used for both counts.
    union = coverage(source + " " + ocr, "")["source_distinct"]
    return issuer, str(image.relative_to(ROOT)), number, a, b, a + b - union, result["status"]


def run():
    sample = [(issuer, item) for issuer, pool in sorted(pages().items()) for item in sorted(pool)[:8]]
    digest = sha256("".join(key for _, (key, *_) in sample).encode()).hexdigest()
    if digest != "78b34c96e5b12352b89ade8c7d1a55d38568466370c1cf5672eb702370cbe630":
        raise ValueError("Changed selection, review sample IDs before use")
    with ThreadPoolExecutor(4) as workers:
        rows = list(workers.map(measure, sample))
    return rows


def report(rows):
    issuers = Counter(r[0] for r in rows)
    print("source, OCR, overlap, default status")
    for i, row in enumerate(rows, 1):
        print(i, *row)
    print("digest", sha256(json.dumps(rows).encode()).hexdigest())
    for minimum, ratio in product((8, 12, 16), (1/3, .5, 2/3, .8)):
        insufficient = 0
        flagged = Counter()
        ids = []
        for i, (issuer, _, _, original, recognized, _, status) in enumerate(rows, 1):
            if recognized < minimum:
                insufficient += 1
                continue
            check = original < recognized * ratio
            if minimum == 8 and ratio == .5:
                assert check == (status == "check_image")
            if check:
                ids.append(i)
                flagged[issuer] += 1
        rate = mean(flagged[k] / n for k, n in issuers.items())
        print(minimum, round(ratio, 3), "insufficient", insufficient, "flags", len(ids),
              "issuers", len(flagged), "mean", round(rate, 5), ids)
    for issuer, count in issuers.items():
        subset = [a/b for k, _, _, a, b, _, _ in rows if k == issuer and b >= 8]
        print(issuer, count, "flags at 50%, 80%", sum(v < .5 for v in subset), sum(v < .8 for v in subset))


if __name__ == "__main__":
    report(run())
