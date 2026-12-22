"""Trading and broker views from the January Barclays book, printed pp. 10 and 19."""

from pathlib import Path

from pptx.enum.dml import MSO_LINE_DASH_STYLE

from firm_memory.fidelity import _load
from scripts.native_trends import px, rgb
from scripts.prism import BLUE, INK, Page


def bid(deck):
    p = Page(deck, 2, "Trading and Current Bid Summary")
    p.txt(38, 111, 420, "$ in millions, except per share amounts", 14)
    p.bar(906, 105, 376, 23, BLUE)
    p.txt(906, 106, 376, "November 9 bid", 15, "FFFFFF", True, True)
    p.bar(906, 129, 376, 698, "EFF6FA")
    for x, label in zip(
        (346, 532, 718, 906, 1094), ("Reference", "Current", "Unaffected", "Low", "High"), strict=True
    ):
        p.txt(x, 133, 186, label, 15, BLUE, True, True)
        p.bar(x + 4, 157, 178, 1.6, BLUE)
    groups = [
        (
            "Equity and enterprise value",
            [
                ("Price per share", "", "$5.86", "$4.87", "$6.00", "$6.15"),
                ("Premium to November 7, 2025", "$4.87", "20%", "–", "23%", "26%"),
                ("Fully diluted shares (millions)", "", "87", "87", "87", "87"),
                ("Total equity value", "", "$511", "$426", "$523", "$536"),
                ("Plus total debt", "", "1,055", "1,055", "1,055", "1,055"),
                ("Plus minority interest", "", "4", "4", "4", "4"),
                ("Less cash and cash equivalents", "", "(77)", "(77)", "(77)", "(77)"),
                ("Total enterprise value", "", "$1,493", "$1,409", "$1,505", "$1,518"),
                ("Premium to unaffected enterprise value", "$1,409", "6%", "–", "7%", "8%"),
            ],
        ),
        (
            "Premiums and discounts",
            [
                ("Current price, January 28, 2026", "$5.86", "–", "(17%)", "2%", "5%"),
                ("Unaffected price, November 7, 2025", "$4.87", "20%", "–", "23%", "26%"),
                ("Before Q3 earnings, November 5, 2025", "$6.94", "(16%)", "(30%)", "(14%)", "(11%)"),
                ("30-day VWAP", "$6.69", "(12%)", "(27%)", "(10%)", "(8%)"),
                ("90-day VWAP", "$7.29", "(20%)", "(33%)", "(18%)", "(16%)"),
                ("52-week high, January 3, 2025", "$12.47", "(53%)", "(61%)", "(52%)", "(51%)"),
                ("52-week low, November 7, 2025", "$4.44", "32%", "10%", "35%", "39%"),
            ],
        ),
        (
            "Enterprise value multiples",
            [
                ("2025E pro forma revenue", "$970", "1.5x", "1.5x", "1.6x", "1.6x"),
                ("2026E revenue", "$1,034", "1.4x", "1.4x", "1.5x", "1.5x"),
                ("2025E pro forma adjusted EBITDA", "$238", "6.3x", "5.9x", "6.3x", "6.4x"),
                ("2026E adjusted EBITDA", "$245", "6.1x", "5.7x", "6.1x", "6.2x"),
            ],
        ),
    ]
    y = 163
    for group, rows in groups:
        p.bar(38, y, 1244, 25, "DDECF5")
        p.txt(45, y + 3, 460, group, 15, BLUE, False, True)
        y += 28
        for name, *vals in rows:
            strong = name in ("Price per share", "Total equity value", "Total enterprise value")
            if name.startswith("Total"):
                p.bar(38, y - 2, 1244, 0.8, "A1BDCF")
            p.txt(45, y + 2, 310, name, 15, INK, False, strong)
            for x, value in zip((346, 532, 718, 906, 1094), vals, strict=True):
                if value:
                    p.txt(x, y + 2, 186, value, 15, INK, True, strong)
            y += 29
    p.bar(38, y, 1244, 1, BLUE)
    p.txt(
        38,
        846,
        1244,
        "At $6.00 to $6.15 per share, the bid is 23% to 26% above the unaffected price but 8% to 10% below the 30-day VWAP.",
        17,
        BLUE,
    )
    p.txt(
        38,
        881,
        1244,
        "Sources  Barclays, Project Prism, p. 10. FactSet, company filings and management forecasts and capitalization. Market prices as of January 28, 2026.",
        13,
    )
    p.txt(
        38,
        901,
        1244,
        "VWAP and 52-week ranges end November 7, 2025. Barclays reports rounded share counts and amounts. Displayed figures may not add to the reported totals.",
        13,
    )
    p.txt(
        38, 921, 1244, "Pro forma 2025 includes the full-year contribution of Boom, DMS and Sila Money.", 13
    )


def path(p, points, color, width, dash=False):
    f = p.slide.shapes.build_freeform(*points[0], scale=px(1))
    f.add_line_segments(points[1:], close=False)
    shape = f.convert_to_shape()
    shape.fill.background()
    shape._element.xpath("./p:style/a:effectRef")[0].set("idx", "0")
    shape.line.color.rgb = rgb(color)
    shape.line.width = px(width)
    if dash:
        shape.line.dash_style = MSO_LINE_DASH_STYLE.DASH


