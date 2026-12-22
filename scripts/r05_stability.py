"""Score all-pair reversals without reading the human or past model labels."""
import json
from collections import Counter
from pathlib import Path

base = Path("corpus/research/r05")
rev = base / "reverse"
keys = json.loads((rev / "key.json").read_text())
first = [json.loads(line) for line in (base/"openai.jsonl").read_text().splitlines()]
assert sorted(keys) == sorted(r["index"] for r in first if r["repeat_of"] is None)
choices, accepts, reviewers = Counter(), Counter(), Counter()
rows = []
for name, start, end in [("a",0,23), ("b",23,46), ("c",46,68)]:
    batch = [json.loads(s) for s in (rev/f"{name}.jsonl").read_text().splitlines()]
    assert [r["index"] for r in batch] == list(range(start,end))
    for b in batch:
        a = first[keys[b["index"]]]
        assert a["index"] == keys[b["index"]] and b["choice"] in ("A","B","tie")
        assert b["reason"].strip() and all(type(b[k]) is bool for k in ("accept_A", "accept_B"))
        choices[a["choice"],b["choice"]] += 1
        stable = {a["choice"],b["choice"]} == {"A","B"}
        reviewers[name,stable] += 1
        for x,y in [("A","B"),("B","A")]:
            accepts[a["accept_"+x], b["accept_"+y]] += 1
        rows.append(dict(index=a["index"], id=a["id"], original=a["choice"], reversed=b["choice"],
                         stable=stable, first=a["reason"], second=b["reason"]))
print(choices, accepts, reviewers, sum(r["stable"] for r in rows))
(rev/"comparison.json").write_text(json.dumps(rows, indent=2))
