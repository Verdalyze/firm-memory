"""R04 deterministic step-chart engineering controls. No model calls."""
import hashlib
import itertools
import json
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

ROOT = Path("corpus/research/r04")


def cases():
    for unit, n, k, pattern in itertools.product(
            ["fraction", "usd_m", "number"], [3, 12, 60], [2, 3],
            ["separate", "cross", "ends", "shared", "flat", "negative"]):
        rows = [["Date"] + [f"{2025+j}E" for j in range(k)]]
        for i in range(n):
            day = date(2024, 1, 1) + timedelta(days=i*5 + i*i//8)
            vals = []
            for j in range(k):
                v = 3200 + 400*j + (i*73 % 271)
                if pattern == "cross":
                    v = 3500 + (j-1)*(1000 - 2000*i//(n-1))
                if pattern == "ends" and i in (0, n-1):
                    v = 3300
                if pattern == "shared" and n//3 <= i < 2*n//3:
                    v = 3210
                if pattern == "flat":
                    v = 3000
                if pattern == "negative":
                    v -= 3700
                vals.append(str(Decimal(v) / (10000 if unit == "fraction" else 10)))
            rows.append([day.isoformat()] + vals)
        yield dict(name=f"{unit}-{n}-{k}-{pattern}", unit=unit, rows=rows)


def manifest():
    packet = Path("corpus/research/studio/operating/packet.json")
    image = Path(Path("corpus/research/transfer5/map-boson.txt").read_text().splitlines()[0])
    inputs = [hashlib.sha256(p.read_bytes()).hexdigest() for p in (packet, image)]
    return hashlib.sha256(json.dumps([inputs, list(cases())], sort_keys=True).encode()).hexdigest()


if __name__ == "__main__":
    print(manifest())
