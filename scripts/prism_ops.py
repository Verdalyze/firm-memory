"""Project Prism, Barclays January 2026, printed pages 6 and 7."""

from pathlib import Path

from scripts.native_trends import px
from scripts.prism import BLUE, INK, Page

MARKS = Path("corpus/research/segment-transfer/marks")
SEGMENTS = [
    (
        "Merchant Solutions",
        "862C87",
        ["$691", "7%", "5%", "$127", "18%", "$2", "0.3%"],
        38,
        "Top three resellers (1)",
        [("Sales volume", 35), ("Revenue", 33)],
        [
            "Merchants use MX Suite to accept card and",
            "ACH payments online and at the point of sale.",
            "",
            "Resellers use the platform for onboarding,",
            "underwriting, risk controls, client service",
            "and commission processing.",
        ],
        [("DMS", "Oct 2025", "$75m"), ("Boom Commerce", "Aug 2025", "$101m")],
    ),
    (
        "Treasury Solutions",
        "009B9E",
        ["$242", "12%", "12%", "$196", "81%", "$46", "19.2%"],
        58,
        "Top two CFTPay subscribers (2)",
        [("Billed clients", 81), ("New enrollments", 80)],
        [
            "Software partners use APIs to collect, hold,",
            "lend and transfer funds. Priority maintains the",
            "ledger and automates payments.",
            "",
            "CFTPay administers accounts for US consumers",
            "enrolled in debt resolution programs.",
        ],
        [("Rollfi", "Jan 2025", ""), ("Finxera", "Mar 2021", "$425m")],
    ),
    (
        "Payables",
        "00A8DF",
        ["$111", "10%", "", "$15", "13%", "$6", "5.1%"],
        4,
        "Top four customers by product (3)",
        [("Plastiq Pay", 22), ("Plastiq Accept", 31)],
        [
            "Priority automates accounts payable for",
            "corporations, software partners and financial",
            "institutions such as Citibank and Mastercard.",
            "",
            "Buyers can pay suppliers by virtual card,",
            "purchasing card, ACH+, wire or check.",
        ],
        [("Plastiq", "May 2023", "$51m")],
    ),
]


def segments(deck):
    p = Page(deck, 4, "Prism Business Segments Overview")
    p.txt(38, 124, 164, "$ in millions", 14)
    for y, name in [
        (163, "2026E financials"),
        (397, "Concentration"),
        (535, "Products"),
        (718, "Acquisitions"),
    ]:
        p.txt(38, y, 160, name, 16, BLUE, bold=True)
    for y, val in [(421, "Share of activity"), (444, "by customer group"), (742, "Date and EV")]:
        p.txt(38, y, 160, val, 14)
    for y in [150, 382, 518, 700, 836]:
        p.bar(38, y, 1244, 1, "B9CBD7")
    for j, (name, c, vals, mix, who, shares, lines, logos) in enumerate(SEGMENTS):
        x = 202 + 360 * j
        p.bar(x, 109, 358, 40, c)
        p.txt(x, 117, 358, name, 18, "FFFFFF", True, True)
        p.bar(x, 151, 1, 685, "B9CBD7")
        for k, (key, val) in enumerate(
            zip(
                [
                    "Revenue",
                    "Growth",
                    "Pro forma growth",
                    "Adjusted EBITDA",
                    "EBITDA margin",
                    "Float revenue",
                    "Float / revenue",
                ],
                vals,
                strict=True,
            )
        ):
            y = 164 + 29 * k
            if not val:
                continue
            p.txt(x + 13, y, 154, key, 15, INK, bold=k in [0, 3])
            p.txt(x + 162, y, 56, val, 15, INK, bold=k in [0, 3], right=True)
        p.txt(x + 232, 166, 116, "EBITDA mix", 14, INK, True)
        p.txt(x + 232, 191, 116, f"{mix}%", 25, INK, True)
        for k, (year, share) in enumerate(
            zip(["2023A", "2026E", "2027E"], [(49, 50, 1)[j], mix, (36, 59, 5)[j]], strict=True)
        ):
            xx = x + 238 + k * 36
            p.bar(xx, 313 - share, 28, share, c if k == 1 else "ABC0CC")
            p.txt(xx - 5, 292 - share, 38, f"{share}%", 13, INK, True)
            p.txt(xx - 5, 321, 38, year, 11, INK, True)
        p.txt(x + 13, 397, 340, who, 15, INK, bold=True)
        for k, (key, val) in enumerate(shares):
            y = 435 + 34 * k
            p.txt(x + 13, y, 144, key, 15)
            p.bar(x + 157, y + 5, 139, 9, "E4EDF2")
            p.bar(x + 157, y + 5, 139 * val / 100, 9, c)
            p.txt(x + 297, y, 46, f"{val}%", 15, INK, True)
        for k, line in enumerate(lines):
            if line:
                p.txt(x + 13, 536 + 24 * k, 336, line, 14.4)
        for k, (logo, date, ev) in enumerate(logos):
            mid = x + (90 + 180 * k if len(logos) == 2 else 180)
            f = MARKS / (logo.split()[0].lower() + ".png")
            pic = p.slide.shapes.add_picture(str(f), px(mid), px(717))
            # Avoid enlarging the original deal marks at 1920-pixel presentation width.
            max_width = pic.image.size[0] * deck.slide_width // 1920
            scale = min(px(100) / pic.width, px(48) / pic.height, max_width / pic.width)
            pic.width, pic.height = round(pic.width * scale), round(pic.height * scale)
            pic.left, pic.top = px(mid) - pic.width // 2, px(743) - pic.height // 2
            pic._element.xpath(".//p:cNvPr")[0].set("descr", logo)
            p.txt(mid - 86, 776, 172, date, 14, INK, True)
            if ev:
                p.txt(mid - 86, 800, 172, ev, 14, INK, True)
    for k, t in enumerate(
        [
            "Source  Barclays, Project Prism, pp. 6 and 21. Management forecasts. EBITDA mix and margins exclude corporate and IT allocations.",
            "(1)  Twelve months through October 2025.   (2)  Twelve months through November 2025.   (3)  Year through September 2025.",
            "Both Plastiq measures use Plastiq Pay volume as the denominator in the source. Barclays did not list an enterprise value for Rollfi.",
        ]
    ):
        p.txt(38, 858 + 25 * k, 1244, t, 14)


