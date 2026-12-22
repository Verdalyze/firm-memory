# Four additional public adviser series

Exploratory source review, 22 December 2026. Five PDFs, 131 pages screened, 11 pages viewed. These four firms sit outside the seven represented in the [benchmark-excluded pool](reference-firms.md). The chemicals book repeats a prior reference as a control. This exercise measures source coverage and extraction reliability. No originals were inserted into a benchmark or firm memory.

## What transfers

Point measurements use the displayed PDF canvas, with page numbers counted from one.

| Source and page | Measured hierarchy | Reusable analytical layout |
|---|---|---|
| [William Blair, aviation services, November 2026, pp. 6–7](https://www.williamblair.com/-/media/downloads/ib/2026/williamblair-aviation-services-industry-update-q32026.pdf#page=6) | Portrait 612 × 792. Source Sans Pro Bold 10 heading at x41 under a 9 Chronicle Display section line. Regular 8 data, bold 8 column heads. | Page 6 groups public companies by segment, aligns historical and forecast periods under shared headings and sets off two summary rows per segment. First company rows have 11.7 pt pitch. Page 7 keeps the type size but expands pitch to about 15 pt for transaction names. Its final dot column marks mandates. Only use a mandate marker when verified. Preserve the portrait use case. |
| [Lincoln International, facilities services, Q3 2026, pp. 4, 6–7](https://www.lincolninternational.com/wp-content/uploads/Q3_2026-Facilities-Services-Market-Update.pdf#page=4) | 960 × 540. Do not infer the visible font from this file. Title artwork on p. 6 spans roughly x18–673, while the transparent text ends near x512. | Page 4 reserves the left 18% for index methodology, then aligns winners and losers, quarterly returns, indexed performance and multiples in four exhibits. The horizontal divide is at y278. Pages 6 and 7 keep table edges near x18 and x942. Vector row rules show 15.1 pt pitch for the trading table and 25.9 for M&A descriptions. The upper rule stays at y72. |
| [Piper Sandler, June 2026 investor presentation, pp. 14, 16](https://www.pipersandler.com/sites/default/files/document/2026_Investor_Presentation_06.04.26.pdf#page=16) | Displayed 792 × 612 after 90° rotation. Page 16 title 24 Times New Roman Bold at x43, y51. In-bar numbers 10 Arial and year labels 8 Arial Bold. | The dark right field starts at x483. Plot volume on the left and annotate rank over each bar. The right table from x526–763 highlights the same firm, with a connector between the 2016 reference and current row. Preserve the distinct trailing period. Page 14 expands a five-sector ring into a detailed wheel. Avoid implying a financial share from a taxonomy count. |
| [Stifel, biopharma, 30 November 2026, pp. 9–10, 14](https://www.stifel.com/newsletters/investmentbanking/bal/marketing/healthcare/biopharma_timopler/2026/BiopharmaMarketUpdate_113026.pdf#page=9) | 960 × 540. MetaPro Light 36 title at x45 and 16 prose on pp. 9–10. A square graphic occupies x420–960 on p. 9. | Reject as an editable chart model. The graphic contains tightly embedded claims and artwork. On p. 14 a single 1672 × 941 raster includes the chart, headline and footnotes. The folio alone has a text trace. Keep only for render review. |
| [Lincoln International, chemicals, Q3 2026, p. 6](https://www.lincolninternational.com/wp-content/uploads/Q3_2026-Chemicals-Quarterly-Review.pdf#page=6) | 960 × 540. Garamond Bold 27.96 with opacity 1. All 252 text traces on this page pass the visibility screen. | The [earlier finding](modern-advisers.md) survives this check. Use its visible lettering for this series only. The same firm's facilities export follows a different encoding. |

## Extraction failure and controls

Lincoln facilities p. 6 reports a Calibri Bold 24 title in the extraction layer. Its 351 traces all have zero opacity. Nine of ten pages have traces but none passing the screen. A table may have reliable vector rules while its font metadata is unusable. In Stifel, 30 of 69 pages have at most one visible trace. This alone does not prove they are all raster pages. Inspect images and paths before deciding. Both William Blair and Piper have more than one passing trace on every page. Rotate text and shape coordinates into the displayed page before comparing origins.

The screen is a necessary check. Nonzero opacity alone cannot prove visibility under clipping or occlusion. Inspect the render alongside the trace. Never infer the visible typeface from OCR text alone.

## Local replay and audit trail

Publisher searches used each firm domain with 2026, Q3, M&A, investment banking update and filetype PDF. The Piper follow-up used investor presentation 2026. Excluded earlier years, third-party mirrors, fund commentary and a staging site. Dates refer to the issue or cover. This is an opportunistic sample. In particular, Piper is a corporate presentation and William Blair is a portrait research report. Neither establishes the firm's current sell-side CIM style.

Files in the ignored directory `corpus/research/coverage-boutiques` and SHA-256 digests follow.

```
fb800a7ba7eedf40be829ba7df526913d0489908fdc4187bd26f5cc467aebf5b  lincoln.pdf
9334314e4b1af1447b145d19e20d9b765822e87eb791e42575bf3fb1e2961cc1  stifel.pdf
d7f2202187f77e5502618ccec1df37456b0d5a7e39e63f54c046e3b7e287e971  william.pdf
9dbe0e6bc2166bef62c7ba7ebb295963e5b1b443d6f9d17d8837d008e89801be  piper.pdf
39cffc90c34609d0bcb7edf7d1c0e23bd82ea76a71fae6277f22dec8a86f98ec  chemicals.pdf
```

Run the following with PyMuPDF from that directory. Use `pdftoppm -singlefile -scale-to 540 -png -f 6 -l 6 lincoln.pdf sample` to check the displayed image. For visible text, use span origins and consecutive baselines from `page.get_text("dict", flags=0)`. Measure table rules using `page.get_bboxlog()` stroke paths.

```python
from pathlib import Path
import pymupdf as pdf

for path in sorted(Path(".").glob("*.pdf")):
    with pdf.open(path) as doc:
        for page in doc:
            traces = page.get_texttrace()
            visible = [t for t in traces if t["opacity"] > 0 and t["type"] != 3]
            print(path, page.number + 1, len(traces), len(visible))
            for t in visible:
                if t["size"] >= 18:
                    print(t["font"], t["size"], pdf.Rect(t["bbox"]) * page.rotation_matrix)
```
