"""Validate blind batches, report swaps and prepare local custodian handoff."""
import collections
import json
from pathlib import Path

folder = Path("corpus/research/r05")
pairs = json.loads(Path("docs/research/wave2-j/pairs.json").read_text())
votes = {}
for j, batch in enumerate("abc"):
    records = [json.loads(line) for line in (folder / f"{batch}.jsonl").read_text().splitlines()]
    assert [r["index"] for r in records] == list(range(j*26, j*26+26))
    for r in records:
        assert r["choice"] in ("A", "B", "tie") and r["reason"].strip()
        assert all(isinstance(r[k], bool) for k in ("accept_A", "accept_B"))
        p = pairs[r["index"]]
        votes[p["id"]] = {**p, **r}

assert len(votes) == 78
unique = [r for r in votes.values() if r["repeat_of"] is None]
print("unique", len(unique), collections.Counter(r["choice"] for r in unique))
print("acceptances", sum(r["accept_A"] + r["accept_B"] for r in unique), 2*len(unique))
counts = collections.Counter()
for r in votes.values():
    if r["repeat_of"] is not None:
        p = votes[r["repeat_of"]]
        assert (p["left"],p["right"]) == (r["right"],r["left"])
        same = r["index"]//26 == p["index"]//26
        if "tie" in (p["choice"],r["choice"]):
            outcome = "both ties" if r["choice"] == p["choice"] else "one tie"
        else:
            outcome = "agree" if r["choice"] != p["choice"] else "reverse"
        counts[same, outcome] += 1
print("same batch, outcome", counts)
(folder / "openai.jsonl").write_text("".join(json.dumps(r)+"\n" for r in votes.values()))
