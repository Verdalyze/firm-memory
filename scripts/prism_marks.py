"""Transfer the Utz interval detector to the original Priority summary, without generation."""

import json
from hashlib import sha256
from itertools import product
from pathlib import Path

from scripts.mark_geometry import detect

# Independent visual transcription on the filed 1650 x 1275 JPEG. Exclusive right edges.
CENTERS = (340, 380, 419, 498, 577, 696, 775, 853, 932, 972)
KEY = (
    (477, 646),
    (448, 623),
    (479, 661),
    (579, 857),
    (577, 750),
    (537, 642),
    (547, 762),
    (500, 746),
    (550, 610),
    (620, 692),
)
DIGEST = "94b5ef1e09f10ab1d457ad359b35109ce01ec69a085939c41c06cfa978b5d3db"


def score(rows, x, scale, key, neutral, project):
    def locate(strip):
        pair = detect(strip, neutral=neutral, project=project)
        return tuple((x + a) * scale for a in pair) if pair else None

    observed = locate(rows)
    error = max(abs(a - b) for a, b in zip(observed, key, strict=True)) if observed else None
    negative = [
        [
            (255, 255, 255) if key[0] - 2 <= (x + i) * scale < key[1] + 2 else pixel
            for i, pixel in enumerate(row)
        ]
        for row in rows
    ]
    return observed, error, locate(negative)


def route(vivid, gray, *, empty=False):
    """Choose each detector using only neighboring rows, optionally after every bar is removed."""
    hits = [v[2 if empty else 0] is not None for v in vivid]
    return [
        v if len(hits) > 1 and all(hits[:i] + hits[i + 1 :]) else g
        for i, (v, g) in enumerate(zip(vivid, gray, strict=True))
    ]


def ensemble(image, scale, grid):
    vivid = []
    gray = []
    for cy, left, right, key in grid:
        x = left // scale
        y = cy // scale
        rows = [
            [image.getpixel((i, j)) for i in range(x, right // scale)]
            for j in range(y - 13 // scale, y + 13 // scale)
        ]
        vivid.append(score(rows, x, scale, key, False, False))
        gray.append(score(rows, x, scale, key, True, True))
    selected = route(vivid, gray)
    return {
        "hits": sum(e is not None and e <= 3 for _, e, _ in selected),
        "one_removed": sum(v is not None for _, _, v in selected),
        "all_removed": sum(v is not None for _, _, v in route(vivid, gray, empty=True)),
    }


def measure(image, scale, neutral, project, shift):
    x = 364 // scale
    result = []
    for cy, key in zip(CENTERS, KEY, strict=True):
        y = (cy + shift) // scale
        rows = [
            [image.getpixel((i, j)) for i in range(x, 976 // scale)]
            for j in range(y - 13 // scale, y + 13 // scale)
        ]
        result.append(score(rows, x, scale, key, neutral, project))
    return {
        "scale": scale,
        "neutral": neutral,
        "project": project,
        "shift": shift,
        "hits": sum(e is not None and e <= 3 for _, e, _ in result),
        "missing": sum(e is None for _, e, _ in result),
        "false_hits": sum(pair is not None for _, _, pair in result),
        "observations": result,
    }


if __name__ == "__main__":
    from PIL import Image

    page = json.loads(Path("corpus/research/segment-transfer/book2.json").read_text())["pages"][21]
    source = Path("corpus/edgar/0001213900-26-114469/ea030984401ex99-c2") / page["image"]
    if not sha256(source.read_bytes()).hexdigest() == page["sha256"] == DIGEST:
        raise ValueError("Expected Priority c2 image 22")
    original = Image.open(source).convert("RGB")
    for scale in (1, 2):
        image = original if scale == 1 else original.resize((825, 638), Image.Resampling.LANCZOS)
        for neutral, project, shift in product((False, True), (False, True), (0, -6, 6)):
            print(json.dumps(measure(image, scale, neutral, project, shift)))

        for shift in (0, -6, 6):
            grid = [(cy + shift, 364, 976, key) for cy, key in zip(CENTERS, KEY, strict=True)]
            print(json.dumps(["Priority", scale, shift, ensemble(image, scale, grid)]))

    from scripts import mark_geometry as utz

    page = json.loads(Path("corpus/research/utz-transfer/reference.json").read_text())["pages"][11]
    source = utz.SOURCE / page["image"]
    if not sha256(source.read_bytes()).hexdigest() == page["sha256"] == utz.DIGEST:
        raise ValueError("Expected Utz page 12")
    original = Image.open(source).convert("RGB")
    grid = [
        (210 + 64 * i, left, right, key)
        for i, row in enumerate(utz.KEY)
        for (left, right), key in zip([(148, 410), (420, 706)], row, strict=True)
    ]
    for scale in (1, 2):
        image = original if scale == 1 else original.resize((600, 338), Image.Resampling.LANCZOS)
        print(json.dumps(["Utz", scale, 0, ensemble(image, scale, grid)]))
