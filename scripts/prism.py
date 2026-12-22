"""Local Firm Memory briefing built from the January 2026 public Prism packet."""

from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN

from scripts.native_trends import label, paint, px
from scripts.segment_transfer import BLUE, INK


class Page:
    def __init__(self, deck, number=None, title=None):
        self.slide = deck.slides.add_slide(deck.slide_layouts[6])
        if number is None:
            return
        self.txt(38, 37, 1240, title, 37, "101D2A")
        self.bar(38, 953, 1244, 1.3, "00A8DF")
        self.txt(38, 966, 800, "Priority Technology Holdings     •     January 2026", 13)
        self.txt(1250, 966, 30, number, 13, center=True)

    def txt(self, x, y, w, val, size=15, color=INK, center=False, bold=False, right=False):
        shape = label(self.slide, (x, y, w, size * 1.25), str(val), size, color, bold, center=center)
        if right:
            for p in shape.text_frame.paragraphs:
                p.alignment = PP_ALIGN.RIGHT
        return shape

    def bar(self, x, y, w, h, color):
        shape = self.slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, *map(px, (x, y, w, h)))
        shape.line.fill.background()
        paint(shape.fill, color)
        shape._element.xpath("./p:style/a:effectRef")[0].set("idx", "0")
        return shape


def cover(deck):
    p = Page(deck)
    p.bar(0, 0, 1320, 1020, "00A8DF")
    p.bar(31, 31, 1258, 958, "FFFFFF")
    p.txt(91, 199, 1050, "Project Prism", 65, INK, bold=True)
    p.txt(92, 290, 1150, "Preliminary Valuation Analysis", 56, INK)
    p.txt(94, 390, 1080, "Priority Technology Holdings, Inc.", 31, BLUE)
    p.txt(94, 443, 500, "January 2026", 24)
    p.bar(94, 708, 1132, 1.5, "00A8DF")
    p.txt(94, 738, 1100, "The November 9, 2025 proposal", 19, BLUE, bold=True)
    p.txt(
        94,
        784,
        1140,
        "At $6.00 to $6.15 per share, the bid represents a 23% to 26% premium to the unaffected close.",
        24,
    )
    p.txt(94, 821, 1140, "The high end is $0.80 below the low end of the discounted cash flow range.", 24)
    p.txt(
        94,
        924,
        1140,
        "Source  Barclays, Project Prism, January 2026, pp. 10 and 17. Market data as of January 28, 2026.",
        14,
    )


def build(out):
    import json
    from pathlib import Path
    from tempfile import TemporaryDirectory

    from pptx import Presentation

    from firm_memory import visual_review
    from firm_memory.deck import pptx_pdf
    from firm_memory.layout_examples import lookup
    from scripts import (
        prism_market,
        prism_ops,
        prism_value,
        reference_book,
        segment_audit,
        segment_transfer,
    )

    out.mkdir(parents=True, exist_ok=True)
    packet = json.loads(Path("corpus/research/segment-transfer/book2.json").read_text())
    if reference_book.prepare(segment_audit.IMAGES / "exhibit.htm", packet["targets"]) != packet:
        raise ValueError("Reference changed")
    pages = [[1, 15, 22], [15], [25], [10, 27], [11], [27, 26], [26, 27], [19, 20], [22], [23]]
    example = json.loads(lookup({"role": "segment_mix", "canvas": "letter_landscape"}))
    path = out / "Priority.pptx"
    for staging in (False, True):
        deck = Presentation()
        deck.slide_width, deck.slide_height = px(1320), px(1020)
        deck.core_properties.title = "Project Prism | Preliminary Valuation Analysis"
        deck.core_properties.author = "Firm Memory"
        cover(deck)
        prism_market.build(deck)
        prism_ops.build(deck)
        segment_transfer.render(None, deck=deck, impress=staging)
        prism_value.build(deck)
        if len(deck.slides) != len(pages):
            raise ValueError("Unexpected slide count")
        for slide, refs in zip(deck.slides, pages, strict=True):
            slide.notes_slide.notes_text_frame.text = (
                "Independent analysis based on Barclays, Project Prism, January 2026. Exhibit images "
                + ", ".join(map(str, refs))
                + ".\nhttps://www.sec.gov/Archives/edgar/data/1653558/000121390026114469/ea030984401ex99-c2.htm"
            )
        if staging:
            with TemporaryDirectory() as tmp:
                draft = Path(tmp) / path.name
                deck.save(draft)
                pptx_pdf(draft, path.with_suffix(".pdf"))
        else:
            deck.save(path)
            segment_audit.audit(path)
    texts = reference_book.pdf_text(path.with_suffix(".pdf"))
    report = {
        "pages": pages,
        "example": example,
        "visuals": visual_review.inspect(path),
        "marks": visual_review.mark_resolution(path),
        "diffs": [
            reference_book.changes(" ".join(packet["pages"][n - 1]["text"] for n in refs), text)
            for refs, text in zip(pages, texts, strict=True)
        ],
    }
    (out / "review.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    import sys
    from pathlib import Path

    build(Path(sys.argv[1]))
