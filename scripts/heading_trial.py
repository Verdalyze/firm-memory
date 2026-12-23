"""Exploratory placement ablation on single-page v2 column exhibits. No default changes."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

from firm_memory import render_charts as charts
from firm_memory import render_pptx as ppt


def notes(s, slide):
    if slide["placement"] != "rail":
        return original_notes(s, slide)
    src, notes = ppt._source_notes(slide)
    width = ppt.CW * .21
    lines = []
    for item in [f"Source: {src}", *notes]:
        wrapped = ppt._wrap(item, ppt.NOTE_PT, width)
        if not wrapped:
            raise ValueError("note too wide")
        lines.extend(wrapped)
    h = len(lines) * ppt.NOTE_PT * ppt.LINE * ppt.PT
    y = .9 * s.h - h
    if y < .58 * s.h:
        raise ValueError("notes exceed rail")
    ppt.text(s, "Notes", ppt.MX, y, width, h, lines, ppt.NOTE_PT, ppt.THEME["grey_dark"])
    return .9 * s.h


def compose(s, slide, top, bottom, column_fallback=False, v2=True):
    panels = slide["panels"]
    mode = slide["placement"]
    x, width = ppt.MX, ppt.CW
    gap = 12 * ppt.PT
    size = ppt.TITLE_PT
    height = size * ppt.LINE * ppt.PT
    style = (ppt.STYLE or {}).get("title", {})
    bold = style.get("bold", True)
    y = top
    if mode == "local":
        ppt._panel_rows(s, panels, top, bottom)
        return
    if mode in ("left", "inset", "shared"):
        width *= .255
    if mode == "rail":
        width *= .21
    _, lines = ppt._title_fit(slide["title"], width, 7 * height, size, size, bold)
    h = height * len(lines)
    if mode in ("shared", "rail"):
        names = [series["name"] for series in panels[0]["series"]]
        if len(names) < 2 or any([s["name"] for s in p["series"]] != names for p in panels):
            raise ValueError("no repeated legend")
        key_y = top + h + 2 * gap
        palette = charts._palette()
        for i, name in enumerate(names):
            colour = palette[i % len(palette)]
            if ppt.text_w(name, 10) + .25 * ppt.EMU_IN > width:
                raise ValueError("legend exceeds rail")
            key_y += charts._legend(s, [(name, colour, "box")], x, key_y, width, 10)
        if key_y > (.58 * s.h if mode == "rail" else bottom):
            raise ValueError("rail too short")
        with ppt._area(x + width + gap, ppt.CW - width - gap), patch.object(charts, "_legend", lambda *a, **k: 0):
            ppt._panel_rows(s, panels, top, bottom)
    elif mode == "left":
        y = (top + bottom - h) / 2
        with ppt._area(x + width + gap, ppt.CW - width - gap):
            ppt._panel_rows(s, panels, top, bottom)
    elif mode == "inset":
        middle = (top + bottom) / 2
        y = (top + middle - gap - h) / 2
        if y < top:
            raise ValueError("title exceeds inset")
        first = [p for p in panels if p.get("row") == 1]
        if not first or len(first) == len(panels):
            first = panels[:1]
        with ppt._area(x + width + gap, ppt.CW - width - gap):
            ppt._panel_rows(s, first, top, middle - gap)
        ppt._panel_rows(s, [p for p in panels if all(p is not start for start in first)], middle + gap, bottom)
    else:
        if mode == "bottom":
            y = bottom - h
            bottom = y - gap
        else:
            top += h + gap
        ppt._panel_rows(s, panels, top, bottom)
    ppt.text(s, "Title", x, y, width, h, lines, size, style.get("color", ppt.THEME["primary"]),
             bold=bold, title=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("spec", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--style")
    args = cli.parse_args()
    spec = json.loads(args.spec.read_text())
    slide, = spec["slides"]
    if spec["spec"] != 2 or slide["layout"] != "tables" or any(
            p["kind"] != "columns" for p in slide["panels"]) or len(slide["panels"]) < 2:
        cli.error("requires a v2 page with multiple column exhibits")
    args.output.mkdir(parents=True, exist_ok=True)
    original_notes = ppt._notes
    with patch.object(ppt, "_notes", notes), patch.object(ppt, "_header", lambda s, sl: .055 * s.h), patch.object(ppt, "_tables", compose):
        for mode in ("top", "bottom", "left", "inset", "local", "shared", "rail"):
            slide["placement"] = mode
            for height in (900, 1200):
                name = f"{args.spec.stem}-{height}-{mode}"
                try:
                    ppt.render(spec, args.output / (name + ".pptx"), size=(1600, height), style=args.style)
                except ValueError as error:
                    print(name, error)
