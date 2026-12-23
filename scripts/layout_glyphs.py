"""V15 public research. Compare chart search with synthetic glyphs. Not a redaction tool."""
import argparse
import csv
import hashlib
import io
import json
import random
import string
from pathlib import Path

if __package__:
    from .layout_screen import local_predictor, render_views
else:
    from layout_screen import local_predictor, render_views


def pattern(token):
    marks = ".,+-−()$€£¥%:/"
    return "".join("0" if char.isdigit() else char if char in marks else "x" for char in token)


def glyph_view(erased, words, seed):
    """Pixel-space boxes. Only the pattern diagnostic (seed=None) reads a token."""
    import pymupdf as pm
    from PIL import Image, ImageDraw, ImageFont

    rng = random.Random(seed)
    font = ImageFont.truetype(io.BytesIO(pm.Font("helv").buffer), 32)
    out = erased.copy()
    for x, y, end, bottom, token in words:
        w, h = end-x, bottom-y
        if w <= 0 or h <= 0:
            continue
        if seed is None:
            label = pattern(token)
        else:
            n = max(1, min(256, round(2.2*w/h)))
            label = "".join(rng.choices(string.ascii_letters + string.digits, k=n))
        a, b, c, d = font.getbbox(label)
        mask = Image.new("L", (c-a, d-b))
        ImageDraw.Draw(mask).text((-a, -b), label, fill=255, font=font)
        mask = mask.resize((max(1, round(w)), max(1, round(.72*h))), Image.Resampling.LANCZOS)
        out.paste((96, 96, 96), (round(x), round(y+.14*h)), mask)
    return out


def run(manifest, predict):
    import pymupdf as pm
    from PIL import Image

    yield {"blank": predict(Image.new("RGB", (1280, 720), "white"))}
    seen = set()
    for row in csv.DictReader(manifest.read_text().splitlines()):
        h, p = row["sha256"], int(row["page"])
        if (h, p) in seen:
            raise ValueError("duplicate physical page")
        seen.add((h, p))
        path = manifest.parent.parent / row["file"]
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != h:
                raise ValueError("source changed")
        with pm.open(path) as doc:
            if not 1 <= p <= len(doc):
                raise ValueError("invalid physical page")
            page = doc[p-1]
            views, before, residual = render_views(page)
            scale = 1440 / max(page.rect.width, page.rect.height)
            transform = page.rotation_matrix * pm.Matrix(scale, scale)
            words = [(*(pm.Rect(w[:4]) * transform), w[4]) for w in page.get_text("words")]
            for tag, seed in (("seed17", 17), ("seed43", 43), ("pattern", None)):
                views[tag] = glyph_view(views["erased"], words, seed)
            for name, image in views.items():
                yield dict(sha256=h, page=p, view=name, native=before, residual=residual,
                           pixels=hashlib.sha256(image.tobytes()).hexdigest(), detections=predict(image))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="local positions CSV with file, sha256 and page")
    parser.add_argument("model", type=Path, help="pinned local model directory")
    args = parser.parse_args()
    for result in run(args.manifest, local_predictor(args.model)):
        print(json.dumps(result, sort_keys=True, allow_nan=False), flush=True)
