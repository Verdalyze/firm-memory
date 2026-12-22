"""Exploratory OCR of public EDGAR images and the fictional Seam revision."""
import hashlib
import json
import os
import re
from functools import cache as memo
import subprocess
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from statistics import median

from PIL import Image

ROOT = Path("corpus/edgar")
OUT = Path("corpus/research/body-scale")
TYPES = {
    "financial": {"financial projections", "financial summary", "management projections",
                  "financial projections summary", "financial summary table", "forecast summary"},
    "context": {"transaction overview", "industry overview", "executive summary",
                "situation overview", "market overview", "process timeline", "next steps"},
}


def sources():
    issuers = {r["accession"]: r["cik"] for r in map(json.loads, (ROOT/"manifest.jsonl").read_text().splitlines())}
    seen = set()
    for path in sorted(ROOT.glob("*/*/*.json")):
        kind = json.loads(path.read_text())["slide_type"]
        group = next((g for g, labels in TYPES.items() if kind in labels), None)
        if not group:
            continue
        path = path.with_suffix(".jpg")
        key = hashlib.sha256(path.read_bytes()).digest()
        if key in seen:
            continue
        seen.add(key)
        yield group, issuers[path.parts[-3]], path
    for n in range(3, 31):
        yield "seam", "seam", OUT/f"seam-{n:02}.png"


def read(row):
    group, issuer, path = row
    with Image.open(path) as im:
        height = im.height
        ratio = im.width / height
        cache = OUT/(hashlib.sha256(path.read_bytes()).hexdigest()+".tsv")
        if not cache.exists():
            data = BytesIO()
            im.convert("L").resize((round(1440*ratio), 1440), Image.Resampling.LANCZOS).save(data, "PNG")
            tsv = subprocess.run(["tesseract", "stdin", "stdout", "--psm", "11", "tsv"],
                                 input=data.getvalue(), capture_output=True, check=True,
                                 env=dict(os.environ, OMP_THREAD_LIMIT="1")).stdout
            cache.write_bytes(tsv)
    return group, issuer, path, height, ratio, cache


@memo
def seam_titles():
    pdf = OUT.parent/"seam/second-output/Project-Seam-Revised.pdf"
    pages = subprocess.check_output(["pdftotext", "-layout", pdf, "-"], text=True).split("\f")
    return [page.strip().split("\n")[0] for page in pages]


def measure(row, confidence=65):
    group, issuer, path, height, ratio, cache = row
    stats = defaultdict(list)
    title = (seam_titles()[int(path.stem[-2:])-1] if group == "seam"
             else json.loads(path.with_suffix(".json").read_text()).get("title"))
    title_words = set(re.findall(r"[a-z]{3,}", (title or "").lower()))
    for line in cache.read_text().splitlines()[1:]:
        part = line.split("\t")
        if len(part) != 12 or part[0] != "5" or float(part[10]) < confidence:
            continue
        word = part[-1]
        letters = sum(c.isalpha() for c in word)
        digits = sum(c.isdigit() for c in word)
        if letters < 3 and digits < 2:
            continue
        y, h = int(part[7]), int(part[9])
        center = (y+h/2)/1440
        pct = h/14.4
        if not .35 <= pct <= 7:
            continue
        if center < .14:
            if letters >= 3:
                stats["top"].append(pct)
                if word.lower().strip(".,:()") in title_words:
                    stats["title"].append(pct)
        elif .20 <= center <= .85:
            stats["letters" if letters >= 3 else "digits"].append(pct)
            stats["middle"].append(pct)
            if word.isalpha() and word.islower() and letters >= 4:
                stats["lower"].append(pct)
            if word.isdigit() and digits >= 2:
                stats["plain"].append(pct)
        elif center >= .90 and letters >= 3:
            stats["bottom"].append(pct)
    page = {}
    for role, minimum in dict(title=2, top=2, letters=10, digits=8, middle=12, lower=5, plain=5, bottom=5).items():
        if len(stats[role]) >= minimum:
            page[role] = median(stats[role])
    page["count"] = len(stats["middle"])
    return page


def report(rows, confidence=65):
    by_group = defaultdict(list)
    for row in rows:
        group, issuer, path, height, ratio, _ = row
        page = measure(row, confidence)
        by_group[group].append((issuer, page))
        if group == "seam" and int(path.stem[-2:]) in (5, 17, 23, 24, 25, 26, 27, 28):
            by_group["seam-fin"].append((issuer, page))
        if group != "seam":
            if ratio >= 1.75:
                by_group["wide"].append((issuer, page))
            if height >= 720:
                by_group[group+"-hi"].append((issuer, page))
            if json.loads(path.with_suffix(".json").read_text()).get("bank") == "Morgan Stanley":
                by_group["MS"].append((issuer, page))
    for group, data in by_group.items():
        print(group, len(data), len(set(k for k, p in data)))
        for role in ("title", "top", "letters", "digits", "middle", "lower", "plain", "bottom", "count"):
            values = defaultdict(list)
            for issuer, page in data:
                if role in page:
                    values[issuer].append(page[role])
            if values:
                medians = [median(v) for v in values.values()]
                print(role, sum(map(len, values.values())), len(values), round(median(medians), 3))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=7) as pool:
        rows = list(pool.map(read, sources()))
    print(Counter(r[0] for r in rows))
    for confidence in (65, 85):
        print("OCR confidence", confidence)
        report(rows, confidence)
