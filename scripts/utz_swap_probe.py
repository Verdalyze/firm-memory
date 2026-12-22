"""Exploratory swaps in the extracted Utz price grid, entirely in memory."""

import json
import re
import subprocess
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = Path("corpus/research/utz-transfer")
SOURCE = Path("corpus/edgar/0001193125-26-362085/d75151dex9916cxxv")
# Transcribed from printed page 12, in cents. June 18 then July 17.
# Benchmarks, DCF, future price, peers, precedents, premiums, trading, analyst range + median.
READING = [
    [
        (705, 1410),
        (1110, 1550),
        (765, 1210),
        (450, 855),
        (1025, 1325),
        (915, 1055),
        (678, 1467),
        (850, 1500, 1200),
    ],
    [
        (721, 1425),
        (1060, 1480),
        (785, 1145),
        (570, 900),
        (1015, 1315),
        (935, 1080),
        (678, 1467),
        (800, 1500, 1050),
    ],
]
KEY = {
    (d, r, s): v for d, rows in enumerate(READING) for r, row in enumerate(rows) for s, v in enumerate(row)
}


def read_grid(pdf):
    data = subprocess.check_output(["pdftotext", "-bbox", str(pdf), "-"])
    (page,) = ET.fromstring(data).findall(".//{*}page")
    cells = defaultdict(list)
    for w in page.findall(".//{*}word"):
        if not re.fullmatch(r"\$\d+\.\d\d", w.text or ""):
            continue
        x, y = (float(w.get(k + "Min")) for k in ("x", "y"))
        if not (130 < x < 560 and 88 < y < 470):
            continue
        date = int(x > 350)
        row = 0 if 88 < y < 120 else 8 if 430 < y < 440 else round((y - 150) / 50) + 1
        cells[date, row].append((x, int(w.text[1:].replace(".", ""))))
    grid = {}
    for (date, row), values in cells.items():
        for s, (_, v) in enumerate(sorted(values)):
            grid[date, min(row, 7), s + (2 if row == 8 else 0)] = v
    return grid


def swap(grid, a, b):
    return {**grid, a: grid[b], b: grid[a]}


def checks(grid):
    flags = set()
    for name, dims in (("page", ()), ("date", (0,)), ("method", (1,)), ("slot", (0, 1, 2))):

        def counts(data, dims=dims):
            return Counter((tuple(key[i] for i in dims), v) for key, v in data.items())

        if counts(grid) != counts(KEY):
            flags.add(name)
    for d in range(2):
        for r in range(8):
            lo, hi = grid.get((d, r, 0)), grid.get((d, r, 1))
            if lo is None or hi is None or lo > hi or (r == 7 and not lo <= grid.get((d, r, 2), -1) <= hi):
                flags.add("order")
    return flags


def whole_ranges(grid):
    # Only compare like-width rows. Analyst ranges carry a median too.
    for methods, width in ((range(1, 7), 2), ([7], 3)):
        for a, b in combinations([(d, r) for d in range(2) for r in methods], 2):
            trial = grid
            for i in range(width):
                trial = swap(trial, (*a, i), (*b, i))
            if trial != grid:
                yield trial


def main():
    packet = json.loads((BASE / "reference.json").read_text())
    page = packet["pages"][11]
    assert (
        sha256((SOURCE / page["image"]).read_bytes()).hexdigest()
        == page["sha256"]
        == "a980a282a9486b7e77ce0556ef4c33e62c7959f4076e42b47f6c1251f0f89c5d"
    )
    for name in ("Utz-ranges.pdf", "Utz-ranges-v2.pdf"):
        grid = read_grid(BASE / name)
        assert not checks(grid), name
        scores = Counter()
        for a, b in combinations(grid, 2):
            flags = checks(swap(grid, a, b))
            if grid[a] == grid[b]:
                assert not flags
                scores["noop"] += 1
                continue
            scores.update(flags)
            scores["either"] += bool(flags & {"date", "method"})
            scores["either_order"] += bool(flags & {"date", "method", "order"})
            if "order" not in flags:
                scores["ordered"] += 1
                scores["ordered_either"] += bool(flags & {"date", "method"})
        print(name, len(grid), dict(sorted(scores.items())))
        print("whole", Counter(flag for t in whole_ranges(grid) for flag in checks(t)))


if __name__ == "__main__":
    main()
