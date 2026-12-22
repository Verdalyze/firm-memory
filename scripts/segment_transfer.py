"""Open-reference study of Priority management forecasts, Barclays c2 pp. 20-21."""

from pathlib import Path

PERIODS = ["2023A", "2024A", "2025E", "PF 2025E", "2026E", "2027E"]
SEGMENTS = ["Merchant Solutions", "Treasury Solutions", "Payables"]
COLORS = ["862C87", "009B9E", "00A8DF"]
METRICS = ["Revenue", "Gross Profit", "Adjusted EBITDA"]
TOTALS = [[756, 880, 954, 970, 1034, 1116], [275, 328, 374, 396, 420, 456], [168, 204, 224, 238, 245, 267]]
MIX = [
    [(77, 18, 5), (70, 20, 10), (67, 22, 11), (68, 22, 10), (66, 23, 11), (65, 24, 11)],
    [(50, 45, 5), (41, 51, 8), (39, 54, 7), (42, 51, 7), (40, 53, 7), (39, 54, 7)],
    [(49, 50, 1), (40, 57, 3), (37, 59, 4), (40, 56, 4), (38, 58, 4), (36, 59, 5)],
]
GROWTH = [
    [None, (5, 36, 117), (5, 19, 13), None, (7, 12, 10), (6, 13, 9)],
    [None, (-1, 36, 68), (7, 19, 15), None, (16, 10, 9), (5, 11, 7)],
]
MARGINS = [
    None,
    [(23, 94, 35), (22, 93, 27), (22, 94, 28), (25, 93, 28), (24, 92, 28), (24, 91, 27)],
    [(19, 84, 5), (18, 86, 9), (17, 84, 13), (20, 83, 13), (18, 81, 13), (18, 80, 13)],
]
PF = [(5, 12, None), (1, 10, None)]
ROWS = [
    [109, 109, 112, 129, 127, 133],
    [111, 155, 182, 178, 196, 217],
    [2, 8, 14, 14, 15, 16],
    [-54, -67, -83, -83, -93, -100],
]
BLUE = "00599D"
INK = "152839"


def reconcile(segments, cost, total):
    if cost is None or cost > 0:
        raise ValueError("Expected a signed corporate allocation")
    subtotal = sum(segments)
    residual = total - subtotal - cost
    if abs(residual) > 1:
        raise ValueError("Reported EBITDA does not reconcile within $1m")
    return subtotal, residual


def bridge(start, end, opening, closing):
    a = reconcile(start[:-1], start[-1], opening)[1]
    b = reconcile(end[:-1], end[-1], closing)[1]
    return [y - x for x, y in zip(start, end, strict=True)] + [b - a]


