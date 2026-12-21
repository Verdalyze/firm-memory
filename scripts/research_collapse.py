"""Offline H25-GPT paired design audit. Run as a module with Pillow and NumPy."""
import json
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

BASE = Path("corpus/bench")
ROOT = BASE / "h25-chatgpt"


def matched_pairs(rows):
    for i, j in combinations(range(len(rows)), 2):
        a, x, kind = rows[i]
        b, y, other = rows[j]
        if x and y and x != y and a != b and kind and kind == other:
            yield i, j


def balanced(groups):
    return sum(sum(v) / len(v) for v in groups.values()) / len(groups)


def routes(columns):
    for index, name in enumerate(("HTML", "native")[:(columns - 1) // 2], 1):
        yield name, slice(index, None, 2)


def study(runs, exclude=None):
    import numpy as np
    from scripts.research_visual_retrieval import bank_name, distances, scores

    rows, paths = [], []
    for key in json.loads((runs[0] / "run.json").read_text())["tasks"]:
        t = json.loads((BASE / "tasks" / f"{key}.json").read_text())
        bank = bank_name(t["bank"])
        candidates = [directory / f"{key}.jpg" for directory in runs]
        if t["slide_type"] != exclude and bank and all(p.exists() for p in candidates):
            rows.append((t["accession"], bank, t["slide_type"]))
            paths.append([BASE.parent / t["slide"], *candidates])
    pairs = list(matched_pairs(rows))
    deals = sorted({rows[i][0] for pair in pairs for i in pair})
    print(len(rows), "eligible,", len({i for pair in pairs for i in pair}), "paired,", len(deals), "deals",
          Counter(rows[i][2] for i, j in pairs))
    matrices = []
    for column in zip(*paths):
        _, full, body = distances([{"file": p} for p in column])
        matrices.append([*scores(full), *scores(body)])
    # Compute each repeat separately so two renders of the same page never meet.
    for metric, matrix in zip(("color", "ink", "edge", "body_color", "body_ink", "body_edge"),
                              np.array(matrices).transpose(1, 0, 2, 3)):
        groups = defaultdict(list)
        for i, j in pairs:
            groups[tuple(sorted((rows[i][0], rows[j][0])))].append(matrix[:, i, j])
        means = balanced(groups)
        loo = np.array([balanced({k: v for k, v in groups.items() if deal not in k})
                        for deal in deals])
        print(metric, len(groups), means.round(3))
        for route, repeats in routes(len(means)):
            delta = loo[:, repeats].mean(axis=1) - loo[:, 0]
            print(route, "gap, leave-one-deal-out min/max",
                  np.round([means[repeats].mean() - means[0], delta.min(), delta.max()], 3))


if __name__ == "__main__":
    folders = [ROOT / "bench/runs" / name for name, _ in json.loads((ROOT / "results.json").read_text())["runs"]]
    if [json.loads((d / "run.json").read_text())["route"] for d in folders] != ["html", "native"] * 2:
        raise ValueError("Expected alternating H25-GPT blocks")
    study(folders)
    study(folders[::2])
    study(folders, exclude="precedent transactions")
