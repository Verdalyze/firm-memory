"""Exploratory endpoint recovery given a reviewed chart grid. No price inference."""

import json
from hashlib import sha256
from itertools import product
from pathlib import Path

# Read visually on the 1200 x 675 original before running pixel analysis. Right sides exclusive.
KEY = [
    ((264, 304), (533, 576)),
    ((232, 273), (505, 542)),
    ((204, 234), (482, 516)),
    ((256, 284), (528, 559)),
    ((246, 259), (520, 535)),
    ((225, 296), (494, 575)),
    ((240, 299), (506, 578)),
]
SOURCE = Path("corpus/edgar/0001193125-26-362085/d75151dex9916cxxv")
DIGEST = "a980a282a9486b7e77ce0556ef4c33e62c7959f4076e42b47f6c1251f0f89c5d"


def detect(rows, *, neutral, project):
    def foreground(pixel):
        return sum(pixel) < 3 * 205 if neutral else max(pixel) - min(pixel) > 45

    if project:
        mask = [sum(map(foreground, col)) >= 0.65 * len(rows) for col in zip(*rows, strict=True)]
    else:
        mask = list(map(foreground, rows[len(rows) // 2]))
    runs = []
    for x, on in enumerate(mask):
        if on:
            if runs and x - runs[-1][1] <= (2 if project else 0):
                runs[-1][1] = x + 1
            else:
                runs.append([x, x + 1])
    pairs = [tuple(pair) for pair in runs if pair[1] - pair[0] >= 4]
    return max(pairs, key=lambda p: p[1] - p[0], default=None)


def measure(image, scale, neutral, project):
    false_hits = 0
    errors = []
    pairs = []
    for r, key in enumerate(KEY):
        y = (210 + 64 * r) // scale
        for (left, right), expected in zip([(148, 410), (420, 706)], key, strict=True):
            x = left // scale
            rows = [
                [image.getpixel((i, j)) for i in range(x, right // scale)]
                for j in range(y - 13 // scale, y + 13 // scale)
            ]
            detected = detect(rows, neutral=neutral, project=project)
            pair = [(k + x) * scale for k in detected] if detected else None
            # Use the key only for this separate no-bar control and for scoring.
            for row in rows:
                for index in range(len(row)):
                    if expected[0] - 2 <= (index + x) * scale < expected[1] + 2:
                        row[index] = (255, 255, 255)
            false_hits += detect(rows, neutral=neutral, project=project) is not None
            pairs.append(pair)
            errors.append(max(abs(a - b) for a, b in zip(pair, expected, strict=True)) if pair else None)
    return {
        "scale": scale,
        "neutral": neutral,
        "project": project,
        "hits": sum(e is not None and e <= 3 for e in errors),
        "missing": errors.count(None),
        "false_hits": false_hits,
        "errors": errors,
        "pairs": pairs,
    }


def main():
    from PIL import Image

    packet = json.loads(Path("corpus/research/utz-transfer/reference.json").read_text())
    page = packet["pages"][11]
    path = SOURCE / page["image"]
    if sha256(path.read_bytes()).hexdigest() != page["sha256"] or page["sha256"] != DIGEST:
        raise ValueError("Expected mapped Utz page 12")
    original = Image.open(path).convert("RGB")
    for scale in (1, 2):
        image = original if scale == 1 else original.resize((600, 338), Image.Resampling.LANCZOS)
        for neutral, project in product([False, True], repeat=2):
            print(json.dumps(measure(image, scale, neutral, project)))


if __name__ == "__main__":
    main()
