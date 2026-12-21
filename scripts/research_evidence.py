"""Combine passage retrieval with independent claim validation and measure abstention."""
from collections import Counter
import json
from pathlib import Path

from research_claims import PAIRS, ROOT, numbers, study

OUT = Path("corpus/research/fusion")


def main():
    cases = study()
    for sample in ["r", "a"]:
        rows = json.loads((OUT / f"{sample}.json").read_text())["rows"]
        results = []
        for suffix, _, _, _, _, _, x, y in PAIRS:
            for row in rows:
                if not row["id"].endswith(suffix):
                    continue
                facts = json.loads((ROOT / "tasks" / (row["id"] + ".json")).read_text())["facts"]
                proxy = (Path("corpus/edgar") / row["deal"] / "proxy.txt").read_text()
                start = proxy.index(facts)
                for method, offsets in row["offsets"].items():
                    # Count only numbers within the named source section for evaluation.
                    blocks = [proxy[max(i, start):min(i+2000, start+len(facts))] for i in offsets
                              if i < start+len(facts) and i+2000 > start]
                    available = Counter(numbers(x + " " + y)) <= Counter(numbers(" ".join(blocks)))
                    for case in cases:
                        if case["task"] != row["id"]:
                            continue
                        for check in ["numeric","majority","bound"]:
                            decision = ("accept" if case["checks"][check] else "reject") if available else "abstain"
                            results.append(dict(task=row["id"], method=method, check=check,
                                                valid=case["valid"], variant=case["variant"], decision=decision))
        (OUT / f"evidence-{sample}.json").write_text(json.dumps(results, indent=2))
        for method in rows[0]["offsets"]:
            for check in ["numeric","majority","bound"]:
                selected = [r for r in results if r["method"]==method and r["check"]==check]
                print(sample, method, check, len({r["task"] for r in selected if r["decision"]!="abstain"}),
                      *(dict(Counter(r["decision"] for r in selected if r["valid"]==v)) for v in (True,False)))


if __name__ == "__main__":
    main()
