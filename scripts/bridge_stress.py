"""Exploratory R14 stress replay. Run from repo root with a new output folder."""

import re
import subprocess
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts import capital_bridge as bridge
from scripts.r07_readback import words

SOURCE = Path("corpus/research/coverage-independent/pwp-oct.pdf")


def variants():
    balances, moves = bridge.BALANCES, bridge.MOVES
    yield "intact", balances, moves
    yield "legend", balances, moves
    for i, (total, shares, units) in enumerate(balances):
        changed = balances.copy()
        changed[i] = (total, units, shares)
        yield "swap-classes", changed, moves
    for i, (ex, issue) in enumerate(moves):
        for label, pair in [
            ("swap-moves", (issue, ex)),
            ("reverse-exchange", (-ex, issue + 2 * ex)),
            ("reverse-issuance", (ex + 2 * issue, -issue)),
            ("tick", (ex - 1, issue + 1)),
        ]:
            changed = moves.copy()
            changed[i] = pair
            yield label, balances, changed
    yield "shift-all", [(total, a + 10, b - 10) for total, a, b in balances], moves
    yield "relabel-all", [(total, b, a) for total, a, b in balances], [(issue, ex) for ex, issue in moves]


def breaks_classes(balances, moves):
    return any(
        abs(a + issue - next_a) > 1 or abs(b + ex - next_b) > 1
        for (_, a, b), (ex, issue), (_, next_a, next_b) in zip(
            balances[:-1], moves, balances[1:], strict=True
        )
    )


def read(path, page):
    values = [
        (round(x * 35), y, t)
        for x, y, t in words(path, page, 0)
        if 0.14 < y < 0.72 and re.fullmatch(r"\(?\d+\.\d\)?", t)
    ]
    return [t for _, _, t in sorted(values)]


def legend(path, page):
    labels = sorted(
        (y, t.lower())
        for x, y, t in words(path, page, 0)
        if x > 0.75 and y < 0.14 and t.lower() in {"shares", "units"}
    )
    return [t for _, t in labels]


def run(out):
    if (
        sha256(SOURCE.read_bytes()).hexdigest()
        != "4846eaea8231ac3de9368ee462ac69e143314772faa9430f61aebf99cf498d1f"
    ):
        raise ValueError("Unexpected source edition")
    reference = read(SOURCE, 12)
    if len(reference) != 28:
        raise ValueError("Incomplete reference")
    classes = legend(SOURCE, 12)
    if classes != ["shares", "units"]:
        raise ValueError("Unexpected class labels")
    out.mkdir(exist_ok=False)
    report = defaultdict(Counter)
    exported = {}
    for n, (label, balances, moves) in enumerate(variants()):
        if [b[0] for b in balances] != [b[0] for b in bridge.BALANCES]:
            raise ValueError("Headline changed")
        row = report[label]
        row["cases"] += 1
        try:
            bridge.reconcile(balances, moves)
        except ValueError:
            row["original"] += 1
            continue
        row["classes"] += int(breaks_classes(balances, moves))
        path = out / f"{n:02}-{label}.pptx"
        with patch.multiple(bridge, BALANCES=balances, MOVES=moves), path.open("xb") as f:
            if label == "legend":
                original = bridge.rp.slide_xml

                def switched(slide, original=original):
                    return (
                        original(slide)
                        .replace("Class A shares</a:t>", "TEMP</a:t>")
                        .replace("Partnership units</a:t>", "Class A shares</a:t>")
                        .replace("TEMP</a:t>", "Partnership units</a:t>")
                    )

                with patch.object(bridge.rp, "slide_xml", switched):
                    bridge.render(f)
            else:
                bridge.render(f)
        exported[path] = label
    with TemporaryDirectory() as tmp:
        subprocess.run(
            [
                "soffice",
                "-env:UserInstallation=" + Path(tmp).as_uri(),
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(out),
                *exported,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
    for path, label in exported.items():
        values = read(path, 1)
        row = report[label]
        row["complete"] += int(len(values) == len(reference))
        row["bag"] += int(Counter(values) != Counter(reference))
        row["ordered"] += int(values != reference)
        row["combined"] += int(values != reference or legend(path, 1) != classes)
    print("case cases original classes complete bag ordered combined")
    for label, row in report.items():
        print(
            label,
            *(row[k] for k in ["cases", "original", "classes", "complete", "bag", "ordered", "combined"]),
        )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
