"""Offline controlled claim mutations. Run from repo root with Python 3.10+."""
import json
import re
from collections import Counter
from pathlib import Path
from statistics import mean

ROOT = Path("corpus/bench")
OUT = Path("corpus/research/claims")
# Suffix, mutation family, two labels and their paraphrases, two ordered values.
PAIRS = [
    ("c3img005", "method", "Trading multiples", "DCF", "Market multiples", "Discounted cash flow", "$8.40–$16.40", "$6.80–$9.90"),
    ("ciislide18", "case", "Street consensus", "Financial projections", "Analyst consensus", "Management projections", "$4.27–$5.12", "$6.19–$7.23"),
    ("g10665dsp033", "year", "FY2026 EPS", "FY2027 EPS", "Fiscal year 2026 EPS", "Fiscal year 2027 EPS", "$1.86", "$2.51"),
    ("c2p25g1", "date", "Dayforce", "Sapiens", "Dayforce Inc.", "Sapiens International", "August 21, 2025", "August 13, 2025"),
    ("stamp052", "metric", "TTM revenue", "TTM EBITDA", "Trailing revenue", "Trailing EBITDA", "$105,434", "$14,803"),
    ("g847314g00g06", "method", "52-week trading", "Analyst targets", "Trailing 52-week trading", "Analyst price targets", "$4.70–$8.50", "$5.25–$11.00"),
    ("g75151ex16cxxvp11g1", "method", "DCF", "Public companies", "Discounted cash flow", "Trading peers", "$10.60–$14.80", "$5.70–$9.00"),
    ("cxxvimg007", "year", "2026E adjusted EBITDA", "2027E adjusted EBITDA", "2026 estimated adjusted EBITDA", "2027 estimated adjusted EBITDA", "$12.70–$18.93", "$12.60–$19.31"),
    ("ciiislide13", "year", "LTM EBITDA", "2026E EBITDA", "Trailing EBITDA", "2026 estimated EBITDA", "$219.6M–$227.9M", "$267.3M–$278.5M"),
    ("exc10img27", "year", "2025 EBITDA", "2026 EBITDA", "EBITDA for 2025", "EBITDA for 2026", "$5.89–$13.80", "$3.72–$10.59"),
    ("g63318page103", "year", "2025E EBITDAR", "2026E EBITDAR", "2025 estimated EBITDAR", "2026 estimated EBITDAR", "7.7x–8.7x", "6.9x–7.9x"),
    ("g123773g33q33", "case", "Street consensus", "Risk-adjusted case", "Street estimates", "Risk-adjusted scenario", "$2.24–$5.04", "$2.06–$4.73"),
]
NUM = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")


def numbers(s):
    return NUM.findall(s)


def variants(a, b, alt_a, alt_b, x, y):
    yield "original", True, f"{a} {x}\n{b} {y}"
    yield "row_order", True, f"{b} {y}\n{a} {x}"
    yield "value_first", True, f"{x} for {a}\n{y} for {b}"
    yield "paraphrase", True, f"{alt_a} {x}\n{alt_b} {y}".replace("–", " to ")
    yield "parallel", True, f"{a} and {b} imply {x} and {y}, respectively"
    yield "swap", False, f"{a} {y}\n{b} {x}"
    yield "swap_paraphrase", False, f"{alt_a} {y}\n{alt_b} {x}".replace("–", " to ")
    yield "swap_parallel", False, f"{a} and {b} imply {y} and {x}, respectively"
    if "–" in x:
        lo, hi = x.split("–")
        low, high = y.split("–")
        yield "high_swap", False, f"{a} {lo}–{high}\n{b} {low}–{hi}"
        yield "reversed", False, f"{a} {hi}–{lo}\n{b} {y}"


def normalize(s):
    s = s.lower().replace("–", " to ")
    for old, new in [("discounted cash flow", "dcf"), ("fiscal year ", "fy"),
                     ("trailing ", "ttm "), ("ltm ", "ttm "), (" estimated ", "e "),
                     ("analyst price targets", "analyst targets"), ("risk-adjusted scenario", "risk-adjusted case"),
                     ("analyst consensus", "street consensus"), ("management projections", "financial projections")]:
        s = s.replace(old, new)
    return s


def checks(a, b, x, y, text):
    claims = [(normalize(a), normalize(x)), (normalize(b), normalize(y))]
    lines = normalize(text).splitlines()
    numeric = Counter(numbers(x + " " + y)) <= Counter(numbers(text))
    local = all(any(label in line and Counter(numbers(value)) <= Counter(numbers(line))
                    for line in lines) for label, value in claims)
    ordered = all(any(label in line and value in line for line in lines) for label, value in claims)
    # Require one unique label per row before trusting an ordered value.
    bound = all(any(label in line and other not in line and value in line for line in lines)
                for (label, value), (other, _) in (claims, claims[::-1]))
    parallel = bool(re.fullmatch(r"(.+) and (.+) imply (.+) and (.+), respectively", normalize(text)))
    if parallel:
        left, right = normalize(text).removesuffix(", respectively").split(" imply ")
        bound = sorted(zip(left.split(" and "), right.split(" and "))) == sorted(claims)
    return dict(numeric=numeric, local=local, ordered=ordered, bound=bound,
                majority=sum([numeric, local, bound]) >= 2, strict=numeric and local and bound)


def study():
    splits = {tid: sample for sample in ("r", "a")
              for tid in (ROOT / f"set-{sample}.txt").read_text().splitlines()}
    cases = []
    for suffix, family, a, b, aa, bb, x, y in PAIRS:
        tid, = [name for name in splits if name.endswith(suffix)]
        doc = json.loads((ROOT / "tasks" / f"{tid}.json").read_text())
        assert doc["approved"]
        assert Counter(numbers(x + " " + y)) <= Counter(numbers(doc["facts"])), tid
        for variant, valid, text in variants(a, b, aa, bb, x, y):
            assert Counter(numbers(text)) == Counter(numbers(" ".join([a, b, x, y])))
            cases.append(dict(task=tid, split=splits[tid], family=family, variant=variant,
                              valid=valid, text=text, checks=checks(a, b, x, y, text)))
    return cases


if __name__ == "__main__":
    rows = study()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(rows, indent=2))
    for split in ("r", "a", "all"):
        sample = [r for r in rows if split in ("all", r["split"])]
        print(split, Counter(r["valid"] for r in sample))
        for key in rows[0]["checks"]:
            rates = [mean(r["checks"][key] == valid for r in sample if r["valid"] == valid)
                     for valid in (True, False)]
            print(key, *(round(100 * v, 2) for v in [*rates, mean(rates)]))
        print(Counter(r["variant"] for r in sample if r["checks"]["bound"] != r["valid"]))
