"""Read-only audit of the first complete H25-GPT HTML block. Requires Pillow and NumPy."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path("corpus/bench/h25-chatgpt")


def comparison(a, b):
    return 1 if a > b else 0 if a < b else .5


def neighbors(meta, i, exclude_bank, limit=None):
    deal, bank = meta[i]
    return [j for j, (d, b) in enumerate(meta[:limit]) if d != deal and (not exclude_bank or b != bank)]


def measure(paths, meta, margin, exclude_bank, limit=None):
    import numpy as np
    from PIL import Image

    features = []
    for path in paths:
        with Image.open(path) as image:
            x, y = [round(v * margin) for v in image.size]
            grid = image.convert("L").crop((x, y, image.width-x, image.height-y))
            ink = 255. - np.asarray(grid.resize((32, 24), Image.Resampling.BOX), dtype=float)
            features.append(ink.ravel() / np.linalg.norm(ink))
    similarities = np.array(features) @ np.array(features).T
    scores = []
    for i, row in enumerate(similarities):
        pool = neighbors(meta, i, exclude_bank, limit)
        # Each task contributes one candidate followed by its reference.
        near = [sorted((row[j] for j in pool if j % 2 == label), reverse=True)[:3]
                for label in (0, 1)]
        assert all(len(top) == 3 for top in near)
        scores.append(float(np.mean(near[0]) - np.mean(near[1])))
    return scores


def rank(scores):
    return [comparison(a, b) for a, b in zip(scores[::2], scores[1::2])]


def main():
    run = (ROOT / "0-html/run.txt").read_text().strip()
    folder = ROOT / "bench/runs" / run
    logs = []
    for d in (folder, folder.with_name(run + "-rejudge")):
        records = [json.loads(s) for s in (d / "judgements.jsonl").read_text().splitlines()]
        lookup = {(r["task"], r["kind"], r["subject"] or r["order"]): r["result"] for r in records}
        assert len(lookup) == len(records) == 245
        logs.append(lookup)
    paths, meta, scores, choices = [], [], [], []
    for tid in Path("corpus/bench/set-r.txt").read_text().splitlines():
        task = json.loads(Path(f"corpus/bench/tasks/{tid}.json").read_text())
        paths.extend((folder / (tid + ".jpg"), ROOT / task["slide"]))
        meta.extend([(task["accession"], task["bank"])] * 2)
        for subject in ("candidate", "real"):
            scores.append([log[tid, "ai", subject]["p_ai"] for log in logs])
        choices.append([log[tid, "pair", order]["verdict"] for log in logs for order in ("CR", "RC")])
    mean = [(a+b)/2 for a, b in scores]
    for i, label in enumerate(("generated", "filed")):
        print(label, ">=.5", sum(v >= .5 for v in mean[i::2]), "flips",
              sum((a >= .5) != (b >= .5) for a, b in scores[i::2]))
    ai = rank(mean)
    print("AI paired", Counter(ai))
    orders = [tuple(x[k:k+2]) for x in choices for k in (0, 2)]
    print("order", Counter(orders))
    wins = [a for a, x in zip(ai, choices) if set(x) == {"better"}]
    print("unanimous board wins by AI rank", Counter(wins))
    for margin in (0, .15):
        for exclude in (False, True):
            visual = rank(measure(paths, meta, margin, exclude))
            print(margin, exclude, Counter(visual), "agreement",
                  Counter(v for v, a in zip(visual, ai) if a == v and a != .5))


    from PIL import Image, ImageStat
    limit = len(paths)
    for block in ("1-native", "2-html", "3-native"):
        name = (ROOT / block / "run.txt").read_text().strip()
        for path in sorted((ROOT / "bench/runs" / name).glob("*.jpg")):
            task = json.loads(Path(f"corpus/bench/tasks/{path.stem}.json").read_text())
            paths.extend((path, ROOT / task["slide"]))
            meta.extend([(task["accession"], task["bank"])] * 2)
    ink = []
    for path in paths:
        with Image.open(path) as image:
            ink.append(255 - ImageStat.Stat(image.convert("L")).mean[0])
    grid = measure(paths, meta, 0, True, limit)
    for section in [slice(0, limit), slice(limit, None)]:
        sub = grid[section]
        print("transfer", Counter(rank(sub)), "generated positive", sum(s > 0 for s in sub[::2]),
              "filed positive", sum(s > 0 for s in sub[1::2]), "generated darker", Counter(rank(ink[section])))




def majority(votes):
    return next((v for v in "GF" if votes.count(v) >= 2), "U")

def pilot(seed, generated, ballots):
    size = len(ballots[0])
    votes = [[] for _ in range(size)]
    # Orders captured at sampling time, with candidate indices first in the answer key.
    orders = {
        81: [[0,4,7,10,6,1,3,11,5,2,8,9], [1,11,3,7,9,10,2,4,5,6,8,0], [7,11,10,3,5,1,9,8,4,6,0,2]],
        82: [[7,4,8,0,3,2,6,5,1], [7,1,4,8,6,5,2,3,0], [0,1,4,5,2,6,3,7,8]],
    }
    for ballot, order in zip(ballots, orders[seed], strict=True):
        for label, idx in zip(ballot, order, strict=True):
            votes[idx].append(label)
    truth = "G" * generated + "F" * (size-generated)
    print("pilot", seed, "truth", truth, "majority", "".join(map(majority, votes)),
          "abstentions", sum(row.count("U") for row in votes))


if __name__ == "__main__":
    main()
    pilot(81, 6, ["GGFFFGGFGGFF", "GFGFFFGGGFFG", "FFFGGGFFGFGG"])
    pilot(82, 4, ["FFUGGGFFG", "FGFFFFGGG", "GGFFGFGFF"])
