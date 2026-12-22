"""Replay manual coding of public book images. See docs/research/operating-pairings.md."""
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from reference_book import prepare

# One-based filing order. Roles are mutually exclusive, with the main relationship first.
BOOKS = [
    ("Studios", "0001104659-25-125664/tm2534188d1_ex99-cii", {
        "business": {"notes": [4], "single": [5, 6, 7, 11, 20, 23]},
        "deal": {"link": [8], "redacted": [9]},
        "operations": {"strip": [12, 14, 22, 25, 28, 29], "notes": [13, 15],
                       "single": [16, 21, 24, 26, 32], "link": [30], "metrics": [31]},
    }),
    ("Accelerant", "0001104659-26-120740/tm2628180d1_ex99-cv", {
        "deal": {"single": [4, 5, 7, 9], "repeat": [6], "redacted": [8]},
    }),
    ("Bumble", "0001193125-26-495326/d123773dex99cix", {
        "deal": {"redacted": [3], "single": [4, 5, 7, 9]},
        "operations": {"metrics": [6, 10], "single": [11, 12]},
    }),
    ("Clearwater", "0001193125-26-067535/d95008dex99cii", {
        "deal": {"single": [2, 3]},
        "operations": {"link": [10], "metrics": [11, 12], "single": [15, 16]},
    }),
    ("Cool", "0001140361-25-040576/ny20057455x1_exc8", {
        "deal": {"single": [5], "valuation": [6]},
        "business": {"single": [8], "metrics": [9, 11], "repeat": [10]},
    }),
    ("IHS", "0001104659-26-063825/tm2611054d2_ex99-c3", {
        "deal": {"valuation": [2]},
        "business": {"metrics": [3]},
        "operations": {"metrics": [4]},
    }),
    ("Penske", "0001140361-26-045394/ny20083135x2_exc4", {
        "business": {"repeat": [4, 5], "link": [6, 7, 14], "notes": [8, 16], "metrics": [24]},
        "operations": {"metrics": [9, 10, 12, 17, 22], "repeat": [11, 13],
                       "notes": [19, 23, 26], "strip": [21], "single": [27]},
    }),
    ("Priority", "0001213900-26-114469/ea030984401ex99-c2", {
        "business": {"single": [10]},
        "operations": {"single": [11, 13, 26], "metrics": [12, 27]},
    }),
    ("Utz", "0001193125-26-362085/d75151dex9916cxxv", {
        "deal": {"single": [4], "link": [5]},
        "operations": {"metrics": [10]},
    }),
]


def main():
    output = Path("corpus/research/operating-pairings")
    output.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    counts = defaultdict(Counter)
    shares = defaultdict(list)
    total = 0
    for issuer, source, groups in BOOKS:
        pages = sorted(i for group in groups.values() for indices in group.values() for i in indices)
        packet = prepare(Path("corpus/edgar") / source / "exhibit.htm", pages)
        data = json.dumps(packet, sort_keys=True).encode()
        (output / f"{issuer}.json").write_bytes(data)
        digest.update(data)
        total += len(packet["pages"])
        samples = {
            group: Counter({role: len(indices) for role, indices in roles.items()})
            for group, roles in groups.items()
        }
        samples["overall"] = sum(samples.values(), Counter())
        for group, sample in samples.items():
            counts[group].update(sample)
            n = sample.total() - sample["redacted"] - sample["valuation"]
            paired = sample["metrics"] + sample["repeat"] + sample["link"]
            if n:
                shares[group].append(paired / n)
            if group == "overall":
                print(issuer, paired, "/", n)
    print(total, "source images", digest.hexdigest())
    for group, sample in counts.items():
        print(group, sample, "mean per issuer", f"{mean(shares[group]):.1%}")


if __name__ == "__main__":
    main()
