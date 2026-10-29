"""Colour palettes of slide images and recolouring of generated slides (docs/research, H19). Stdlib only;
images are read through macOS sips, as generate.match_real does."""
import re
import struct
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

GREY = 24  # a colour whose channels differ by less than this (of 255) counts as grey, black or white


def chromatic(rgb) -> bool:
    return max(rgb) - min(rgb) >= GREY


def colour_distance(a, b) -> float:
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def _bin(rgb):
    return tuple(c >> 4 for c in rgb)  # 16 levels a channel: near-identical shades share a bin


def _pixels(img: Path):
    """RGB pixels of an image, shrunk to at most 200 px wide, via a 24/32-bit BMP."""
    with tempfile.TemporaryDirectory() as t:
        bmp = Path(t) / "x.bmp"
        from .generate import real_size
        shrink = ["-Z", "200"] if max(real_size(img)) > 200 else []  # never enlarge: smoothing would invent colours
        subprocess.run(["sips", *shrink, "-s", "format", "bmp", str(img), "--out", str(bmp)], check=True, capture_output=True)
        d = bmp.read_bytes()
    off, w, h, bpp = struct.unpack_from("<I", d, 10)[0], *struct.unpack_from("<iiHH", d, 18)[:2], struct.unpack_from("<H", d, 28)[0]
    step, row = bpp // 8, (bpp // 8 * w + 3) & ~3
    for y in range(abs(h)):
        base = off + y * row
        for x in range(w):
            b, g, r = d[base + x * step: base + x * step + 3]
            yield r, g, b


def palette_of(img: Path, min_share: float = 0.005, top: int = 8, merge: float = 48) -> list[tuple]:
    """Chromatic colours of an image, largest area first. Pixels are grouped in 16-level bins; a smaller bin within
    `merge` of a larger one (anti-aliased edges, JPEG noise) is folded into it."""
    sums, counts, n = {}, Counter(), 0
    for p in _pixels(img):
        n += 1
        if chromatic(p):
            k = _bin(p)
            counts[k] += 1
            s = sums.setdefault(k, [0, 0, 0])
            for i in range(3):
                s[i] += p[i]
    kept = []  # [mean colour, pixel count], largest first
    for k, m in counts.most_common():
        c = tuple(v / m for v in sums[k])
        near = next((e for e in kept if colour_distance(e[0], c) < merge), None)
        if near:
            near[1] += m
        else:
            kept.append([c, m])
    kept.sort(key=lambda e: -e[1])
    return [tuple(round(v) for v in c) for c, m in kept[:top] if m >= min_share * n]


_COL = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b|rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(,[^)]*)?\)")


def _parse(m):
    if m.group(1):
        h = m.group(1)
        h = "".join(c * 2 for c in h) if len(h) == 3 else h
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(m.group(i)) for i in (2, 3, 4))


def _light(rgb):
    return 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]


def recolour(html: str, palette: list[tuple]) -> str:
    """Map the slide's chromatic colours (near shades merged) onto `palette`, most-used first, each to the unused
    palette colour of nearest lightness, so dark text stays dark (H19 amendment 1). Greys stay. With no chromatic
    palette (a monochrome real slide), colours become greys of the same lightness."""
    uses = Counter(_bin(_parse(m)) for m in _COL.finditer(html) if chromatic(_parse(m)))
    first = {}
    for m in _COL.finditer(html):
        first.setdefault(_bin(_parse(m)), _parse(m))
    pick, free = {}, list(palette)
    for k, _ in uses.most_common() if palette else []:
        pool = free or palette
        best = min(pool, key=lambda c: abs(_light(c) - _light(first[k])))
        pick[k] = best
        if free:
            free.remove(best)

    def target(rgb):
        if palette:
            return pick[_bin(rgb)]
        y = round(_light(rgb))
        return (y, y, y)

    def sub(m):
        rgb = _parse(m)
        if not chromatic(rgb):
            return m.group(0)
        r, g, b = target(rgb)
        if m.group(1):
            return f"#{r:02x}{g:02x}{b:02x}"
        return f"rgba({r},{g},{b}{m.group(5)})" if m.group(5) else f"rgb({r},{g},{b})"
    return _COL.sub(sub, html)


def palette_gap(img: Path, real: Path, k: int = 3) -> float:
    """Manipulation check: mean distance from the image's top-k colours to the nearest of the real slide's."""
    a, b = palette_of(img)[:k], palette_of(real)
    if not a or not b:
        return 0.0 if not a and not b else 255.0
    return sum(min(colour_distance(x, y) for y in b) for x in a) / len(a)
