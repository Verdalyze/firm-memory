"""Open-reference study of the Utz committee comparison, page 12. Values in cents."""

import sys
from pathlib import Path

from firm_memory import render_pptx as rp

ROWS = [
    (
        "Illustrative discounted|cash flow analysis",
        (1110, 1550),
        (1060, 1480),
        "Forecast, DCF and WACC methods unchanged.|WACC rose from 7.7%–8.3% in June to 7.9%–8.5% in July.|Unlevered asset beta rose from 0.60 to 0.61.",
    ),
    (
        "Illustrative future|share price analysis",
        (765, 1210),
        (785, 1145),
        "Same method. NTM multiples narrowed from 7.7x–9.8x to 7.8x–9.4x.|The new limits reflect the current multiple and the one-year median.|Cost of equity increased from 9.5% to 9.8%.",
    ),
    (
        "Selected publicly|traded companies|FV / 2027E EBITDA",
        (450, 855),
        (570, 900),
        "Peer group unchanged. Selected multiples increased from|6.3x–8.3x to 6.6x–8.6x 2027E EBITDA.",
    ),
    (
        "Selected precedent|transactions",
        (1025, 1325),
        (1015, 1315),
        "The selected precedent transactions did not change.",
    ),
    (
        "All-cash premiums paid",
        (915, 1055),
        (935, 1080),
        "The same 30% to 50% premium range applies to the July share price|of $7.21, up from $7.05 in June.",
    ),
    (
        "52-week intraday|trading range",
        (678, 1467),
        (678, 1467),
        "The 52-week intraday low and high were unchanged.",
    ),
    (
        "Selected analyst|price targets|Undiscounted",
        (850, 1500, 1200),
        (800, 1500, 1050),
        "Coverage and the high target were unchanged. Piper Sandler cut its|target from $13.00 to $10.00. UBS lowered its target from $8.50 to|$8.00, setting the new low. The median fell from $12.00 to $10.50.",
    ),
]


def offset(value):
    return 35 + (value - 400) * 0.115


def geometry(lo, hi, median=None):
    values = (lo, hi) if median is None else (lo, hi, median)
    if (
        any(type(v) is not int for v in values)
        or not 400 <= lo < hi <= 1600
        or (median is not None and not lo <= median <= hi)
    ):
        raise ValueError("Outside the common share-price scale or invalid interval")
    return tuple(map(offset, values))


def usd(cents):
    return f"${cents / 100:.2f}"


def render(out):
    p = rp.PT
    s = rp._Slide()
    ink, blue, grey = "273549", "2154AE", "506273"

    def text(t, x, y, w, h, size=9, c=ink, a="l", role="Label", fill=None):
        rp.text(s, role, x * p, y * p, w * p, h * p, t.split("|"), size, c, False, a, "ctr", fill=fill)

    def rect(role, x, y, w, h, c, kind="rect"):
        rp.shape(s, role, x * p, y * p, w * p, h * p, fill=c, prst=kind)

    text(
        "Financial Analysis Comparison vs. June 19, 2026 Ulysses Committee Meeting", 24, 18, 916, 37, 22, blue
    )
    panels = [(130, "June 18, 2026", 705, "Proposal", 1410), (351, "July 17, 2026", 721, "Transaction", 1425)]
    for x, date, quote, label, offer in panels:
        rect("Date band", x, 65, 208, 20, "192C49")
        text(date, x, 65, 208, 20, 11, "FFFFFF", "ctr")
        for amount, caption, c in [(quote, "Share price", "247093"), (offer, label, "B14639")]:
            cx = x + offset(amount)
            text(f"{caption} {usd(amount)}", cx - 46, 103, 92, 19, 8.7, c, "ctr")
            rp.line(s, "Benchmark", cx * p, 121 * p, cx * p, 479 * p, c, 0.75, "dash")
        text(
            "Implied value per " + ("Class A " if label == "Transaction" else "") + "share",
            x,
            86,
            208,
            16,
            8.6,
            grey,
            "ctr",
            fill="FFFFFF",
        )
    text(
        "Fully diluted shares increased from 146.5m to 147.2m, reducing value by|$0.09 per share at the July 6 DCF midpoint. The increase comprises 0.1m|Class A shares and 0.6m restricted and performance stock units.",
        577,
        63,
        360,
        40,
    )
    text("Assumption adjustments", 577, 104, 360, 20, 10, blue)
    text("Method", 24, 104, 100, 20, 10, blue)
    for i in range(8):
        y = 129 + i * 50
        rp.line(s, "Row", 24 * p, y * p, 937 * p, y * p, "8296AB" if i in (0, 4, 7) else "C8D2DC", 0.55)
    text("For reference only", 24, 329, 112, 14, 8, grey)
    for i, (name, june, july, note) in enumerate(ROWS):
        y = 154 + i * 50
        text(name, 24, y - 21 + (6 if i == 4 else 0), 105, 42, 9.2)
        text(note, 577, y - 22, 360, 44, 9.3)
        for panel, values in zip(panels, (june, july), strict=True):
            x = panel[0]
            left, right, *median = geometry(*values)
            rect(
                "Range",
                x + left,
                y - 8,
                right - left,
                16,
                ["2659BB", "599AD3", "54677A", "358263", "A4B0BA", "A4B0BA", "A4B0BA"][i],
            )
            for benchmark in (panel[2], panel[4]):
                if values[0] < benchmark < values[1]:
                    rect("Benchmark notch", x + offset(benchmark) - 0.6, y - 8, 1.2, 16, "FFFFFF")
            text(usd(values[0]), x + left - 34, y - 6, 31, 12, 8.8, ink, "r", "Endpoint", "FFFFFF")
            text(usd(values[1]), x + right + 3, y - 6, 31, 12, 8.8, ink, "l", "Endpoint", "FFFFFF")
            if median:
                cx = x + median[0]
                rect("Median", cx - 4, y - 4, 8, 8, "122544", "diamond")
                text("Median " + usd(values[2]), cx - 30, y - 22, 60, 12, 8, ink, "ctr", fill="FFFFFF")
    text(
        "Source  Citi, Ulysses committee materials, p. 12. Ulysses forecasts, public filings and FactSet. Market data as of June 18 and July 17, 2026. Implied prices rounded to $0.05 except the 52-week range.|Fiscal year ends on the last Sunday closest to December 31. Treasury stock method, in millions. Basic shares rose from 143.89 to 143.96, RSUs fell from 1.77 to 1.67 and PSUs rose from 0.86 to 1.53.|Both dates include 0.02m options at $13.14, 0.38m at $15.51 and 0.26m at $16.34. July awards reflect expected performance at closing.",
        24,
        484,
        879,
        42,
        7.5,
        grey,
    )
    text("12", 909, 489, 28, 22, 10, ink, "r")
    rp.write_package([rp.slide_xml(s)], {"company": "Utz Brands"}, rp.H, out)


if __name__ == "__main__":
    with Path(sys.argv[1]).open("xb") as out:
        render(out)
