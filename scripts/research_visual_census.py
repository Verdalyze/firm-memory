"""Offline descriptive census of existing EDGAR annotations, grouped by issuer."""
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

# Only use slide types that describe subject matter without naming the graphic.
QUESTIONS = {
    "Public peers": r"trading comps",
    "Past deals": r"precedent transactions",
    "DCF": r"dcf( analysis)?|discounted cash flow",
    "Cost of capital": r"wacc( analysis| calculation| derivation)?",
    "Offer terms": r"transaction overview|transaction terms summary",
    "Share performance": r"(relative )?(share|stock) price performance",
    "Forecasts": r"(financial|management) projections( summary| overview)?|forecast summary",
    "Financial summary": r"financial (summary|overview|performance summary)",
    "Street targets": r"(equity research )?analyst price target(s| summary| overview)",
    "Ownership": r"(shareholder|ownership) (analysis|overview|summary)",
    "Valuation summary": r"valuation summary",
    "Premiums": r"premiums?( paid)? analysis",
    "Market context": r"(industry|market) overview",
}

# First match per tag. A single page may contain several families.
RULES = {
    "sensitivity": r"sensitivit\w* (table|grid|matri)|heat ?map",
    "table": r"\btables?\b|\bmatri(x|ces)\b",
    "range": r"football[ -]field|range (bar|chart|plot)|tornado",
    "waterfall": r"waterfall|bridge chart",
    "stacked": r"stacked (bar|column)",
    "line": r"\bline (chart|graph|plot)|time.series",
    "histogram": r"histogram",
    "bar": r"\b(bars?|columns?)\b",
    "area": r"area chart",
    "scatter": r"scatter|dot plot|bubble chart",
    "pie": r"\b(pie|doughnut|donut)\b",
    "timeline": r"timeline|gantt",
    "logos": r"\blogos?\b",
}


def question(label):
    label = " ".join(label.lower().split())
    return next((q for q, pattern in QUESTIONS.items() if re.fullmatch(pattern, label)), None)


def families(tags):
    result = set()
    for tag in tags:
        for family, pattern in RULES.items():
            if re.search(pattern, tag.lower()):
                result.add(family)
                if family == "line" and "volume bar" in tag.lower():
                    result.add("bar")
                if "line overlay" in tag.lower():
                    result.add("line")
                break
    return result


def rates(groups, *, pairs=False):
    counts = {issuer: Counter(f for row in pages for f in row) for issuer, pages in groups.items()}
    n = sum(map(len, groups.values()))
    summary = {
        "issuers": len(groups),
        "pages": n,
        "page": {f: sum(c[f] for c in counts.values()) / n for f in RULES},
        "issuer": {f: mean(c[f] / len(groups[i]) for i, c in counts.items()) for f in RULES},
    }
    if pairs:
        summary["with_table"] = {
            f: mean(sum(f in row and "table" in row for row in rows) / len(rows)
                    for rows in groups.values()) for f in RULES if f != "table"
        }
    return summary


def evaluate(by_question):
    all_pages = defaultdict(list)
    for groups in by_question.values():
        for issuer, pages in groups.items():
            all_pages[issuer].extend(pages)
    folds = {}
    if len(all_pages) < 2:
        return folds
    for held, pages in all_pages.items():
        baseline = rates({i: p for i, p in all_pages.items() if i != held})["issuer"]
        fold = {"pages": len(pages), "supported": 0, "global": 0, "question": 0, "pooled": 0}
        for groups in by_question.values():
            if held not in groups:
                continue
            train = {i: p for i, p in groups.items() if i != held}
            if len(train) >= 3:
                fold["supported"] += len(groups[held])
                prior = rates(train)
            else:
                prior = {"issuer": baseline, "page": baseline}
            for method, probs in (("global", baseline), ("question", prior["issuer"]), ("pooled", prior["page"])):
                fold[method] += sum((probs[f] - (f in row)) ** 2 for row in groups[held] for f in RULES)
        for method in ("global", "question", "pooled"):
            fold[method] /= len(pages) * len(RULES)
        folds[held] = fold
    return folds


def census(root):
    manifest = {r["accession"]: r["cik"] for r in map(json.loads, (root / "manifest.jsonl").read_text().splitlines())}
    by_question = defaultdict(lambda: defaultdict(list))
    seen = set()
    counts = Counter()
    unmapped = Counter()
    for path in sorted(root.glob("*/*/*.json")):
        counts["annotations"] += 1
        digest = hashlib.sha256(path.with_suffix(".jpg").read_bytes()).digest()
        if digest in seen:
            counts["duplicates"] += 1
            continue
        seen.add(digest)
        data = json.loads(path.read_text())
        q = question(data["slide_type"])
        if q:
            tags = data["chart_types"]
            counts["empty"] += not tags
            counts["unmapped"] += bool(tags) and not families(tags)
            unmapped.update(tag for tag in tags if not families([tag]))
            by_question[q][manifest[path.parent.parent.name]].append(families(tags))
    return {
        "counts": counts,
        "questions": {q: rates(groups, pairs=True) for q, groups in by_question.items()},
        "folds": evaluate(by_question),
        "unmapped_tags": unmapped.most_common(),
    }


if __name__ == "__main__":
    result = census(Path("corpus/edgar"))
    out = Path("corpus/research/census")
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(result, indent=2) + "\n")
