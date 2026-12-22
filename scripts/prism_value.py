"""Priority valuation exhibits, Barclays January book c2, printed pp. 14–15 and 17–18."""

import json
from pathlib import Path

from scripts.prism import BLUE, INK, Page

PALE = "DDECF5"
GRAY = "EAF0F4"
RULE = "B2C8D7"
CYAN = "00A8DF"


def section(p, x, y, w, title):
    p.bar(x, y, w, 27, BLUE)
    p.txt(x + 9, y + 3, w - 18, title, 16, "FFFFFF", bold=True)


def dcf(deck):
    p = Page(deck, 8, "Preliminary Discounted Cash Flow Analysis")
    section(p, 38, 108, 1244, "Unlevered free cash flow    ($ in millions)")
    p.bar(1163, 136, 119, 412, GRAY)
    rows = [
        ("Year ending December 31", "2025E 2026E 2027E 2028E 2029E 2030E Terminal"),
        ("Revenue", "$954 $1,034 $1,116 $1,183 $1,245 $1,305 $1,305"),
        ("Adjusted EBITDA before stock compensation", "$224 $245 $267 $282 $294 $305 $305"),
        ("    Margin", "24% 24% 24% 24% 24% 23% 23%"),
        ("Stock-based compensation", "(10) (8) (10) (12) (12) (12) (12)"),
        ("Depreciation and amortization", "(61) (73) (66) (57) (54) (51) (28)"),
        ("EBIT", "$153 $164 $191 $213 $228 $242 $265"),
        ("Taxes at 26%", "(43) (50) (55) (59) (63) (69)"),
        ("Unlevered net income", "$121 $142 $157 $168 $179 $196"),
        ("Add back depreciation and amortization", "73 66 57 54 51 28"),
        ("Capital expenditures", "(23) (25) (26) (28) (28) (28)"),
        ("Change in working capital", "(3) (2) (1) (1) (1) (1)"),
        ("Business acquisitions", "(4) – – – – –"),
        ("Contingent consideration", "(22) (18) (4) – – –"),
        ("Unlevered free cash flow", "$142 $162 $182 $194 $201 $195"),
        ("Cumulative unlevered free cash flow", "$142 $304 $487 $680 $881 ·"),
    ]
    for i, (name, line) in enumerate(rows):
        y = 141 + 25.5 * i
        if i in (6, 8, 14):
            p.bar(38, y - 3, 1244, 24, PALE if i == 14 else GRAY)
        if i == 0:
            p.bar(38, y + 22, 1244, 1.2, CYAN)
        strong = i in (0, 2, 6, 8, 14)
        p.txt(45, y, 377, name, 15, BLUE if i == 0 else INK, bold=strong)
        for j, v in enumerate(line.split(), start=int(i > 6)):
            if v != "·":
                p.txt(432 + j * 120, y, 111, v, 15, BLUE if i == 0 else INK, right=True, bold=strong)
    section(p, 38, 561, 488, "Equity value before tax loss benefits")
    section(p, 549, 561, 733, "Value per share including tax loss benefits")
    for j, (name, v) in enumerate(
        [
            ("Present value of terminal value", "$1,143"),
            ("Present value of forecast cash flows", "652"),
            ("Enterprise value", "$1,795"),
            ("Less debt", "(1,055)"),
            ("Less minority interest", "(4)"),
            ("Add cash", "77"),
            ("Equity value", "$812"),
            ("Fully diluted shares (millions)", "87"),
            ("Implied value per share", "$9.36"),
        ]
    ):
        y = 599 + 29 * j
        if j in (2, 6, 8):
            p.bar(38, y - 3, 488, 26, PALE)
        p.txt(45, y, 360, name, 15, bold=j in (2, 6, 8))
        p.txt(405, y, 111, v, 15, right=True, bold=j in (2, 6, 8))
    p.txt(550, 599, 720, "Terminal EV / adjusted EBITDA, based on 2030E EBITDA of $305 million", 15)
    for i, row in enumerate(
        [
            "WACC 6.0x 6.5x 7.0x 7.5x",
            "10.5% $9.40 $10.47 $11.54 $12.62",
            "11.5% $8.65 $9.68 $10.71 $11.73",
            "12.5% $7.95 $8.93 $9.91 $10.89",
            "13.5% $7.27 $8.21 $9.15 $10.09",
            "14.0% $6.95 $7.87 $8.79 $9.70",
        ]
    ):
        y = 633 + 31 * i
        p.bar(549, y + 24, 733, 1, RULE)
        for j, v in enumerate(row.split()):
            hit = v in ("$6.95", "$12.62")
            if hit:
                p.bar(549 + j * 146, y - 3, 146, 26, PALE)
            p.txt(
                549 + j * 146,
                y,
                146,
                v,
                16,
                BLUE if not i or not j else INK,
                center=True,
                bold=hit or not i or not j,
            )
    p.txt(550, 830, 730, "The present value of net operating losses adds $0.05 to $0.06 per share.", 15)
    p.txt(
        38,
        882,
        1244,
        "Source  Barclays, Project Prism, pp. 14–15. Management forecasts. Valuation date December 31, 2025. Midyear discounting applies to forecast cash flows and year-end discounting to terminal value.",
        13,
    )
    p.txt(
        38,
        906,
        1244,
        "Terminal depreciation and capital expenditures are normalized. Source totals reflect unrounded inputs. The equity bridge excludes net operating losses and the sensitivity includes them.",
        13,
    )