def render(path, hole=72, *, impress=False, deck=None):
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.oxml.xmlchemy import OxmlElement

    from scripts.native_trends import label, paint, px, rgb

    if deck is None:
        deck = Presentation()
    offset = len(deck.slides)
    deck.slide_width, deck.slide_height = px(1320), px(1020)

    def bar(x, y, w, h, color):
        shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, *map(px, (x, y, w, h)))
        shape.line.fill.background()
        paint(shape.fill, color)
        shape._element.xpath("./p:style/a:effectRef")[0].set("idx", "0")

    def txt(x, y, w, val, size=15, color=INK, center=False, bold=False):
        label(slide, (x, y, w, size * 1.25), str(val), size, color, bold, center=center)

    def page(n, title):
        nonlocal slide
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        txt(38, 37, 1240, title, 37, "101D2A")
        bar(38, 953, 1244, 1.3, "00A8DF")
        footer = "January 2026" if offset else "Management forecasts, January 2026"
        txt(38, 966, 600, "Priority Technology Holdings     •     " + footer, 13)
        txt(1250, 966, 30, n + offset, 13, center=True)

    slide = None
    page(1, "Financial Breakdown by Segment")
    txt(38, 106, 300, "$ in millions", 14)
    for j, name in enumerate(SEGMENTS):
        x = 717 + j * 205
        bar(x, 110, 22, 9, COLORS[j])
        txt(x + 30, 105, 169, name, 14)
    bar(737, 139, 181, 712, "EFF5F8")
    for j, p in enumerate(PERIODS):
        x = 191 + j * 182
        bar(x, 139, 181, 33, BLUE if j != 3 else "41758F")
        txt(x, 145, 181, p + (" (1)" if j == 3 else ""), 17, "FFFFFF", True, True)
    for i, metric in enumerate(METRICS):
        y = 181 + 235 * i
        txt(38, y + 48, 151, metric, 17, BLUE, False, True)
        lines = [("Segment mix", MIX[i])]
        if i:
            lines.append(("Margin", MARGINS[i]))
        if i < 2:
            lines.extend([("YoY growth", GROWTH[i]), ("PF growth (1)", [None] * 4 + [PF[i], None])])
        for row, (name, _) in enumerate(lines):
            txt(38, y + 137 + 21 * row, 150, name, 14)
        for j, p in enumerate(PERIODS):
            cx = 281 + j * 182
            data = CategoryChartData()
            data.categories = SEGMENTS
            data.add_series(metric + " " + p, [v / 100 for v in MIX[i][j]], "0%")
            chart = slide.shapes.add_chart(
                XL_CHART_TYPE.DOUGHNUT, *map(px, (cx - 62, y, 124, 124)), data
            ).chart
            chart.has_title = chart.has_legend = False
            (ring,) = chart._chartSpace.xpath("//c:doughnutChart")
            nodes = ring.xpath("./c:holeSize")
            el = nodes[0] if nodes else OxmlElement("c:holeSize")
            el.set("val", str(hole))
            if not nodes:
                ring.append(el)
            for k, point in enumerate(chart.series[0].points):
                paint(point.format.fill, COLORS[k])
                point.format.line.width = px(1)
                point.format.line.color.rgb = rgb("FFFFFF")
            # Impress exports every native doughnut at 50%. Only compensate in the PDF staging file.
            if impress:
                size = 98 * hole / 100
                cutout = slide.shapes.add_shape(
                    MSO_SHAPE.OVAL, *map(px, (cx - size / 2, y + 62 - size / 2, size, size))
                )
                paint(cutout.fill, "EFF5F8" if j == 3 else "FFFFFF")
                cutout.line.fill.background()
                cutout._element.xpath("./p:style/a:effectRef")[0].set("idx", "0")
            txt(cx - 45, y + 51, 90, f"${TOTALS[i][j]:,}", 16, INK, True)
            for k, c in enumerate(COLORS):
                x = cx - 78 + k * 52
                bar(x + 4, y + 129, 44, 3, c)
                for row, (_, values) in enumerate(lines):
                    if values[j] is None:
                        continue
                    v = values[j][k]
                    if v is not None:
                        txt(x, y + 137 + 21 * row, 52, f"{v}%" if v >= 0 else f"({-v}%)", 14, INK, True)
        if i < 2:
            bar(38, y + 227, 1244, 1, "B7C9D3")
    txt(
        38,
        871,
        1244,
        "Source  Barclays, Project Prism, pp. 20–21. Management forecasts. Ring centers include corporate allocations. Segment mix, margins and growth exclude them.",
        14,
    )
    txt(
        38,
        895,
        1244,
        "Payables shares follow p. 21. The p. 20 schedule shows 7% and 8% for 2024A and 2025E gross profit and 4% for 2027E EBITDA, respectively.",
        14,
    )
    txt(
        38,
        919,
        1244,
        "(1)  Pro forma 2025 includes a full year of Boom, DMS and Sila Money. Blank cells indicate rates omitted from the chart.",
        14,
    )

    page(
        2,
        "Adjusted EBITDA by Segment and Corporate Allocations"
        if offset
        else "Treasury Solutions accounts for 59% of 2027E segment EBITDA",
    )
    txt(38, 111, 790, "Change in adjusted EBITDA, 2023A to 2027E ($ in millions)", 18, BLUE, False, True)
    bar(38, 143, 792, 1, BLUE)
    cols = list(zip(*ROWS))
    totals = TOTALS[2]
    changes = bridge(cols[0], cols[-1], totals[0], totals[-1])
    running = 0
    for j, (name, v, color) in enumerate(
        zip(
            ["2023A", "Merchant", "Treasury", "Payables", "Corporate", "Rounding", "2027E"],
            [totals[0], *changes, totals[-1]],
            [BLUE, *COLORS, "8A5961", "748C9D", BLUE],
            strict=True,
        )
    ):
        x = 54 + 112 * j
        if j == 6:
            running = 0
        top = 494 - max(running, running + v)
        bar(x, top, 84, abs(v), color)
        running += v
        if j < 6:
            bar(x + 84, 494 - running, 28, 1, "879CAB")
        txt(x, top - 27, 84, f"(${-v})" if v < 0 else ("+" if 0 < j < 6 else "") + f"${v}", 16, INK, True)
        txt(x - 13, 505, 110, name, 15, INK, True)
    bar(38, 494, 792, 1, INK)
    for j, (title, body) in enumerate(
        [
            (
                "Earnings mix",
                "Treasury generates 24% of segment revenue and\n59% of segment EBITDA in 2027E. Its EBITDA\nmargin is 80%, against 18% for Merchant.",
            ),
            (
                "Contribution to growth",
                "Treasury adds $106m of the $144m increase in\nsegment EBITDA. Corporate costs rise by $46m,\nabsorbing nearly a third of that increase.",
            ),
            (
                "Allocation basis",
                "Treasury contributes $217m of $366m before\nallocations. Applying 59% to consolidated EBITDA\nwould imply $158m, understating it by $59m.",
            ),
        ]
    ):
        y = 111 + j * 150
        txt(868, y, 414, title, 18, BLUE, False, True)
        bar(868, y + 32, 414, 1, BLUE)
        txt(868, y + 83, 414, body, 17)
    txt(38, 563, 450, "Adjusted EBITDA ($ in millions)", 18, BLUE, False, True)
    bar(38, 596, 1244, 1, BLUE)
    subtotals, rounding = zip(*(reconcile(c[:3], c[3], t) for c, t in zip(cols, totals, strict=True)))
    bar(805, 598, 159, 286, "EFF5F8")
    for j, p in enumerate(PERIODS):
        txt(325 + j * 160, 606, 160, p, 16, BLUE, True, True)
    for i, (name, row) in enumerate(
        zip(
            [
                *SEGMENTS,
                "Segment EBITDA",
                "Corporate allocations",
                "Rounding difference",
                "Consolidated adjusted EBITDA",
            ],
            [*ROWS[:3], subtotals, ROWS[3], rounding, totals],
            strict=True,
        )
    ):
        y = 641 + 35 * i
        if i in (3, 6):
            bar(38, y - 7, 1244, 34, "DDECF5")
        if i < 3:
            bar(38, y + 4, 6, 13, COLORS[i])
        txt(54, y, 285, name, 16, INK, False, i in (3, 6))
        for j, v in enumerate(row):
            txt(325 + j * 160, y, 160, f"(${-v})" if v < 0 else f"${v}", 16, INK, True, i in (3, 6))
    txt(
        38,
        899,
        1244,
        "Source  Barclays, Project Prism, pp. 20–21. Changes calculated from rounded management forecasts. The residual reconciles displayed amounts.",
        14,
    )
    txt(
        38,
        922,
        1244,
        "PF 2025E shows an alternative acquisition basis for 2025. The bridge uses the two endpoints only.",
        14,
    )
    if path is not None:
        deck.save(path)


if __name__ == "__main__":
    import sys

    render(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 72, impress="--impress" in sys.argv)
