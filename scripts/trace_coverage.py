"""Exploratory raster comparison of the three forecast panels on Boson p. 10.

python scripts/trace_coverage.py original.jpg render.png --control
Pass --axes '[[left,top,right,bottom], ...]' for different rendered axes (inclusive).
Pillow required. Compare colored ink, not inferred data. Labels and markers inside
axes count as ink. Crossings can hide a series, and thickness affects both scores.
Tolerance is a square of radius two reference pixels. No interpolation of dates.
"""

import argparse
import json
from colorsys import rgb_to_hls

from PIL import Image, ImageDraw

AXES = [(105, 221, 266, 497), (350, 221, 515, 497), (603, 223, 767, 499)]
PANELS = ("revenue", "sss", "ebitda")
HUES = (225, 48, 150)


def masks(image):
    """Allow raster shading but exclude neutral axes, pale backgrounds and near-black ink."""
    series = [set() for _ in HUES]
    rgb = iter(image.convert("RGB").tobytes())
    for pos, (r, g, b) in enumerate(zip(rgb, rgb, rgb)):
        if max(r, g, b) - min(r, g, b) < 42:
            continue
        hue, lightness, _ = rgb_to_hls(r / 255, g / 255, b / 255)
        if .12 <= lightness <= .92:
            for target, points in zip(HUES, series):
                if abs(hue * 360 - target) <= 24:
                    points.add((pos % image.width, pos // image.width))
                    break
    return series


def measure(reference, rendered):
    def covered(source, target):
        if not source:
            return None
        nearby = {(x + i, y + j) for x, y in target for i in range(-2, 3) for j in range(-2, 3)}
        return len(source & nearby) / len(source)

    return dict(reference_pixels=len(reference), rendered_pixels=len(rendered),
                recall=covered(reference, rendered), precision=covered(rendered, reference))


def compare(reference, rendered, axes=AXES, rendered_axes=AXES):
    def plot(image, box):
        x, y, right, bottom = box
        if not (0 <= x < right < image.width and 0 <= y < bottom < image.height):
            raise ValueError(f"Invalid plot bounds {box} for {image.size}")
        return image.crop((x, y, right + 1, bottom + 1))

    scores = []
    for i, (src, dst) in enumerate(zip(axes, rendered_axes, strict=True)):
        original = plot(reference, src)
        aligned = plot(rendered, dst).convert("RGB").resize(original.size, Image.Resampling.BILINEAR)
        for year, (a, b) in enumerate(zip(masks(original), masks(aligned)), 2025):
            scores.append(dict(panel=PANELS[i], series=f"{year}E", **measure(a, b)))
    return scores


def straight_control(size):
    """Synthetic negative only. Approximate centers of the visible endpoint diamonds."""
    image = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(image)
    for panel in (
        [(105, 381, 266, 448), (105, 291, 266, 383), (168, 236, 266, 311)],
        [(351, 230, 514, 446), (351, 221, 514, 430), (415, 361, 514, 400)],
        [(603, 418, 763, 449), (603, 343, 767, 389), (668, 263, 767, 317)],
    ):
        for ends, color in zip(panel, ("#3366ff", "#ffcc01", "#339967")):
            draw.line(ends, color, width=3)
    return image


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference")
    parser.add_argument("render")
    parser.add_argument("--axes", type=json.loads, default=AXES)
    parser.add_argument("--control", action="store_true")
    args = parser.parse_args()
    with Image.open(args.reference) as reference, Image.open(args.render) as render:
        result = {"render": compare(reference, render, rendered_axes=args.axes)}
        if args.control:
            result["straight"] = compare(reference, straight_control(reference.size))
        print(json.dumps(result, indent=2))
