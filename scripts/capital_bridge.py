"""R14 open-reference replay. Integers denote tenths of a million."""

import sys
from pathlib import Path

from firm_memory import render_pptx as rp

# Independent transcription of reported total, Class A shares and partnership units.
BALANCES = [
    (928, 426, 502),
    (863, 417, 446),
    (862, 446, 416),
    (866, 592, 275),
    (889, 667, 221),
    (975, 795, 180),
]
MOVES = [(-56, -9), (-30, 29), (-141, 145), (-53, 76), (-41, 127)]
DATES = ["Dec 2021", "Dec 2022", "Dec 2023", "Dec 2024", "Dec 2025", "Sep 2026"]


def reconcile(balances, moves):
    if len(balances) < 2 or len(moves) != len(balances) - 1:
        raise ValueError("Expected two movements per interval")
    levels, rounding = [], []
    for total, a, b in balances:
        if min(total, a, b) < 0 or abs(a + b - total) > 1:
            raise ValueError("Components outside printed rounding precision")
        rounding.append(a + b - total)
    for (prev, _, _), (ex, net), (close, _, _) in zip(balances[:-1], moves, balances[1:], strict=True):
        if prev + ex < 0 or prev + ex + net != close:
            raise ValueError("Bridge does not reconcile")
        levels.append((prev, prev + ex, close))
    return levels, rounding


def render(out):
    levels, rounding = reconcile(BALANCES, MOVES)
    p = rp.PT
    s = rp._Slide()
    purple, dark, lilac, ink = "5C3980", "37294B", "AF93CF", "362D43"

    def text(t, x, y, w, h, size=10, c=ink, a="l", b=False):
        rp.text(s, "Label", x * p, y * p, w * p, h * p, t.split("|"), size, c, b, a, "ctr")

    def bar(name, x, y, w, h, c):
        rp.shape(s, name, x * p, y * p, w * p, h * p, fill=c)

    def rule(x, y, end):
        rp.line(s, "Guide", x * p, y * p, end * p, y * p, "A699B6", 0.55)

    def y(v):
        return 384 - v * 0.266

    text("Perella Weinberg share count and ownership mix", 38, 21, 660, 38, 24, purple)
    text("Class A shares and partnership units, millions", 39, 58, 660, 20, 12, ink)
    for i, (key, c) in enumerate(
        [("Class A shares", purple), ("Partnership units", dark), ("Net unit exchanges", lilac)]
    ):
        bar("Key", 750, 27 + 16 * i, 16, 9, c)
        text(key, 774, 23 + 16 * i, 150, 16, 10)
    rule(38, 384, 922)
    for i, (total, shares, units) in enumerate(BALANCES):
        x = 65 + 166 * i
        # Total fixes the bar top. Retain both published labels when components round differently.
        bar("Units", x - 16, y(units), 32, 384 - y(units), dark)
        bar("Shares", x - 16, y(total), 32, y(units) - y(total), purple)
        for n, mid in [(units, units / 2), (shares, (total + units) / 2)]:
            text(f"{n / 10:.1f}", x - 16, y(mid) - 9, 32, 18, 10, "FFFFFF", "ctr")
        text(f"{total / 10:.1f}", x - 24, y(total) - 21, 48, 18, 11, ink, "ctr", True)
        text(DATES[i], x - 29, 390, 58, 17, 9, ink, "ctr", True)
        if i == len(levels):
            continue
        for j, (v, start, end) in enumerate(zip(MOVES[i], levels[i][:-1], levels[i][1:], strict=True)):
            mid = x + (j + 1) * 166 / 3
            top, bottom = sorted((y(start), y(end)))
            rule(mid - 166 / 3 + 16, y(start), mid - 16)
            bar(
                "Exchange" if j == 0 else "Issuance",
                mid - 16,
                top,
                32,
                bottom - top,
                lilac if j == 0 else purple,
            )
            label = f"({-v / 10:.1f})" if v < 0 else f"{v / 10:.1f}"
            text(label, mid - 24, bottom + 2 if v < 0 else top - 19, 48, 16, 10, ink, "ctr")
            text(
                "Net unit|exchanges" if j == 0 else "Net Class A|issuance",
                mid - 26,
                391,
                52,
                28,
                8.5,
                ink,
                "ctr",
            )
        rule(x + 2 * 166 / 3 + 16, y(levels[i][-1]), x + 166 - 16)
    a, b = BALANCES[0], BALANCES[-1]
    text(
        f"Class A shares rose from {a[1] / a[0]:.0%} to {b[1] / b[0]:.0%} of the total. Combined shares and units increased by {(b[0] - a[0]) / 10:.1f} million.",
        38,
        437,
        883,
        25,
        13,
        purple,
        "l",
        True,
    )
    rule(38, 478, 922)
    differences = " and ".join(d for d, delta in zip(DATES, rounding, strict=True) if delta)
    text(
        f"Source: Perella Weinberg Partners, October 2026 investor presentation, p. 12. Components differ from reported totals by 0.1 million in {differences} due to rounding.|Exchanges include cash and share settlements. Net issuance includes exchanges, repurchases and other share activity. The final period covers nine months.",
        38,
        485,
        890,
        37,
        8,
        "51495C",
    )
    rp.write_package([rp.slide_xml(s)], {"company": "Perella Weinberg Partners"}, rp.H, out)


if __name__ == "__main__":
    with Path(sys.argv[1]).open("xb") as out:
        render(out)
