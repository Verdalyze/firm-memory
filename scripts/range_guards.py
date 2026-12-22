"""Exploratory bar detection controls. Reviewed axes and row positions are inputs."""

import itertools
import json
from hashlib import sha256
from pathlib import Path

from scripts import mark_geometry as utz
from scripts import prism_marks as prism

IHS = Path("corpus/edgar/0001104659-26-063825/tm2611054d2_ex99-c3")
# Page 5, vertical bars. The second track contains broker points, not a rectangle.
IHS_GRID = [(337, (332, 383)), (605, None), (866, (245, 328)), (1130, (312, 346))]
IHS_HASH = "aad448488b905c39974a231418595a517829cc311b4cf94aa4e04ab10c3701fc"


def guide_columns(gaps):
    return {
        x
        for x, col in enumerate(zip(*gaps, strict=True))
        if sum(sum(pixel) < 3 * 235 for pixel in col) >= len(col) * 0.60
    }


def guarded(pair, mask, scale, floor):
    if pair is None:
        return None
    a, b = pair
    if floor and (b - a) * scale < 12:
        return None
    if len(mask.intersection(range(a, b))) >= (b - a) * 0.5:
        return None
    return pair


def sparse(mask, width):
    return mask if len(mask) < 0.25 * width else set()


def supported(pair, strip):
    a, b = pair
    return sum(sum(pixel) < 3 * 220 for row in strip for pixel in row[a:b]) >= 0.7 * (b - a) * len(strip)


def band(pair, strip):
    a, b = pair
    density = [sum(sum(pixel) < 3 * 220 for pixel in row[a:b]) / (b - a) for row in strip]
    n = round(len(strip) * 0.60)
    return max(sum(density[i : i + n]) / n for i in range(len(strip) - n + 1)) >= 0.85


def sources():
    from PIL import Image

    for name, packet, path, n, digest in [
        (
            "Priority",
            "segment-transfer/book2",
            Path("corpus/edgar/0001213900-26-114469/ea030984401ex99-c2"),
            22,
            prism.DIGEST,
        ),
        ("Utz", "utz-transfer/reference", utz.SOURCE, 12, utz.DIGEST),
        ("IHS", "layout-transfer-audit/10", IHS, 5, IHS_HASH),
    ]:
        page = json.loads(Path(f"corpus/research/{packet}.json").read_text())["pages"][n - 1]
        original = path / page["image"]
        if not sha256(original.read_bytes()).hexdigest() == digest == page["sha256"]:
            raise ValueError(name)
        image = Image.open(original).convert("RGB")
        if name == "IHS":
            yield name, image.transpose(Image.Transpose.TRANSPOSE), [(217, 399, IHS_GRID)]
        elif name == "Priority":
            yield name, image, [(364, 976, list(zip(prism.CENTERS, prism.KEY, strict=True)))]
        else:
            yield (
                name,
                image,
                [
                    (a, b, [(210 + 64 * i, row[k]) for i, row in enumerate(utz.KEY)])
                    for k, (a, b) in enumerate([(148, 410), (420, 706)])
                ],
            )


def sample(image, columns, scale, shift):
    for a, b, rows in columns:
        x = a // scale

        def scan(y, x=x, b=b):
            return [image.getpixel((i, y)) for i in range(x, b // scale)]

        gaps = [scan((y + z) // (2 * scale)) for (y, _), (z, _) in itertools.pairwise(rows)]
        mask = guide_columns(gaps)
        for cy, key in rows:
            y = (cy + shift) // scale
            strip = [scan(j) for j in range(y - 13 // scale, y + 13 // scale)]
            yield x, key, mask, strip


def variants(strip, x, scale, key):
    yield strip
    for erase in (True, False):
        yield [
            [
                ((255,) * 3 if erase else (sum(pixel) // 3,) * 3)
                if key and key[0] - 2 <= (x + i) * scale < key[1] + 2
                else pixel
                for i, pixel in enumerate(row)
            ]
            for row in strip
        ]


def compare(samples, scale):
    # All-empty negatives erase every row. Desaturation affects only the query row.
    data = []
    for x, key, mask, strip in samples:
        pairs = []
        for variant in variants(strip, x, scale, key):
            vivid = utz.detect(variant, neutral=False, project=False)
            gray = utz.detect(variant, neutral=True, project=True)
            pairs.append((vivid, gray, variant))
        data.append((x, key, mask, pairs))
    out = {}
    for route in ("neighbors", "local"):
        for guides in (0, 1, 2, 3, 4):
            for floor in (False, True):
                result = [0, 0, 0, 0]
                for i, (x, key, mask, pairs) in enumerate(data):
                    for mode, (vivid, gray, variant) in enumerate(pairs):
                        others = all(d[3][1 if mode == 1 else 0][0] for j, d in enumerate(data) if j != i)
                        pair = (vivid or gray) if route == "local" else (vivid if others else gray)
                        veto = (
                            mask if guides == 1 else sparse(mask, len(variant[0])) if guides == 3 else set()
                        )
                        found = guarded(pair, veto, scale, floor)
                        if guides >= 2 and found and not (band if guides == 4 else supported)(found, variant):
                            found = None
                        if key is None:
                            if mode == 0:
                                result[3] += int(found is not None)
                        elif mode == 1:
                            result[1] += int(found is not None)
                        elif found:
                            result[mode] += int(
                                max(abs((x + t) * scale - u) for t, u in zip(found, key, strict=True)) <= 3
                            )
                out[f"{route}-{int(guides)}{int(floor)}"] = result
    return out


if __name__ == "__main__":
    from PIL import Image

    for name, image, grid in sources():
        for scale in (1, 2):
            img = (
                image
                if scale == 1
                else image.resize(tuple((n + 1) // 2 for n in image.size), Image.Resampling.LANCZOS)
            )
            for shift in (0, -6, 6):
                print(name, scale, shift, json.dumps(compare(list(sample(img, grid, scale, shift)), scale)))
