"""Offline numerical coverage diagnostics. Run from the repository root."""
import html
import json
import random
import re
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import mean

BASE = Path("corpus/bench")
OUT = Path("corpus/research/depth")
PATTERNS = {
    "assumptions": r"wacc|discount rate|growth|multiple|margin|cost of equity|exit|terminal|ebitda",
    "output": r"price|per[ -]share|offer|implied|consideration",
    "comparisons": r"median|mean|average|quartile|peer|premium|premia|percentile",
    "sensitivity": r"sensitiv|downside|upside|scenario|basis points?|bps|base case|bull case|bear case",
    "bridge": r"debt|cash balance|diluted|outstanding|minority|enterprise value|equity value|net cash",
}
NUM = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
PAIR = re.compile(rf"(\$?)\s*({NUM})\s*(%|[x×])?\s*(?:–|—|-|\bto\b)\s*(\$?)\s*({NUM})\s*(%|[x×])?", re.I)
SINGLE = re.compile(rf"(\$)\s*({NUM})|({NUM})\s*(%|[x×])", re.I)


def anchors(text):
    result = set()

    def add(unit, number):
        value = Decimal(number.replace(",", "")).normalize()
        result.add(unit.lower().replace("×", "x") + format(value, "f"))

    for dollar, value, other, suffix in SINGLE.findall(text):
        add(dollar or suffix, value or other)
    for a, v, b, c, w, d in PAIR.findall(text):
        units = set(filter(None, [a, b, c, d]))
        if len(units) == 1:
            add(next(iter(units)), v)
            add(next(iter(units)), w)
    return result


def magnitudes(text):
    # Post hoc diagnostic for tables and charts that declare a shared unit.
    return {Decimal(n.replace(",", "")) for n in re.findall(NUM, text)}


def loose(items, text):
    values = magnitudes(text)
    return mean(all(Decimal(a[1:]) in values for a in item) for item, _ in items)


def layers(text):
    return {k for k, pattern in PATTERNS.items() if re.search(pattern, text, re.I)} if anchors(text) else set()


def visible(path):
    text = re.sub(r"(?is)<(style|script|head)\b.*?</\1>|<!--.*?-->", "", path.read_text())
    return html.unescape(re.sub("<[^>]+>", " ", text))


def estimate(rows, key):
    grouped = defaultdict(list)
    for row in rows:
        if row.get(key) is not None:
            grouped[row["deal"]].append(row[key])
    values = list(map(mean, grouped.values()))
    if not values:
        return None
    rng = random.Random(0)
    samples = sorted(mean(rng.choices(values, k=len(values))) for _ in range(5000))
    return [len(values), sum(map(len, grouped.values())), *[round(x, 3) for x in
            (mean(values), samples[125], samples[4874])]]


def audit(folder, sample):
    ids = sorted((BASE / f"set-{sample}.txt").read_text().splitlines())
    tasks = [json.loads((BASE / "tasks" / (tid + ".json")).read_text()) for tid in ids]
    assert all(t["approved"] for t in tasks)
    texts = [visible(folder / (tid + ".html")) for tid in ids]
    rows, counts = [], defaultdict(int)
    for i, (task, text) in enumerate(zip(tasks, texts)):
        real = json.loads((Path("corpus") / task["slide"]).with_suffix(".json").read_text())["text"]
        proxy, filed, candidate = map(anchors, [task["facts"], real, text])
        numeric = [(anchors(r), layers(r)) for r in task["rubric"] if anchors(r)]
        items = [(a, l) for a, l in numeric if a <= proxy]
        common = [a for a, l in items if a <= filed]
        targets = set().union(*(a for a, l in items))
        counts["all"] += len(task["rubric"])
        counts["numeric"] += len(numeric)
        counts["grounded"] += len(items)
        counts["common"] += len(common)
        row = dict(id=task["id"], deal=task["accession"], kind=task["slide_type"],
                   missing=sorted(targets - candidate), unmatched=sorted(candidate - proxy),
                   layers=len(layers(text)), real_layers=len(layers(real)))
        for label, values in [("filed_gap", filed), ("candidate_gap", candidate)]:
            if values:
                row[label] = len(values - proxy) / len(values)
        if filed:
            values = magnitudes(task["facts"])
            row["loose_filed_gap"] = mean(Decimal(a[1:]) not in values for a in filed)
        if common:
            row["common"] = mean(a <= candidate for a in common)
        if items:
            row["loose"] = loose(items, text)
            row["recall"] = mean(a <= candidate for a, l in items)
            row["real_recall"] = mean(a <= filed for a, l in items)
            row["anchors"] = len(targets & candidate) / len(targets)
            for k in PATTERNS:
                sub = [a for a, l in items if k in l]
                if sub:
                    row[k] = mean(a <= candidate for a in sub)
            for offset in range(1, len(ids)):
                j = (i + offset) % len(ids)
                if tasks[j]["slide_type"] == task["slide_type"] and tasks[j]["accession"] != task["accession"]:
                    donor = anchors(texts[j])
                    row["loose_control"] = loose(items, texts[j])
                    row["loose_matched"] = row["loose"]
                    row["matched"] = row["recall"]
                    row["control"] = mean(a <= donor for a, l in items)
                    break
        rows.append(row)
    stats = {k: estimate(rows, k) for k in ("recall", "anchors", "common", "real_recall", "matched",
             "control", "filed_gap", "candidate_gap", "layers", "real_layers",
             "loose", "loose_control", "loose_matched", "loose_filed_gap", *PATTERNS)}
    print(folder.name, dict(counts), stats, flush=True)
    (OUT / (folder.name + ".json")).write_text(json.dumps(dict(counts=counts, stats=stats, rows=rows), indent=2))


if __name__ == "__main__":
    assert anchors("$6.1–7.20 and 5 to 6% with 8.0x") == {"$6.1", "$7.2", "%5", "%6", "x8"}
    OUT.mkdir(parents=True, exist_ok=True)
    gpt = BASE / "h25-chatgpt"
    audit(gpt / "bench/runs" / (gpt / "0-html/run.txt").read_text().strip(), "r")
    for sample, times in [("r", ["041114", "050511"]), ("a", ["011552", "020614"])]:
        for t in times:
            audit(BASE / "runs" / ("sonnet-xbank-v3b-20261220" + t), sample)
