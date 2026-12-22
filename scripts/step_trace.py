"""Approximate a thin step series in a cropped RGB raster. No value or date inference."""

from colorsys import rgb_to_hsv
from statistics import median


def trace_steps(pixels, bounds, color, *, hue_tolerance=16, min_chroma=45):
    """Return absolute pixel polylines and inclusive x intervals of missing evidence.

    pixels[y][x] is an RGB triple (0..255). Supply inclusive left, top, right,
    bottom bounds excluding markers and lettering. Assumes a 1–3 px stroke and
    one series per hue. Occlusions are [x, first hidden y, last hidden y].
    Segments on either side of a gap must be plotted separately.
    """
    left, top, right, bottom = bounds
    if not (0 <= left <= right < len(pixels[0]) and 0 <= top <= bottom < len(pixels)):
        raise ValueError("bounds outside raster")
    hue, saturation, _ = rgb_to_hsv(*color)
    if not saturation:
        raise ValueError("a hue is required")

    def matches(rgb):
        if max(rgb) - min(rgb) < min_chroma:
            return False
        delta = abs(rgb_to_hsv(*rgb)[0] - hue)
        return min(delta, 1 - delta) * 360 <= hue_tolerance

    mask = {x: {y for y in range(top, bottom + 1) if matches(pixels[y][x])}
            for x in range(left, right + 1)}
    # Reject isolated specks before distinguishing plateaus from thick risers.
    levels = []
    for x, ys in mask.items():
        supported = ys & (mask.get(x - 1, set()) | mask.get(x + 1, set()))
        if not supported and len(ys) == 1:
            mask[x] = set()
        if supported and max(ys) - min(ys) <= 5:
            levels.append((x, median(ys)))
        elif supported and max(supported) - min(supported) <= 2 and len(ys) <= 3:
            levels.append((x, median(supported)))

    segments, gaps, occlusions = [], [], []
    path = []
    previous = left - 1
    i = 0
    while i < len(levels):
        start, level = levels[i]
        j = i + 1
        while j < len(levels) and levels[j][0] == levels[j - 1][0] + 1 and abs(levels[j][1] - level) <= 1.5:
            j += 1
        end = levels[j - 1][0]
        y = round(median(v for _, v in levels[i:j]))
        i = j
        if not path:
            if start > left:
                gaps.append([left, start - 1])
            path = [[start, y]]
            segments.append(path)
        else:
            old = path[-1][1]
            mid = (previous + start + 1) // 2
            absent = [x for x in range(previous + 1, start) if not mask[x]]
            ink = set().union(*(mask[x] for x in range(previous, start + 1)))
            hidden = [v for v in range(min(y, old) + 1, max(y, old)) if v not in ink]
            if absent:
                gaps.append([absent[0], absent[-1]])
                path = [[start, y]]
                segments.append(path)
            elif hidden:
                # Keep visible ends of a riser even if another series covers its middle.
                gaps.append([mid, mid])
                occlusions.append([mid, hidden[0], hidden[-1]])
                near, far = hidden[0] - 1, hidden[-1] + 1
                if old > y:
                    near, far = far, near
                path[-1][0] = mid
                if near != old:
                    path.append([mid, near])
                path = [[mid, far]]
                if far != y:
                    path.append([mid, y])
                segments.append(path)
            elif old == y:
                path[-1][0] = end
                previous = end
                continue
            else:
                path[-1][0] = mid
                path.append([mid, y])
        path.append([end, y])
        previous = end
    if previous < right:
        gaps.append([previous + 1, right])
    for path in segments:
        if path[-1] == path[-2]:
            path.pop()
    return {"approximate": True, "segments": segments, "gaps": gaps, "occlusions": occlusions}
