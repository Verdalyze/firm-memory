"""Research layout. Four signed comparisons with panel-local, keyed order."""

import json
from math import isfinite
from pathlib import Path

from firm_memory import render_pptx as rp
from firm_memory.landscape import _company, _label


def group_bars(order, values):
    ids = [key for group in order for key in group]
    if (
        len(order) != 3
        or any(not group for group in order)
        or len(ids) != len(set(ids))
        or set(ids) != set(values)
        or len(ids) > 7
    ):
        raise ValueError("Expected three populated groups covering exactly the specified peers")
    if any(type(v) not in (int, float) or not isfinite(v) for v in values.values()):
        raise ValueError("Invalid peer data")
    span = max(max(values.values()), 0) - min(min(values.values()), 0)
    if not span:
        raise ValueError("No variation from zero")
    count = len(ids) + len(order) - 1
    bars = []
    pos = 0
    for i, group in enumerate(order):
        for key in group:
            bars.append((key, values[key], (pos + 0.5) / count, i))
            pos += 1
        pos += 1
    return bars


def scales(panels):
    """Only explicitly linked metrics share a zero baseline and units per point."""
    domains = {}
    keys = []
    for i, panel in enumerate(panels):
        key = panel.get("scale") or ("local", i)
        keys.append(key)
        low, high = domains.get(key, (0, 0))
        values = list(panel["values"].values())
        if not values or any(type(v) not in (int, float) or not isfinite(v) for v in values):
            raise ValueError("Invalid scale input")
        domains[key] = min(low, min(values)), max(high, max(values))
    return [domains[key] for key in keys]


def render(data, assets, output):
    pt = rp.PT
    slide, pictures = rp._Slide(round(rp.W * 649 / 844)), []
    ink, white = "1D2847", "FFFFFF"
    colors = ["4FA78F", "5A82AB", "757A87"]

    def text(t, x, y, w, h, size, c=ink, al="l", bold=False, role="Text"):
        _label(slide, role, t, x, y, w, h, size, size - 1, c, al, bold)

    def band(t, x, y, w, h, c, size, al="ctr"):
        rp.shape(slide, "Heading band", x * pt, y * pt, w * pt, h * pt, fill=c)
        text(t, x + 5, y + 1, w - 10, h - 2, size, white, al, True)

    text(data["section"], 49, 16, 770, 27, 22, "697485", bold=True)
    text(data["title"], 49, 43, 770, 33, 25, bold=True, role="Title")
    if data.get("status"):
        text(data["status"], 800, 8, 120, 54, 9, "8A4954", "r", True)
    if len(data["panels"]) != 4 or len(data["groups"]) != 3:
        raise ValueError("Expected four exhibits with the same group definitions")
    domains = scales(data["panels"])
    heights = {}
    for panel in data["panels"]:
        if panel.get("scale"):
            label = panel["scale"]
            height = panel.get("height", 131)
            if heights.setdefault(label, height) != height:
                raise ValueError("Linked scales require equal chart heights")
    for index, panel in enumerate(data["panels"]):
        x = 43 + (index % 2) * 452
        y = 132 + (index // 2) * 280
        bars = group_bars(panel["order"], panel["values"])
        if set(panel["values"]) != set(data["companies"]):
            raise ValueError("A company disappeared between panels")
        w = 423
        slot = w / (len(bars) + 2)
        band(panel["title"], x, y, w, 29, ink, 14, "l")
        for group, title in enumerate(data["groups"]):
            centers = [x + w * b[2] for b in bars if b[-1] == group]
            padding = slot * (0.5 if group != 1 else 1)
            band(
                title,
                min(centers) - padding,
                y + 35,
                max(centers) - min(centers) + 2 * padding,
                23,
                colors[group],
                10,
            )
        # Keep the logo row below the entire signed plot.
        low, high = domains[index]
        plot = panel.get("height", 131)
        if not 78 <= plot <= 131:
            raise ValueError("Plot height outside the supported range")
        bottom = y + (223 if index < 2 or low < 0 else 238)
        baseline = bottom + low * plot / (high - low)
        rp.line(slide, "Zero", x * pt, baseline * pt, (x + w) * pt, baseline * pt, "454956", 0.7)
        for key, v, center, group in bars:
            mid = x + center * w
            frac = v / (high - low)
            edge = baseline - frac * plot
            if v:
                rp.shape(
                    slide,
                    "Bar: " + key,
                    (mid - slot * 0.34) * pt,
                    min(edge, baseline) * pt,
                    slot * 0.68 * pt,
                    abs(edge - baseline) * pt,
                    fill=colors[group],
                )
            lab = f"({abs(v):.1f}%)" if v < 0 else f"{v:.1f}%"
            text(
                lab,
                mid - slot * 0.5,
                edge + 1 if v < 0 else edge - 19,
                slot,
                18,
                10.5,
                ink,
                "ctr",
                True,
                "Value: " + key,
            )
            entry = data["companies"][key]
            if entry.get("asset_id"):
                _company(
                    slide,
                    pictures,
                    assets,
                    entry,
                    mid - slot / 2,
                    y + (239 if low < 0 else 230 if index < 2 else 243),
                    slot,
                    24,
                )
    rp.line(slide, "Source rule", 44 * pt, 690 * pt, 917 * pt, 690 * pt, ink, 0.8)
    text(data["source"], 44, 693, 872, 36, 10)
    rp.write_package([rp.slide_xml(slide)], {"company": data["title"]}, slide.h, output, [pictures])


if __name__ == "__main__":
    import sys

    source, assets, output = map(Path, sys.argv[1:])
    with output.open("xb") as f:
        render(json.loads(source.read_text()), assets, f)
