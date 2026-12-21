"""Replay H25-GPT HTML layout and saved ratings offline from the repository root."""
from collections import Counter


def classify(results, task):
    def flagged(subject):
        flaws = results[task, "flaws", subject, None]["flaws"]
        return any(f["category"] in {"Occluded Content", "Content Overflow/Cut-off"} for f in flaws)

    votes = {results[task, "pair", None, order]["verdict"] for order in ("CR", "RC")}
    return flagged("candidate"), flagged("real"), votes.pop() if len(votes) == 1 else "split"


def main():
    from layout_audit import ROOT, audit, judgments, warning

    home = ROOT / "h25-chatgpt"
    counts = Counter()
    for run in ("0-html", "2-html"):
        folder = home / "bench/runs" / (home / run / "run.txt").read_text().strip()
        reviews = [judgments(f) for f in (folder, folder.with_name(folder.name + "-rejudge"))]
        rows = audit(folder)
        if len(rows) != 35 or any(not r["lines"] for r in rows.values()):
            raise ValueError(f"Unexpected HTML coverage in {run}")
        for task, row in rows.items():
            dom = warning(row)
            flags, originals, votes = zip(*(classify(j, task) for j in reviews))
            counts["DOM, flag count", dom, sum(flags)] += 1
            counts["original flag count", sum(originals)] += 1
            counts["joint votes", "DOM" if dom else "judge only" if any(flags) else "clear", votes] += 1
            if dom or any(flags) or any(originals):
                print(run, task, dom, flags, originals, votes)
    for key, count in sorted(counts.items()):
        print(*key, count)


if __name__ == "__main__":
    main()
