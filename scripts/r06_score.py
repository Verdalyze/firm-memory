"""Score the two R06 replays without reading historical judgments."""
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import mean

BASE = Path("docs/research/wave2-j")
FRAMES = Path("corpus/research/r05")
RUN = Path("corpus/research/r06")


def winner(row):
    return {"A": row["left"], "B": row["right"], "tie": None}[row["choice"]]


def read_batch(model, pairs):
    votes = [json.loads(line) for line in (RUN / f"astra{model}.jsonl").read_text().splitlines()]
    if sorted(v["index"] for v in votes) != list(range(len(pairs))):
        raise ValueError(f"Missing or duplicate indices in {model}. Report coverage separately.")
    rows = []
    for pair, vote in zip(pairs, sorted(votes, key=lambda v: v["index"])):
        if (vote.keys() & pair.keys() or vote["choice"] not in ("A", "B", "tie")
                or not vote["reason"].strip()
                or any(type(vote[k]) is not bool for k in ("accept_A", "accept_B"))):
            raise ValueError(f"Invalid record in {model} at {vote['index']}")
        rows.append(pair | vote)
    return rows


def main():
    pairs = json.loads((BASE / "pairs.json").read_text())
    key = json.loads((FRAMES / "key.json").read_text())
    if len(pairs) != 78 or key != {f"{i:02}": p["id"] for i, p in enumerate(pairs)}:
        raise ValueError("Unexpected frame assignments")
    digest = hashlib.sha256()
    for name in sorted(key):
        path = FRAMES / f"{name}.png"
        digest.update(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path}\n".encode())
    if digest.hexdigest() != "6c138375edef87a75f64141b187104861cb787589179f61551b40c36dbd935e0":
        raise ValueError("Unexpected frame digest")
    family = {v["vid"]: v["family"] for v in json.loads((BASE / "variants.json").read_text())}
    originals = {p["id"]: p for p in pairs if p["repeat_of"] is None}
    if len(originals) != 68 or len({p["id"] for p in pairs}) != 78:
        raise ValueError("Unexpected pair IDs")
    for p in pairs:
        if family[p["left"]] != family[p["right"]]:
            raise ValueError("Cross-family pair")
        if p["repeat_of"] is not None:
            prev = originals[p["repeat_of"]]
            if (p["left"], p["right"]) != (prev["right"], prev["left"]):
                raise ValueError("Invalid repeat")
    batches = {m: read_batch(m, pairs) for m in ("63", "62")}
    for model, rows in batches.items():
        first = {r["id"]: r for r in rows if r["repeat_of"] is None}
        repeats = [r for r in rows if r["repeat_of"] is not None]
        stable = sum(winner(r) is not None and winner(r) == winner(first[r["repeat_of"]])
                     for r in repeats)
        accepted = sum(r["accept_A"] + r["accept_B"] for r in first.values())
        print(model, Counter(r["choice"] for r in first.values()), "stable", stable, "accepted", accepted)
        (RUN / f"matched{model}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))

    total, same = Counter(), Counter()
    acceptance_differences = 0
    for a, b in zip(*batches.values()):
        if a["repeat_of"] is None:
            acceptance_differences += sum(a[k] != b[k] for k in ("accept_A", "accept_B"))
            group = family[a["left"]]
            total[group] += 1
            same[group] += winner(a) is not None and winner(a) == winner(b)
    print("acceptance differences", acceptance_differences)
    print("same", sum(same.values()), "macro", mean(same[k] / total[k] for k in total))
    for group in sorted(total):
        print(group, same[group], total[group])


if __name__ == "__main__":
    main()
