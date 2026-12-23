"""Reconcile saved AUTO-bench plans to drawn pages, counting missing inputs against completion."""
import argparse
import json
from collections import Counter
from pathlib import Path


def report(base):
    plans = json.loads((base / "plan-all.json").read_text())
    scores = json.loads((base / "score-all.json").read_text())["per deck"]
    index = {s["deck"]: s for s in scores}
    assert len(plans) == len(index) == len({p["deck"] for p in plans})
    totals = {}
    missing = Counter()
    paired = {}
    for plan in plans:
        name = plan["deck"]
        score = index[name]
        split = score["split"]
        group = name.split("@")[0]
        pending = Counter(plan["contents"])
        counts = Counter(decks=1, frames=sum(pending.values()))
        for row in plan["pages"]:
            path = base / "decks" / name / Path(row["out"]).with_suffix(".json").name
            page = json.loads(path.read_text())
            if "error" in page:
                continue
            assert pending[row["content"]] > 0
            pending[row["content"]] -= 1
            counts["drawn"] += 1
            counts["fallback"] += row["fallback"]
            counts["flagged"] += bool(page["collisions"] or page["overflow"])
        assert (counts["drawn"], counts["frames"], counts["fallback"]) == (
            score["pages"], score["frames"], score["fallback pages"])
        counts["missing"] = sum(pending.values())
        counts["complete"] = int(not counts["missing"])
        counts["complete_unflagged"] = int(not counts["missing"] and not counts["flagged"])
        if split == "heldout":
            missing.update(pending)
        family, canvas = name.rsplit("@", 1)
        pair = paired.setdefault((split, family), {})
        assert canvas not in pair
        pair[canvas] = (tuple(plan["contents"]), counts["complete_unflagged"])
        for key in (split, f"{split}/{group}", f"{split}/{canvas}", f"{split}/{plan['house']}"):
            totals.setdefault(key, Counter()).update(counts)
    for key, counts in sorted(totals.items()):
        print(key, dict(counts))
    for part in ("dev", "heldout"):
        outcomes = Counter()
        for (split, _), variants in paired.items():
            if split != part:
                continue
            a, b = variants["1056"], variants["1600"]
            assert a[0] == b[0]
            outcomes[a[1], b[1]] += 1
        print(part, "paired complete and unflagged (1056, 1600)", outcomes)
    print("Held-out omissions", [(k, v) for k, v in missing.most_common() if v])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    report(parser.parse_args().base)