ROWS = [
    ("Revenue", "954 970 1,034 250 255 261 268 1,034 242 258 262 267 1,030 7 (3) (0) 1 5"),
    ("Growth", "8 . 8 . . . . 8 . . . . 8 . . . . 50"),
    ("Pro forma growth", ". . 7 . . . . 7 . . . . 6 . . . . 50"),
    ("Cost of revenue", "580 574 614 149 151 155 159 614 145 154 156 158 615 4 (3) (1) 1 (1)"),
    ("Gross profit", "374 396 420 101 104 106 110 420 98 103 105 109 415 3 0 1 1 6"),
    ("Margin", "39 41 41 40 41 41 41 41 40 40 40 41 40 13 59 36 2 36"),
    ("Operating expense", "230 . 260 64 65 65 67 260 61 62 63 64 250 3 3 2 2 11"),
    ("Operating income", "144 . 161 37 39 41 43 160 37 41 43 45 165 0 (2) (2) (2) (5)"),
    ("Margin", "15 . 16 15 15 16 16 15 15 16 16 17 16 (40) (74) (60) (73) (56)"),
    ("Adjusted EBITDA", "224 238 245 58 60 62 64 245 58 63 64 66 251 (0) (3) (2) (2) (5)"),
    ("Margin", "24 25 24 23 24 24 24 24 24 24 25 25 24 (86) (76) (74) (78) (63)"),
    ("Net income", "59 . 60 13 15 17 19 65 12 15 16 17 63 1 0 1 2 2"),
    ("Margin", "6 . 6 5 6 7 7 6 5 6 6 6 6 30 15 55 70 17"),
]


def budget(deck):
    p = Page(deck, 5, "Financial Summary – 2026 Budget vs Consensus")
    p.txt(38, 121, 164, "$ in millions", 14)
    p.txt(38, 162, 164, "Rate differences in bp", 14)
    for x, w, name, c in [
        (202, 120, "Forecasts", BLUE),
        (322, 60, "Budget", BLUE),
        (382, 300, "Company forecasts", "007DA7"),
        (682, 300, "Wall Street consensus", "862C87"),
        (982, 300, "Forecast less consensus", "485E71"),
    ]:
        p.bar(x, 108, w - 2, 38, c)
        p.txt(x, 118, w - 2, name, 14, "FFFFFF", True, True)
    for k, t in enumerate(
        ["2025E", "PF ’25E", "2026E"] + ["Q1 ’26", "Q2 ’26", "Q3 ’26", "Q4 ’26", "2026E"] * 3
    ):
        x = 202 + 60 * k
        p.txt(x, 161, 60, t, 14, BLUE, True, True)
    p.bar(38, 192, 1244, 1, BLUE)
    for i, (key, vals) in enumerate(ROWS):
        y = 202 + 40 * i
        strong = i in (0, 4, 7, 9, 11)
        rate = i in (1, 2, 5, 8, 10, 12)
        if strong:
            p.bar(38, y - 8, 1244, 36, "E4F2F8")
        p.txt(38 + 14 * rate, y, 160, key, 15, INK, bold=strong)
        assert len(vals.split()) == 18
        for k, v in enumerate(vals.split()):
            if v == ".":
                continue
            if rate and k < 13:
                v += "%"
            p.txt(202 + 60 * k, y, 60, v, 14, INK, True, strong and k in (0, 2, 7, 12, 17))
    for x in [382, 682, 982]:
        p.bar(x, 146, 1, 569, "B9CBD7")
    p.bar(38, 718, 1244, 1, BLUE)
    p.txt(38, 742, 1244, "Operating expenses absorb the gross profit advantage", 18, BLUE, bold=True)
    p.txt(
        38,
        778,
        1244,
        "Management forecasts $6m more gross profit than consensus, but $11m more operating expense. The resulting $5m operating income",
        16,
    )
    p.txt(
        38,
        805,
        1244,
        "shortfall is concentrated in the second half. Management also raised its net income forecast from $60m in the January 20 budget to $65m.",
        16,
    )
    for k, t in enumerate(
        [
            "Source  Barclays, Project Prism, p. 7. Budget dated January 20, 2026. Management forecasts dated January 23. FactSet and broker research as of January 28.",
            "Differences follow the published figures and may vary from subtraction of rounded amounts. Parentheses indicate a negative difference, including rounded zero.",
            "Pro forma 2025 includes a full year of Boom, DMS and Sila Money. Blank cells indicate figures omitted from the source.",
        ]
    ):
        p.txt(38, 855 + 25 * k, 1244, t, 13.5)


def build(deck):
    segments(deck)
    budget(deck)
