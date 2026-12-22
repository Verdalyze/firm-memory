"""Cheap, model-free page-shape measures for comparing a rendered slide with a real bank page (stdlib only).

A pixel is ink if it is dark (min channel < 215, so mid-grey bars count) or saturated (max - min > 60): text, rules, bars and strong fills.
Pale tints and JPEG noise are not ink. Images other than BMP are converted with macOS `sips` at 800 px wide, so
every measure is on the same scale. The measures see layout and density only: not content, alignment, type or colour.

  ink    share of the page that is ink
  dark   share of the page that is dark (min channel < 128): text, rules and solid bars, not tinted fills
  bbox   (left, top, right, bottom) of the inked area, fractions of width and height
  gap    tallest run of empty rows between the first and last inked row, fraction of page height
         (a half-empty page with a footer scores about 0.4+)
  bands  runs of inked rows in the busiest vertical third: a proxy for text lines and table rows (lines that touch,
         or that a row rule or fill joins, merge into one)
  lower  share of the ink that sits in the lower half of the page
"""
import struct
import subprocess
import tempfile
from pathlib import Path


def _read_bmp(data: bytes):
    off, = struct.unpack_from("<I", data, 10)
    w, h, _, bpp = struct.unpack_from("<iiHH", data, 18)
    if bpp not in (24, 32):
        raise ValueError(f"unsupported BMP depth {bpp}")
    n = bpp // 8
    stride = (w * n + 3) & ~3
    rows = [data[off + y * stride: off + y * stride + w * n] for y in range(abs(h))]
    return w, abs(h), rows if h < 0 else rows[::-1], n


def _load(path: Path, width: int = 800):
    path = Path(path)
    if path.suffix.lower() == ".bmp":
        return _read_bmp(path.read_bytes())
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "page.bmp"
        subprocess.run(["sips", "-s", "format", "bmp", "--resampleWidth", str(width), str(path), "--out", str(out)],
                       check=True, capture_output=True)
        return _read_bmp(out.read_bytes())


def measure(path) -> dict:
    w, h, rows, n = _load(path)
    row_ink, col_ink, thirds, dark = [0] * h, [0] * w, [[0] * h for _ in range(3)], 0
    for y, row in enumerate(rows):
        for x in range(w):
            b, g, r = row[x * n], row[x * n + 1], row[x * n + 2]
            lo, hi = min(r, g, b), max(r, g, b)
            if lo < 215 or hi - lo > 60:
                row_ink[y] += 1
                col_ink[x] += 1
                thirds[3 * x // w][y] += 1
                dark += lo < 128
    total = sum(row_ink)
    ys = [y for y in range(h) if row_ink[y]]
    xs = [x for x in range(w) if col_ink[x]]
    runs = lambda prof: sum(1 for y in range(h) if prof[y] and (y == 0 or not prof[y - 1]))
    gap = run = 0
    for y in range(ys[0], ys[-1] + 1) if ys else ():
        run = 0 if row_ink[y] else run + 1
        gap = max(gap, run)
    return {"ink": total / (w * h), "dark": dark / (w * h),
            "bbox": (xs[0] / w, ys[0] / h, (xs[-1] + 1) / w, (ys[-1] + 1) / h) if total else (0, 0, 0, 0),
            "gap": gap / h, "bands": max(runs(t) for t in thirds),
            "lower": sum(row_ink[h // 2:]) / total if total else 0.0}
