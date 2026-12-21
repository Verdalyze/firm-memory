"""Offline open-reference experiment on two five-price sensitivity tables."""
import json
import re
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from scripts.reference_book import prepare

BOOKS = {
    "IHS": ("0001104659-26-063825/tm2611054d2_ex99-c2", 3),
    "Bowhead": ("0001140361-26-034886/ny20080231x2_ex-c10", 13),
}


def interval(token):
    center = Fraction(token)
    radius = Fraction(1, 2 * 10 ** len(token.partition(".")[2]))
    return center - radius, center + radius


def reconcile(prices, metric, outputs):
    """Invert rounded ratios and intersect the possible common denominators."""
    low, high = interval(metric)
    units = {token.rstrip(")")[-1:] for token in outputs}
    if low <= 0 or units not in ({"%"}, {"x"}):
        raise ValueError("Expected positive metric and one unit")
    conflicts = []
    lower, upper = low, high
    for i, (price, token) in enumerate(zip(prices, outputs, strict=True), 1):
        if token.startswith("(") and token.endswith(")"):
            token = "-" + token[1:-1]
        a, b = interval(token[:-1])
        if token.endswith("%"):
            a, b = 1 + a / 100, 1 + b / 100
        if a <= 0 or Fraction(price) <= 0:
            raise ValueError("Expected positive price and ratio")
        left, right = Fraction(price) / b, Fraction(price) / a
        if left > high or right < low:
            conflicts.append(i)
        lower, upper = max(lower, left), min(upper, right)
    return dict(compatible=lower <= upper, cell_conflicts=conflicts,
                lower=str(lower), upper=str(upper))


def rows(text):
    """Read the two inspected SEC text layouts. No numeric answer key."""
    text = " ".join(text.split())
    header = re.search(r"(?:Offer price|Purchase Price Metric)((?: \$\d+\.\d+){5})(?= %? ?[Pp]remium)", text)
    if not header:
        raise ValueError("Expected five scenario prices")
    prices = header[1].replace("$", "").split()
    result = []
    pattern = (r"(% premium to [^$%]+?|Premium to Current Price|Price / \d{4}E PF \w+)"
               r" \$?(\d+\.\d+)((?: (?:\(\d+%\)|\d+(?:\.\d+)?[%x])){5})(?! \(?\d+(?:\.\d+)?[%x])(?= |$)")
    for label, metric, outputs in re.findall(pattern, text):
        result.append((label, prices, metric, outputs.split()))
    expected = 7 if header[0].startswith("Offer") else 5
    if len(result) != expected or len({row[0] for row in result}) != expected:
        raise ValueError("Unexpected sensitivity row coverage")
    return result


def experiment(prices, metric, outputs):
    baseline = reconcile(prices, metric, outputs)
    trials = []
    if baseline["compatible"]:
        for i, token in enumerate(outputs):
            if i:
                swapped = outputs.copy()
                swapped[i-1], swapped[i] = swapped[i], swapped[i-1]
                trials.append(("swap", i, swapped))
            value = Decimal(token.replace("(", "-").rstrip(")")[:-1])
            for delta in (-1, 1):
                changed = outputs.copy()
                changed[i] = str(value + Decimal(delta).scaleb(value.as_tuple().exponent)) + token.rstrip(")")[-1]
                trials.append(("step", i+1, changed))
    return dict(prices=prices, metric=metric, outputs=outputs, **baseline,
                trials=[dict(kind=kind, column=i, outputs=changed,
                             **reconcile(prices, metric, changed))
                        for kind, i, changed in trials])


if __name__ == "__main__":
    out = Path("corpus/research/reconcile")
    out.mkdir(exist_ok=True, parents=True)
    for name, (folder, page) in BOOKS.items():
        packet = prepare(Path("corpus/edgar") / folder / "exhibit.htm", [page])
        (out / f"{name}.json").write_text(json.dumps(packet, indent=2))
        results = {label: experiment(*args)
                   for label, *args in rows(packet["pages"][page-1]["text"])}
        (out / f"{name}-audit.json").write_text(json.dumps(results, indent=2))
        print(name, "compatible rows", sum(r["compatible"] for r in results.values()), "/", len(results))
        for kind in ("swap", "step"):
            sample = [t for r in results.values() for t in r["trials"] if t["kind"] == kind]
            print(kind, len(sample), "trials,", sum(bool(t["cell_conflicts"]) for t in sample),
                  "individual flags,", sum(not t["compatible"] for t in sample), "joint flags")
