"""Research renderer for two matched valuation panels, using reviewed local evidence."""

import json
from math import isfinite
from pathlib import Path

from firm_memory import render_pptx as rp
from firm_memory.landscape import _company


def layout(values, split):
    count = len(values)
    if not 0 < split < count or not 2 <= count <= 6:
        raise ValueError("Expected subject cases followed by peers")
    n = len(values[0])
    if n not in (1, 2) or any(len(row) != n for row in values):
        raise ValueError("Every group needs a value for every series")
    if any(type(v) not in (int, float) or not isfinite(v) or v < 0 for row in values for v in row):
        raise ValueError("Check missing or negative multiples")
    maximum = max(max(row) for row in values)
    if maximum == 0:
        raise ValueError("Cannot scale an all-zero panel")
    width = (0.57 if n == 1 else 0.36) / count
    return [
        {
            "center": (i + 0.5) / count,
            "width": width,
            "divider": i + 1 == split,
            "bars": [((i + 0.5) / count + (j - (n - 1) / 2) * width, v / maximum) for j, v in enumerate(row)],
        }
        for i, row in enumerate(values)
    ]


def draw(data, marks, output):
    pt = rp.PT
    h = round(rp.W * 618 / 800)
    slide = rp._Slide(h)
    pictures = []
    navy, blue, ink = "00366B", "224A7F", "111111"
    palette = [blue, "6C96CD"]
    groups = data["groups"]
    split = data["split"]

    def label(name, value, x, y, w, height, size, color=ink, bold=False, align="ctr", italic=False):
        actual, lines = rp.fit(value, w * pt, height * pt, size, size - 1, bold)
        rp.text(
            slide,
            name,
            x * pt,
            y * pt,
            w * pt,
            height * pt,
            lines,
            actual,
            color,
            bold,
            align,
            "ctr",
            italic,
            title=name == "Title",
        )

    def line(x, y, X, Y, color, weight):
        rp.line(slide, "Rule", x * pt, y * pt, X * pt, Y * pt, color, weight)

    label("Title", data["title"], 52, 54, 830, 34, 21, navy, True, "l")
    line(43, 92, 917, 92, navy, 1.8)
    label("Subtitle", data["subtitle"], 52, 96, 850, 26, 16, "005493", True, "l")
    if len(data["panels"]) != 2:
        raise ValueError("Two panels required")
    for index, panel in enumerate(data["panels"]):
        rows = [g["values"][index] for g in groups]
        positions = layout(rows, split)
        n = len(rows[0])
        if n != 2 - index or len(panel["labels"]) != n:
            raise ValueError("Paired periods above and single reference series below")
        top, base, plot = [(148, 318, 141), (429, 611, 154)][index]
        label("Panel", panel["title"], 44, top - 25, 872, 23, 14, navy, True)
        line(44, top, 916, top, navy, 1)
        if index:
            rp.shape(slide, "Scope", 49 * pt, 437 * pt, 157 * pt, 26 * pt, line=rp._ln("A00000", 1))
            label("Scope text", panel["labels"][0], 50, 437, 155, 26, 13, "A00000", True, italic=True)
        else:
            for j, text in enumerate(panel["labels"]):
                x = 328 + j * 154
                rp.shape(slide, "Series", x * pt, 379 * pt, 9 * pt, 9 * pt, fill=palette[j])
                label("Period", text, x + 16, 373, 136, 21, 11, ink, True, "l")
        line(56, base, 904, base, "313131", 1)
        for group, geo, row in zip(groups, positions, rows, strict=True):
            center = 56 + geo["center"] * 848
            span = 848 / len(groups)
            if geo["divider"]:
                x = center + span / 2
                line(x, top + 8, x, base + 45, "343434", 1.25)
            for j, ((x, fraction), v) in enumerate(zip(geo["bars"], row, strict=True)):
                mid, w = 56 + x * 848, geo["width"] * 848 - 1.5
                y = base - fraction * plot
                if index and mid - w / 2 < 206 and y - 21 < 464:
                    raise ValueError("Reference caption needs clearance")
                if fraction:
                    rp.shape(
                        slide,
                        "Multiple",
                        (mid - w / 2) * pt,
                        y * pt,
                        w * pt,
                        (base - y) * pt,
                        fill=palette[j],
                    )
                label("Value", format(v, panel["format"]) + "x", mid - w / 2, y - 20, w, 18, 11, ink, True)
            caption = group["cases"][index]
            rail = 34 if caption else 48
            _company(
                slide,
                pictures,
                marks,
                group,
                center - span / 2 + 4,
                base + 6,
                span - 8,
                rail,
                max_height=23 if caption else 38,
            )
            if caption:
                label("Case", caption, center - span / 2 + 2, base + 37, span - 4, 18, 11.5)
    line(44, 680, 916, 680, navy, 1.8)
    label("Source", data["source"], 52, 686, 850, 17, 9.5, ink, False, "l")
    label("Note", data["note"], 52, 705, 850, 29, 9.5, ink, False, "l")
    rp.write_package([rp.slide_xml(slide)], {"company": data["company"]}, h, output, [pictures])


