"""Cross-check repeated Utz observations. All prices in cents. Reviewed page-specific indexes."""

import re
from collections import defaultdict
from statistics import linear_regression

from scripts.mark_geometry import DIGEST, SOURCE, measure
from scripts.reference_book import prepare

BOOKS = [
    ("xx", 9, "5355b3d587589c435e0fd06014171341e14d379a4e18af00facbe5e8329616c2"),
    ("xxiii", 11, "c1a58fb9cffdffc209db64293f7f89058114f3ed812016660761a2f6ad6d3bc7"),
    ("xxv", 11, "b94a080164dced5d0c5adcdd6b5d4262b45420b2ce937f28d697deaf373c7b2c"),
]
DATES = ("2026-03-30", "2026-06-18", "2026-07-17")
METHODS = ("dcf", "future", "peers", "precedents", "premium", "trading", "targets")


def conflicts(observations):
    by_key = defaultdict(lambda: defaultdict(list))
    for source, values in observations:
        for key, val in values.items():
            by_key[key][val].append(source)
    return {k: dict(v) for k, v in by_key.items() if len(v) > 1}


def premium(price, ends):
    # Allow either nearest five-cent display at an exact halfway point.
    return all(abs(price * factor - end * 100) <= 250 for factor, end in zip((130, 150), ends, strict=True))


def fit(points):
    slope, intercept = linear_regression(*zip(*points, strict=True))
    return lambda cents: intercept + cents * slope


def prices(page):
    return [int(v.replace(".", "")) for v in re.findall(r"\$(\d+\.\d\d)(?!\d)", page["text"])]


def panel(day, values):
    keys = [(day, m, side) for m in METHODS for side in ("low", "high")]
    return dict(zip(keys, values, strict=True))


def read():
    observations = []
    for i, (suffix, page, digest) in enumerate(BOOKS):
        root = SOURCE.parent / f"d75151dex9916c{suffix}"
        book = prepare(root / "exhibit.htm", [page])
        if book["sha256"] != digest:
            raise ValueError("Changed filing text")
        summary = prices(book["pages"][page - 1])
        observations.append((f"{suffix}/{page}", panel(DATES[i], summary[2:12] + summary[13:17])))
        if i == 0:
            continue
        slide = book["pages"][11]
        if i == 2 and slide["sha256"] != DIGEST:
            raise ValueError("Changed July comparison")
        raw = prices(slide)[i - 1 :]
        # The March/June comparison includes four prices in the commentary before the analyst bars.
        both = raw[4:24] + raw[26:30] + raw[34:38]
        for index, day in enumerate(DATES[i - 1 : i + 1]):
            points = [v for k, v in enumerate(both) if k % 4 // 2 == index]
            observations.append((f"{suffix}/12", panel(day, points)))
        if i == 1:
            print(
                "June premium endpoints",
                raw[22:24],
                "consistent with",
                [(v, premium(v, raw[22:24])) for v in (raw[2], raw[24])],
            )
    return observations, SOURCE / slide["image"]


def bind(grid, dates, methods):
    if (
        len(set(dates)) != 2
        or len(dates) != 2
        or set(methods) != set(METHODS)
        or len(methods) != len(METHODS)
    ):
        raise ValueError("Missing or duplicate labels")
    return {(dates[d], methods[r - 1], ("low", "high")[s]): v for (d, r, s), v in grid.items() if r and s < 2}


def headers(pdf):
    import subprocess
    from calendar import month_name
    from datetime import date
    from xml.etree import ElementTree as ET

    xml = ET.fromstring(subprocess.check_output(["pdftotext", "-bbox", str(pdf), "-"]))
    words = [(float(w.get("xMin")), float(w.get("yMin")), w.text) for w in xml.findall(".//{*}word")]
    labels = []
    for left in (130, 350):
        month, day, year = [t for x, y, t in sorted(words) if left < x < left + 220 and 60 < y < 85]
        labels.append(date(int(year), list(month_name).index(month), int(day.rstrip(","))).isoformat())
    methods = []
    for i in range(7):
        terms = {t.lower() for x, y, t in words if x < 130 and abs(y - (150 + 50 * i)) < 21}
        (mark,) = [
            m
            for k, m in zip(
                ("discounted", "future", "traded", "precedent", "all-cash", "52-week", "analyst"),
                METHODS,
                strict=True,
            )
            if k in terms and (k != "discounted" or "analyst" not in terms)
        ]
        methods.append(mark)
    return tuple(labels), tuple(methods)


def stress(observations):
    from itertools import combinations

    from scripts.utz_swap_probe import BASE, read_grid

    pdf = BASE / "Utz-ranges-v2.pdf"
    grid = read_grid(pdf)
    dates, methods = headers(pdf)
    expected = observations[-2][1] | observations[-1][1]
    if bind(grid, dates, methods) != expected:
        raise ValueError("Control failed")
    changes = [(dates[::-1], methods)]
    for i, j in combinations(range(7), 2):
        revised = list(methods)
        revised[i], revised[j] = revised[j], revised[i]
        changes.append((dates, tuple(revised)))
    print("header edits", len(changes), "caught", sum(bind(grid, d, m) != expected for d, m in changes))
    print(
        "whole panel reorder still matches",
        bind({(1 - d, r, s): v for (d, r, s), v in grid.items()}, dates[::-1], methods) == expected,
    )


def main():
    from PIL import Image

    observations, path = read()
    print("observations", sum(len(v) for _, v in observations), "conflicts", conflicts(observations))
    stress(observations)
    june = list(observations[-2][1].values())
    with Image.open(path) as image:
        for scale in (1, 2):
            view = image.convert("RGB")
            if scale == 2:
                view = view.resize((600, 338), Image.Resampling.LANCZOS)
            detected = measure(view, scale, True, True)["pairs"][::2]
            anchors = [
                (v, x)
                for i, pair in enumerate(detected)
                if i != 2
                for v, x in zip(june[2 * i : 2 * i + 2], pair, strict=True)
            ]
            predict = fit(anchors)
            print(
                scale,
                "observed",
                detected[2][0],
                "predicted for 450 and 520",
                [round(predict(x), 2) for x in (450, 520)],
                "max calibration error",
                round(max(abs(x - predict(v)) for v, x in anchors), 2),
            )


if __name__ == "__main__":
    main()
