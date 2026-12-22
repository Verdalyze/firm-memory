"""Open-reference PDF heading audit. Emits candidate measurements, never source text."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

CASES = [
    ("chemicals", 6),
    ("william", 6),
    ("william", 7),
    ("lincoln", 4),
    ("piper", 16),
    ("ec-pca", 8),
    ("ec-pca", 4),
    ("laz-lcoe", 8),
    ("laz-lcoe", 11),
    ("db", 13),
    ("jp", 3),
    ("pwp-oct", 9),
    ("ec-investor", 14),
    ("pwp-oct", 12),
]


def combine(native, top, ink):
    if native is None:
        if ink is None or ink["x"] <= 0:
            return None
        return {
            "status": "review_ink_only",
            "face": None,
            "size_pt_at_960": None,
            "left_fraction": ink["x"],
            "top_fraction": ink["top"],
            "color": ink["color"],
            "cap_fraction": ink["cap"],
        }
    face, size, x, _ = native
    status = "native_only"
    if ink:
        aligned = abs(ink["x"] - x / 960) <= 0.015 and abs(ink["top"] - top) <= 0.015
        status = "aligned" if aligned else "review_conflict"
    return {
        "status": status,
        "face": face,
        "size_pt_at_960": size,
        "left_fraction": x / 960,
        "estimated_top_fraction": top,
    }


def observe(page):
    import pymupdf

    from firm_memory.style_extract import measure_page
    from scripts.modern_type_probe import heading_profile

    native, top = heading_profile(page) or (None, None)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "page.png"
        scale = 960 / page.rect.width
        page.get_pixmap(matrix=pymupdf.Matrix(scale, scale)).save(path)
        ink = measure_page(path)["title"]
    return combine(native, top, ink), ink


if __name__ == "__main__":
    import pymupdf

    for index, (book, number) in enumerate(CASES, 1):
        (path,) = Path("corpus/research").glob(f"coverage-*/{book}.pdf")
        with pymupdf.open(path) as doc:
            candidate, ink = observe(doc[number - 1])
        print(json.dumps({"id": f"R{index:02}", "page": number, "candidate": candidate, "ink": ink}))

    from hashlib import sha256

    for packet in (3, 4, 5, 8, 10, 11):
        manifest = json.loads(Path(f"corpus/research/layout-transfer-audit/{packet}.json").read_text())
        for number in manifest["targets"]:
            entry = manifest["pages"][number - 1]
            (path,) = Path("corpus/edgar").glob("*/*/" + entry["image"])
            data = path.read_bytes()
            if sha256(data).hexdigest() != entry["sha256"]:
                raise ValueError("Source image changed")
            pic = pymupdf.Pixmap(data)
            with pymupdf.open() as doc:
                page = doc.new_page(width=pic.width, height=pic.height)
                page.insert_image(page.rect, stream=data)
                candidate, ink = observe(page)
            print(json.dumps({"id": f"packet-{packet}", "page": number, "candidate": candidate, "ink": ink}))