def summary(deck):
    p = Page(deck, 9, "Preliminary Prism Valuation Summary")
    section(p, 38, 108, 816, "Implied price per share")
    section(p, 873, 108, 409, "Valuation assumptions")

    def x(v):
        return 284 + 31 * v

    for v in (0, 5, 10, 15):
        p.bar(x(v), 212, 1, 615, GRAY)
        p.txt(x(v) - 22, 832, 44, f"${v}", 14, center=True)
    markers = [(4.87, "862C87"), (5.86, BLUE)]
    p.bar(x(6), 212, x(6.15) - x(6), 615, "C39A53")
    for v, color in markers:
        for y in range(184, 827, 12):
            p.bar(x(v), y, 1.7, 7, color)
    p.txt(
        80, 156, x(4.87) - 85, "Unaffected close   Nov 7, 2025     $4.87", 14, "862C87", right=True, bold=True
    )
    p.txt(x(5.86) + 5, 156, 370, "$5.86     Jan 28, 2026 close", 14, BLUE, bold=True)
    p.txt(x(6) + 7, 187, 342, "$6.00–6.15     Nov 9, 2025 bid", 14, "89602B", bold=True)
    for y, name in [(217, "Valuation methods"), (513, "Reference only")]:
        p.txt(38, y, 235, name, 16, BLUE, bold=True)
        p.bar(38, y + 25, 1244, 1, CYAN)
    rows = [
        ("2025E PF adj. EBITDA", 3.68, 9.22, "5.5x–7.5x on $238m pro forma EBITDA"),
        ("2026E adj. EBITDA", 2.74, 8.45, "5.0x–7.0x on $245m forecast EBITDA"),
        ("Sum of the parts", 3.74, 9.70, "2025E and 2026E segment multiples"),
        ("Precedent transactions", 7.03, 16.10, "7.0x–10.0x LTM PF and 6.5x–9.5x NTM EBITDA"),
        ("Five-year DCF", 6.95, 12.62, "10.5%–14.0% WACC, 6.0x–7.5x exit, with NOLs"),
        ("Five-year LBO", 5.68, 9.09, "4.5x leverage, 6.0x–7.5x exit, 20%–25% IRR"),
        ("Analyst targets", 6, 13, "Published broker price targets"),
        ("LTM trading range", 4.44, 12.47, "Twelve months through November 7, 2025"),
        ("Unaffected close premium", 6.09, 8.04, "25%–65% premium to the November 7 close"),
        ("30-day VWAP premium", 8.36, 10.70, "25%–60% premium to the November 7 VWAP"),
    ]
    for i, (name, lo, hi, note) in enumerate(rows):
        y = 268 + 51 * i + (45 if i >= 5 else 0)
        p.txt(38, y, 210, name, 15)
        p.txt(882, y, 400, note, 14.5)
        p.bar(x(lo), y + 2, x(hi) - x(lo), 15, CYAN if i < 5 else "6598B3")
        for v, _ in markers:
            if lo < v < hi:
                p.bar(x(v), y + 2, 1.7, 15, "FFFFFF")
        if lo <= 6.15 and hi >= 6:
            p.bar(x(max(6, lo)), y + 2, x(6.15) - x(max(6, lo)), 15, "C39A53")
        p.bar(x(lo) - 67, y, 64, 20, "FFFFFF")
        p.txt(x(lo) - 67, y, 61, f"${lo:.2f}", 15, right=True)
        p.txt(x(hi) + 6, y, 62, f"${hi:.2f}", 15)
    p.txt(
        38,
        862,
        1244,
        "The $6.15 bid high falls $0.80 below the DCF low and $0.88 below the precedent transaction low. The bid range sits inside the public company ranges.",
        16,
        BLUE,
    )
    p.txt(
        38,
        901,
        1244,
        "Source  Barclays, Project Prism, p. 17. Management forecasts, FactSet, Bloomberg and broker research. Market data as of January 28, 2026. Values use fully diluted shares.",
        13,
    )