def brokers(deck):
    p = Page(deck, 3, "Research Analysts Price Targets Summary")
    green, amber = "72AC95", "F1C05C"
    for y, name in [
        (108, "Broker price targets and valuation methods"),
        (480, "Broker ratings and share price"),
    ]:
        p.bar(38, y, 1244, 30, BLUE)
        p.txt(48, y + 5, 620, name, 16, "FFFFFF", False, True)
    for x, name, c in [(1038, "Buy / overweight", green), (1202, "Hold", amber)]:
        p.bar(x, 537, 14, 11, c)
        p.txt(x + 21, 534, 131, name, 14)
    for x, w, title in [
        (38, 112, "Analyst"),
        (150, 115, "Report date"),
        (265, 360, "Valuation method"),
        (625, 657, "Price target per share"),
    ]:
        p.bar(x, 145, w - 1, 27, "E8F1F6")
        p.txt(x, 149, w, title, 15, INK, True, True)
    for j, (pt, method) in enumerate(
        zip(
            [6, 13, 11, 10, 11],
            [
                "~0.6x 2026E EV / EBITDA / growth, after SBC",
                "~8.0x 2026E EV / adjusted EBITDA",
                "~8.0x 2026E P/E",
                "~6.8x 2026 EV / EBITDA and ~8.0x P/E",
                "~7.0x 2026E EV / EBITDA",
            ],
            strict=True,
        )
    ):
        y = 181 + j * 43
        p.txt(38, y + 6, 112, "Broker " + chr(65 + j), 15, INK, True)
        p.txt(150, y + 6, 115, "Nov 10, 2025" if j == 0 else "Nov 6, 2025", 14, INK, True)
        p.txt(274, y + 6, 352, method, 15)
        if not j:
            p.bar(625, y, 430, 31, "FAEBC6")
            p.txt(897, y + 6, 150, "$10.00 before bid", 14, INK, True)
        p.bar(625, y, 43 * pt, 31, green if j else amber)
        p.txt(625 + 43 * pt - (124 if pt == 11 else 85), y + 6, 72, f"${pt:.2f}", 15, INK, True, True)
    for price, kind, c in [(5.86, "Current", "273E57"), (10.2, "Mean target", "034E88")]:
        x = 625 + 43 * price
        path(p, [(x, 176), (x, 395)], c, 1.5, True)
        p.txt(x - 90, 396, 180, f"{kind}  ${price:.2f}", 14, c, True, True)
    p.txt(
        38,
        435,
        1244,
        "Broker A cut its target from $10 to $6 after the bid. The other four reports predate the offer and average $11.25 per share.",
        17,
        BLUE,
    )
    p.txt(38, 531, 720, "Share of ratings (%)", 14)
    for i in range(5):
        y = 834 - 66 * i
        p.bar(92, y, 1102, 0.8, "C7D5DC")
        p.txt(38, y - 9, 48, f"{i * 25}%", 14, INK, True)
        p.txt(1204, y - 9, 58, f"${4 + 3 * i}", 14)
    for j in range(13):
        x = 134 + 81 * j
        p.bar(x - 32, 570, 64, 264, "C4DFD3")
        if j >= 10:
            p.bar(x - 32, 781, 64, 53, "FAE1AD")
            p.txt(x - 32, 815, 64, "20%", 13, INK, True)
        p.txt(x - 32, 575, 64, "100%" if j < 10 else "80%", 13, INK, True)
        p.txt(x - 32, 550, 64, "4" if j < 2 else "5", 13, INK, True)
        p.txt(
            x - 35,
            840,
            70,
            ["Jan 25", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan 26"][
                j
            ],
            14,
            INK,
            True,
        )
    # Retain the original paths as editable outlines, without inventing daily observations.
    src = Path("corpus/edgar/0001213900-26-114469/ea030984401ex99-c2/ea030984401_ex99-c2img25.jpg")
    _, _, rows, n = _load(src, 1650)

    def xy(x, y):
        return (92 + (x - 123) * 0.78, 570 + (y - 774) * 264 / 276)

    pts = []
    for x in range(125, 1444, 3):
        dark = [y for y in range(850, 1035) if max(rows[y][x * n : x * n + 3]) < 82]
        if dark:
            bottom = max(dark)
            pts.append(xy(x, (bottom + min(y for y in dark if y >= bottom - 7)) / 2))
    path(
        p,
        [xy(x, y) for x, y in [(176, 810), (279, 810), (374, 845), (1085, 845), (1191, 890), (1398, 890)]],
        "446498",
        2.5,
        True,
    )
    path(p, pts, INK, 2.3)
    p.txt(1104, 670, 100, "Target $10.20", 14, "446498", False, True)
    p.txt(1127, 803, 100, "$5.86", 14, INK, False, True)
    p.txt(
        38,
        879,
        1244,
        "Source  Barclays, Project Prism, p. 19, citing FactSet and broker reports. Counts above bars show ratings outstanding. Price paths trace the published chart.",
        13,
    )
    p.txt(
        38,
        900,
        1244,
        "The upper source chart shows $6.03. Both charts here use the January 28, 2026 close of $5.86 from the trading summary and the lower source chart.",
        13,
    )
    p.txt(
        38,
        921,
        1244,
        "SBC denotes stock-based compensation. The $10.20 mean includes Broker A’s revised target. The four earlier reports use November 6 estimates.",
        13,
    )


def build(deck):
    bid(deck)
    brokers(deck)
