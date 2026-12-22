"""Matched gap diagnostics on the single surviving OpenAI native development arm."""
from collections import defaultdict
from pathlib import Path
from statistics import median
import hashlib
import json

from PIL import Image

from space_probe import ROOT, metrics

RUN = Path("corpus/bench/h25-chatgpt/bench/runs/gpt-6.1-sol-xbank-v3b-native-20261221180321")
CODING = Path("corpus/research/anatomy/coding.jsonl")


def main():
    meta = {m["accession"]: m["cik"] for m in map(json.loads, (ROOT/"manifest.jsonl").read_text().splitlines())}
    coded = {}
    for line in CODING.read_text().splitlines():
        row = json.loads(line)
        if row["source"] in ("real", "gpt_native"):
            key = row["id"], row["source"]
            assert key not in coded
            coded[key] = row
    candidates = sorted(RUN.glob("*.png"))
    assert len(candidates) == 28
    digest = hashlib.sha256()
    groups = defaultdict(list)
    by_issuer = defaultdict(list)
    for path in candidates:
        key = path.stem
        acc, name = key[:20], key[21:]
        original, = ROOT.glob(f"{acc}/*/{name}.jpg")
        a, b = (coded[key, source] for source in ("real", "gpt_native"))
        assert a["slide_type"] == b["slide_type"]
        for src, row in [(original, a), (path, b)]:
            digest.update(hashlib.sha256(src.read_bytes()).digest())
            digest.update(json.dumps(row, sort_keys=True).encode())
        with Image.open(original) as left, Image.open(path) as right:
            x, y = metrics(left), metrics(right)
        dp, dn = (b[f] - a[f] for f in ["panels", "numbers"])
        data = x[1], y[1], y[1]-x[1], dp, dn, y[7]-x[7]
        print(key, meta[acc], a["slide_type"], f"{x[1]:.1f} {y[1]:.1f} {data[2]:+.1f}",
              f'{a["panels"]}/{b["panels"]} {a["numbers"]}/{b["numbers"]}')
        by_issuer[meta[acc]].append(data)
        for group in ("all", a["slide_type"], "fewer panels" if dp < 0 else "same or more panels",
                      "fewer numbers" if dn < 0 else "same or more numbers",
                      "both fewer" if dp < 0 and dn < 0 else "others"):
            groups[group].append(data)
    groups["issuer medians"] = [list(map(median, zip(*items))) for items in by_issuer.values()]
    for label, items in groups.items():
        print(label, len(items), sum(v[2]>0 for v in items), *(round(median(col), 2) for col in zip(*items)))
    print(digest.hexdigest())


if __name__ == "__main__":
    main()