def prices(deck):
    p = Page(deck, 10, "Analysis at Various Prices")
    text = " ".join(
        json.loads(Path("corpus/research/segment-transfer/book2.json").read_text())["pages"][22][
            "text"
        ].split()
    )

    def read(key):
        values = text.split(key + " ", 1)[1].split()[:18]
        if len(values) != 18 or not all(v[0] in "$0123456789(-" for v in values):
            raise ValueError(key)
        return ["–" if v == "-" else v for v in values]

    section(
        p,
        38,
        108,
        1244,
        "Transaction prices and implied enterprise values    ($ in millions, except per share data)",
    )
    p.bar(424, 144, 128, 718, PALE)
    p.bar(287, 144, 136, 718, GRAY)
    for x, w, t in [
        (287, 68, "Current"),
        (355, 68, "Unaff."),
        (424, 128, "Nov 9 bid"),
        (552, 730, "Illustrative transaction prices"),
    ]:
        p.txt(x, 151, w, t, 14, BLUE, True, True)
    p.bar(38, 174, 1244, 1.5, CYAN)
    for y, t in [(454, "Premium / (discount) to benchmark prices"), (716, "Enterprise value multiples")]:
        p.bar(38, y, 1244, 26, BLUE)
        p.txt(47, y + 3, 1150, t, 15, "FFFFFF", bold=True)
    rows = [
        ("Price per share", "Price per Share"),
        ("Premium to unaffected close", "% Premium to Unaffected (11/7/25)"),
        ("Fully diluted shares (millions)", "Fully Diluted Shares O/S"),
        ("Equity value", "Total Equity Value"),
        ("Add total debt", "Plus: Total Debt"),
        ("Add minority interest", "Plus: Minority Interest"),
        ("Less cash and equivalents", "Less: Cash and Cash Equivalents"),
        ("Enterprise value", "Total Enterprise Value PRTH"),
        ("Premium to unaffected EV", "Premium to Unaffected EV (11/7/25) $1,409"),
        ("Jan 28 close", "Current Share Price (1/28/2026) $5.86"),
        ("Nov 7 close", "Unaffected Share Price (11/7/25) $4.87"),
        ("Pre-Q3 earnings", "Day Prior to Q3 Earnings (11/5/25) $6.94"),
        ("30-day VWAP", "30-Day VWAP as of 11/7/25 $6.69"),
        ("90-day VWAP", "90-Day VWAP as of 11/7/25 $7.29"),
        ("52-week high", "52-Week High as of 11/7/25 (1/3/25) $12.47"),
        ("52-week low", "52-Week Low as of 11/7/25 (11/7/25) $4.44"),
        ("2025E PF revenue", "CY25E PF Revenue(1) $970"),
        ("2026E revenue", "CY26E Revenue $1,034"),
        ("2025E PF adj. EBITDA", "CY25E PF Adj. EBITDA(1) $238"),
        ("2026E adj. EBITDA", "CY26E Adj. EBITDA $245"),
    ]
    for i, (label, key) in enumerate(rows):
        y = 183 + i * 29 if i < 9 else 490 + (i - 9) * 31 if i < 16 else 750 + (i - 16) * 29
        if i in (3, 7):
            p.bar(38, y - 5, 1244, 1, CYAN)
        p.txt(41, y, 240, label, 14, bold=i in (0, 3, 7))
        if i >= 9:
            p.txt(212, y, 65, key.split()[-1], 14, BLUE, right=True)
        for j, val in enumerate(read(key)):
            x, w = (
                (287 + 68 * j, 68)
                if j < 2
                else (424 + (j - 2) * 64, 64)
                if j < 4
                else (552 + (j - 4) * 52, 52)
            )
            p.txt(x, y, w, val, 13 if j >= 4 else 14, INK, True, i in (0, 3, 7))
    p.txt(
        38,
        876,
        1244,
        "Source  Barclays, Project Prism, p. 18. FactSet, company filings and management forecasts. January 28, 2026 market data. Unaffected date and trailing benchmarks as of November 7, 2025.",
        13,
    )
    p.txt(
        38,
        899,
        1244,
        "The pre-earnings close is November 5, 2025. Pro forma 2025 includes a full year of Boom, DMS and Sila Money. Displayed shares and values are independently rounded.",
        13,
    )


def build(deck):
    dcf(deck)
    summary(deck)
    prices(deck)
