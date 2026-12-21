"""Pair each source and earlier draft with the editable open-reference reconstruction."""
from pathlib import Path
from zipfile import ZipFile

from pypdf import PdfReader, PdfWriter
from pptx import Presentation

from scripts.studio_modern_review import sheet

OUT = Path("corpus/research/exchange")
CASES = [
    ("guess", "GUESS, Inc.   /   Premiums paid", "Solomon Partners, page 17",
     "The proxy includes both samples. The filed exhibit compares one-day premiums for 48 transactions. The earlier draft compares EBITDA multiples for three.",
     ["34.2%", "48"], 1),
    ("bowhead", "Bowhead   /   Dividend discount model", "Keefe, Bruyette & Woods, page 20",
     "The earlier brief lacked the forecast schedules. The filed book supplies adjusted earnings and GAAP equity before purchase accounting for 2027 through 2031.",
     ["353", "526", "2031"], 2),
]


def build():
    comparison = PdfWriter()
    with ZipFile(OUT/"Editable.zip", "w") as bundle:
        for folder, title, source, caption, anchors, tables in CASES:
            path = OUT/folder
            draft = path/"Revised.pptx"
            slides = Presentation(draft).slides
            if len(slides) != 1 or sum(s.has_table for s in slides[0].shapes) != tables:
                raise ValueError("Recheck editable tables")
            bundle.write(draft, folder+".pptx")
            for name, label in [("Source", source), ("Earlier", "Earlier draft from the proxy excerpt")]:
                page = sheet(title, label, "Revised exhibit with access to the filed book",
                             path/(name+".pdf"), path/"Revised.pdf", caption)
                comparison.add_page(page)
                comparison.add_outline_item(f"{title}   /   {label}", len(comparison.pages)-1)
    pdf = OUT/"Bank comparisons.pdf"
    comparison.write(pdf)
    for page, case in zip(PdfReader(pdf).pages, (c for c in CASES for _ in range(2)), strict=True):
        if not all(anchor in page.extract_text() for anchor in case[-2]):
            raise ValueError("Recheck paired slide")


if __name__ == "__main__":
    build()
