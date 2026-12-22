"""Build one editable step-chart slide from a rectangular, already-read range."""
import re
from datetime import date
from decimal import Context, Decimal, ROUND_CEILING, ROUND_FLOOR, localcontext

from . import render_pptx as rp
from .render_charts import _nice, _path, _seg

IN = rp.EMU_IN
COLORS = ("265BE2", "B47B00", "138353")


def _parse(rows):
    if len(rows) < 3 or len(rows[0]) not in (3, 4) or any(len(r) != len(rows[0]) for r in rows):
        raise ValueError("expected dates and two or three series with at least two observations")
    if any(not isinstance(v, str) or not v.strip() or re.search(r"[\x00-\x1f]", v) for r in rows for v in r):
        raise ValueError("expected nonblank, single-line strings")
    names = [v.strip() for v in rows[0][1:]]
    if rows[0][0].strip().lower() != "date" or len(set(n.casefold() for n in names)) != len(names):
        raise ValueError("expected Date and distinct series names")
    dates = [date.fromisoformat(row[0]) for row in rows[1:]]
    if any(d.isoformat() != r[0] for d, r in zip(dates, rows[1:])) or any(a >= b for a, b in zip(dates, dates[1:])):
        raise ValueError("expected strictly increasing YYYY-MM-DD dates")
    values = []
    for col in list(zip(*rows[1:]))[1:]:
        if any(not re.fullmatch(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[Ee][+-]?[0-9]{1,3})?", v) for v in col):
            raise ValueError("expected numeric series values")
        series = [Decimal(v) for v in col]
        # Avoid silently rounding endpoints or losing adjacent values in the scale.
        if any(len(v.as_tuple().digits) > 28 or abs(v.adjusted()) > 28 for v in series):
            raise ValueError("series exceeds display precision")
        values.append(series)
    return names, dates, values


def _format(v, units):
    if units == "fraction":
        v *= 100
    amount = format(abs(v), ",f")
    if "." in amount:
        amount = amount.rstrip("0").rstrip(".")
    return ("-" if v < 0 else "") + ("$" if units == "usd_m" else "") + amount + ("%" if units == "fraction" else "")


def render_series(rows, units, title, out, *, timing="effective"):
    """Write a fresh native-shape presentation. Only effective changes hold until the next date."""
    if timing not in ("effective", "snapshot"):
        raise ValueError("unsupported date role")
    if units not in ("fraction", "usd_m", "number"):
        raise ValueError("unsupported units")
    if not isinstance(title, str) or not title.strip() or re.search(r"[\x00-\x1f]", title):
        raise ValueError("expected a single-line title")
    names, dates, values = _parse(rows)
    # Isolate chart math from model rounding and traps. Accepted literals span powers -55 to +28.
    with rp._RENDER_LOCK, localcontext(Context(prec=90)):
        slide = _draw(rows, names, dates, values, units, title, timing)
        rp.write_package([rp.slide_xml(slide)], {}, rp.H, out)


def _fraction_table(s, margin, names, dates, values, xs, shown):
    # Center each date and its values at the corresponding calendar coordinate.
    centers = [xs[i] for i in shown]
    edges = [margin, centers[0] - 0.55 * IN]
    edges += [(a + b) / 2 for a, b in zip(centers, centers[1:])]
    edges += [centers[-1] + 0.55 * IN, rp.W - margin]
    widths = [b - a for a, b in zip(edges, edges[1:])]
    data = [["Series", *(dates[i].isoformat() for i in shown), "Net (bp)"]]
    for name, series in zip(names, values):
        change = (series[-1] - series[0]) * 10000
        net = ("+" if change > 0 else "") + _format(change, "number")
        data.append([name, *(_format(series[i], "fraction") for i in shown), net])

    rows = []
    for r, row in enumerate(data):
        cells = []
        for j, text in enumerate(row):
            offset = 0
            if 0 < j < len(row) - 1:
                offset = 2 * centers[j - 1] - edges[j] - edges[j + 1]
            bold = r == 0 or j in (0, len(row) - 1)
            color = COLORS[r - 1] if r and not j else "222D3D"
            if rp.text_w(text, 9, bold) > widths[j] - abs(offset) - 2 * rp.CELL_MX:
                raise ValueError("fraction table label too wide")
            para = rp._p([rp._run(text, 9, color, bold)], "ctr" if j else "l", 9,
                         marL=max(offset, 0), marR=max(-offset, 0))
            cells.append({"paras": [para], "fill": "EAF0FC" if not r else "FFFFFF",
                          "bottom": ("5676AD", 0.7) if not r else ("D6DCE7", 0.5)})
        rows.append({"h": 0.32 * IN, "cells": cells})
    rp.table(s, "Displayed observations", margin, 5.62 * IN, widths, rows)


def _draw(rows, names, dates, values, units, title, timing):
    s = rp._Slide()
    margin = 0.65 * IN
    width = rp.W - 2 * margin
    pt, lines = rp.fit(title, width, 32 * rp.PT, 23, 16, True)
    rp.text(s, "Title", margin, 0.42 * IN, width, 32 * rp.PT, lines, pt, "111111", True, title=True)
    rp.line(s, "Title rule", margin, 0.94 * IN, rp.W - margin, 0.94 * IN, "3366FF", 0.85)
    if units == "usd_m":
        rp.text(s, "Units", margin, 1.04 * IN, width, 0.24 * IN, ["$ in millions"], 11, "414141")

    fraction = units == "fraction"
    if fraction:
        # Drop binary storage noise beyond Excel's 15 significant digits.
        values = [[Decimal(f"{v:.15g}") for v in series] for series in values]
    lo, hi = min(map(min, values)), max(map(max, values))
    span = hi - lo or max(abs(hi) / 10, Decimal(1))
    step = Decimal(f"{_nice(float(span)):.6g}")
    low = (lo / step).to_integral_value(rounding=ROUND_FLOOR) * step
    high = (hi / step).to_integral_value(rounding=ROUND_CEILING) * step
    if low == high:
        low, high = low - step, high + step
    if low >= high:
        raise ValueError("series exceeds axis precision")
    ticks = [low + i * step for i in range(int((high - low) / step) + 1)]
    top, bottom = 1.5 * IN, (5.15 if fraction else 6.30) * IN

    def y(v):
        return top + float((high - v) / (high - low)) * (bottom - top)

    labels = []
    for row, j in ((rows[1], 0), (rows[-1], -1)):
        labels.append([name + "  " + (row[i + 1] if units == "number" else _format(values[i][j], units))
                       for i, name in enumerate(names)])
    label_pt = 10.5 if fraction else 12
    label_w = max(rp.text_w(t, label_pt, True) for side in labels for t in side) + 0.04 * IN
    tick_w = max(rp.text_w(_format(t, units), 10) for t in ticks) + 0.08 * IN
    left = margin + tick_w + label_w + 0.55 * IN
    right = rp.W - margin - label_w - 0.35 * IN
    if fraction:
        right = min(right, rp.W - margin - 1.55 * IN)
    if right - left < 4 * IN:
        raise ValueError("endpoint labels leave too little plot width")
    for tick in ticks:
        rp.text(s, "Tick", margin, y(tick) - 0.1 * IN, tick_w, 0.2 * IN, [_format(tick, units)], 10, "555555", algn="r")
        rp.line(s, "Grid", left, y(tick), right, y(tick), "D6DCE7", 0.5)
    xs = [left + (d - dates[0]).days / (dates[-1] - dates[0]).days * (right - left) for d in dates]
    shown = []
    for i, x in enumerate(xs):
        if i and i != len(xs) - 1 and min(x - xs[shown[-1]], right - x) < 1.1 * IN:
            continue
        shown.append(i)
    if timing == "snapshot" and len(shown) != len(xs):
        raise ValueError("snapshot dates too dense to label")
    if fraction:
        _fraction_table(s, margin, names, dates, values, xs, shown)
    else:
        for i in shown:
            x = xs[i]
            rp.text(s, "Date", x - 0.55 * IN, bottom + 0.23 * IN, 1.1 * IN, 0.24 * IN, [dates[i].isoformat()], 10, algn="ctr")

    if timing == "effective":
        _steps(s, names, values, xs, y, fraction, margin, width)
    else:
        for i in range(1, len(xs) - 1):
            levels = [series[i] for series in values]
            for level in sorted(set(levels)):
                color = COLORS[levels.index(level)] if levels.count(level) == 1 else "313A45"
                size = 0.11 * IN
                rp.shape(s, "Observation", xs[i] - size/2, y(level) - size/2, size, size,
                         fill=color, prst="ellipse")
        note = "Points show observed estimates only."
        if any(len(set(row)) < len(row) for row in list(zip(*values))[1:-1]):
            note += " Dark points indicate equal estimates."
        rp.text(s, "Timing note", margin, 7.04 * IN, width, 0.25 * IN, [note], 10, "313A45")
    for side, (x, j, direction) in enumerate(((left, 0, -1), (right, -1, 1))):
        # Ordered leaders keep endpoint identities visible even on tied observations.
        previous = top - 0.45 * IN
        order = sorted(range(len(names)), key=lambda i: y(values[i][j]))
        for k, i in enumerate(order):
            cy = y(values[i][j])
            limit = bottom + 0.14 * IN - (len(names) - 1 - k) * 0.30 * IN
            center = min(limit, max(cy, previous + 0.30 * IN))
            previous = center
            _seg(s, "Leader", x, cy, x + direction * 0.28 * IN, center, COLORS[i], 0.9)
            rp.shape(s, "Endpoint", x - 0.055 * IN, cy - 0.055 * IN, 0.11 * IN, 0.11 * IN,
                     fill="FFFFFF", line=rp._ln(COLORS[i], 1.2), prst="diamond")
            tx = x + direction * 0.35 * IN - (label_w if not side else 0)
            rp.text(s, "Endpoint: " + names[i], tx, center - 0.12 * IN, label_w, 0.24 * IN,
                    [labels[side][i]], label_pt, COLORS[i], True, algn="l" if side else "r")
    return s



def _steps(s, names, values, xs, y, fraction, margin, width):
    for name, series, color in zip(names, values, COLORS):
        pts = [(xs[0], y(series[0]))]
        for x, v in zip(xs[1:], series[1:]):
            pts.extend([(x, pts[-1][1]), (x, y(v))])
        _path(s, "Series: " + name, pts, color, 1.65 if fraction else 2)
    # A later path otherwise paints over earlier estimates at the same level.
    overlaps = set()
    for i, levels in enumerate(zip(*values)):
        if i == len(xs) - 1:
            break
        for level in set(levels):
            tied = tuple(name for name, v in zip(names, levels) if v == level)
            if len(tied) > 1:
                overlaps.add(tied)
                rp.line(s, "Shared interval", xs[i], y(level), xs[i + 1], y(level), "313A45", 2.25)
    if overlaps:
        subject = "series"
        if len(overlaps) == 1:
            tied = next(iter(overlaps))
            subject = "all three series" if len(tied) == 3 else " and ".join(tied)
        note = f"Dark segments show where {subject} overlap."
        if rp.text_w(note, 10, False) > width:
            note = "Dark segments show where series overlap."
        rp.text(s, "Overlap note", margin, 7.04 * IN, width, 0.25 * IN, [note], 10, "313A45")