def rails(peers, cases):
    """Reserve the union of subject slots before placing either row."""
    if not 3 <= len(peers) <= 8 or len(cases) != 2 or any(not 1 <= len(row) <= 2 for row in cases):
        raise ValueError("Expected peers and one or two subject cases per period")
    if any(type(v) not in (int, float) or not isfinite(v) or v < 0 for row in cases for v in row):
        raise ValueError("Check subject case")
    count = len(peers) + max(map(len, cases))
    # Reserve one full slot between the peer universe and the subject.
    return [[(i + 0.5 + (i >= len(peers))) / (count + 1) for i in range(count)] for _ in cases]


def performance(data, marks, output):
    from statistics import median

    from firm_memory.landscape import _label

    slide, pictures = rp._Slide(), []
    pt = rp.PT
    navy, dark, grey = "003D58", "121A22", "44454A"
    peers = data["peers"]
    rows = data["periods"]
    positions = rails(peers, [[v["value"] for v in row["cases"]] for row in rows])
    if any(len(p["values"]) != 2 for p in peers):
        raise ValueError("Both periods must be present per peer")

    def line(x, y, X, c, wt):
        rp.line(slide, "Rule", x * pt, y * pt, X * pt, y * pt, c, wt)

    def label(t, x, y, w, h, sz, c=dark, b=False, a="ctr", name="Caption"):
        _label(slide, name, t, x, y, w, h, sz, sz - 1, c, a, b)

    label(data["title"], 36, 24, 890, 40, 22, navy, True, "l", "Title")
    for i, row in enumerate(rows):
        vals = [p["values"][i] for p in peers]
        items = peers + row["cases"]
        values = vals + [p["value"] for p in row["cases"]]
        if any(type(v) not in (int, float) or not isfinite(v) or v < 0 for v in vals) or max(values) <= 0:
            raise ValueError("Invalid peer series")
        scale = (85 if i == 0 else 80) / max(values)
        if f"{median(vals):.1f}%" != row["median"]:
            raise ValueError("Check the peer set or the median")
        top = 125 + 178 * i
        base = top + 151
        slot = 876 / (len(positions[i]) + 1)
        end = 48 + slot * len(peers)
        start = end + slot
        label(row["title"], 36, top, 888, 20, 13, navy, True, "l")
        line(36, top + 21, 924, navy, 1)
        label(data["peer_label"], 36, top + 22, 270, 17, 10, dark, True, "l")
        label("Median: " + row["median"], end - 150, top + 22, 147, 17, 10, dark, True, "r")
        label(data["company"], start, top + 22, 924 - start, 17, 10, dark, True)
        line(36, top + 39, end, grey, 0.6)
        line(start, top + 39, 924, grey, 0.6)
        line(46, base, 928, "9FA8AC", 0.6)
        for j, (entry, v) in enumerate(zip(items, values, strict=True)):
            is_peer = j < len(peers)
            x = 48 + positions[i][j] * 876
            w = slot * 0.65
            y = base - scale * v
            name = entry["name"]
            if v:
                rp.shape(
                    slide,
                    "Bar: " + name,
                    (x - w / 2) * pt,
                    y * pt,
                    w * pt,
                    (base - y) * pt,
                    fill=navy if is_peer else grey,
                )
            label(f"{v:.1f}%", x - w / 2, y - 19, w, 18, 10, name="Value: " + name)
            if is_peer:
                marker = entry.get("marker", "")
                right = _company(
                    slide,
                    pictures,
                    marks,
                    entry,
                    x - slot * 0.46,
                    base + 2,
                    slot * 0.92 - (10 if marker else 0),
                    28,
                )
                if marker:
                    label(marker, right + 1, base + 2, 14, 11, 7.5)
            else:
                width = (924 - start) / max(len(r["cases"]) for r in rows)
                label(name, x - width / 2, base + 2, width, 28, 9.5)
    line(36, 489, 924, navy, 1.2)
    for j, t in enumerate(data["notes"]):
        label(t, 36, 492 + 11 * j, 888, 11, 8.0, dark, False, "l")
    rp.write_package([rp.slide_xml(slide)], {"company": data["company"]}, rp.H, output, [pictures])


if __name__ == "__main__":
    import sys

    source, marks, target = map(Path, sys.argv[1:])
    data = json.loads(source.read_text())
    with target.open("xb") as f:
        (performance if "peers" in data else draw)(data, marks, f)
