"""AN protocol arm B: draw each chart in four variants with identical numbers, in the fictional house Kestrel Lane.
V0 plain, V1 every value labelled, V2a decision-linked event label(s), V2b one conditional explanation beside the chart.
Usage: FONTCONFIG_FILE=... python scripts/an_variants.py CHARTS_JSON OUT_DIR"""
import contextlib
import copy
import inspect
import json
import sys
from pathlib import Path

from firm_memory import render_charts as rc
from firm_memory import render_pptx as rp

DECK = {"company": "the Company", "firm": "Kestrel Lane Advisory", "date": "December 2026", "status": "Illustrative"}
VARIANTS = ("V0", "V1", "V2a", "V2b")


@contextlib.contextmanager
def obscuring_labels():
    """The renderer refuses a point label that would cover a line. For the pre-registered obscuring case only, rebuild
    _line with that check off and white knockout fills on the labels, so they sit on the other series."""
    src = inspect.getsource(rc._line)
    src = src.replace("hits = lambda bx, by, bw, bh: any(", "hits = lambda bx, by, bw, bh: False and any(")
    src = src.replace('[lab], pt, t["text"], algn="ctr")', '[lab], pt, t["text"], algn="ctr", fill=t["white"])')
    assert src.count("False and any(") == 1 and 'fill=t["white"])' in src
    saved, clash = rc._line, rc._clash
    ns = {}
    exec(compile(src, rc.__file__, "exec"), rc.__dict__, ns)
    rc._line, rc._clash = ns["_line"], (lambda boxes: None)
    try:
        yield
    finally:
        rc._line, rc._clash = saved, clash


def variant(chart, v):
    """The slide for one variant. Title, subtitle, x, series values, reference lines and source never change."""
    panel = copy.deepcopy(chart["panel"])
    panel["kind"] = "line"
    slide = {"layout": "tables", "title": chart["title"], "subtitle": chart["subtitle"], "panels": [panel],
             "footnotes": list(chart.get("footnotes", [])), "source": chart["source"]}
    if v == "V1":
        for sr in panel["series"]:
            sr["labels"] = True
    elif v == "V2a":
        panel["events"] = chart["events"]
    elif v == "V2b":
        slide["side"] = {"at": "right", "width": 0.28, "panels": [
            {"kind": "bullets", "divider": True, "rows": [{"cells": [chart["conditional"]]}]}]}
    return {"spec": 2, "deck": DECK, "slides": [slide]}


def main(charts_path, out):
    out.mkdir(parents=True, exist_ok=True)
    charts = json.loads(Path(charts_path).read_text())
    for ch in charts:
        for v in VARIANTS:
            spec = variant(ch, v)
            pptx = out / f"{ch['id']}-{v}.pptx"
            ctx = obscuring_labels() if v == "V1" and ch.get("obscure") else contextlib.nullcontext()
            with ctx:
                rp.render(spec, pptx)
            png = rp.to_png(pptx, out)[0]
            png.rename(out / f"{ch['id']}-{v}.png")
            print(ch["id"], v, "ok")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
