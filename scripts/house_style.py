"""House styles: the four renderer-ceiling oracle specs (spec v2) rendered in their own bank's measured profile,
plus the Morgan Stanley football field in the J.P. Morgan profile, measured against the real pages
(docs/research/2026-12-22-house-styles.md). No model calls.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/house_style.py [OUTDIR] [--corpus DIR]
"""
import json
import sys
from pathlib import Path

import renderer_ceiling as rc
from firm_memory import render_pptx as rp
from firm_memory.fidelity import heading, heading_match, measure
from _workspace import WORKSPACE

RUNS = {  # key -> (oracle, profile)
    "MS9": ("MS9", "morgan-stanley"),
    "GS6": ("GS6", "goldman-sachs"),
    "MS19": ("MS19", "morgan-stanley"),
    "CITI14": ("CITI14", "citi"),
    "MS9-in-JPM": ("MS9", "jp-morgan"),
}


def run(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    for key, (oracle, style) in RUNS.items():
        tid, sl = rc.v2(oracle)
        real = rc.page_path(tid)
        size = rc.size_of(real)
        spec = {"spec": 2, "deck": rc.DECK, "slides": [sl]}
        row = {"real": {**measure(real), "heading": heading(real)}}
        for name, style_ in (("navy", None), (style, style)):
            pptx = out / f"{key}-{name}.pptx"
            try:
                rp.render(spec, pptx, size, style=style_)
                png = rp.to_png(pptx, out, width=size[0])[0]
                row[name] = {"png": str(png), **measure(png), "heading": heading(png), **heading_match(real, png)}
            except ValueError as e:
                row[name] = {"error": str(e)}
        res[key] = row
    return res


def _fmt(m):
    if "error" in m:
        return "fails: " + m["error"][:70]
    s = f"dark {m['dark']:.3f} gap {m['gap']:.2f} ink {m['ink']:.3f}"
    hd = m["heading"]
    if hd["color"]:
        s += f" | title top {hd['top']:.3f} h {hd['height']:.3f} #{'%02X%02X%02X' % hd['color']}"
    if m.get("height_ratio") is not None:
        s += f" | h-ratio {m['height_ratio']:.2f} dtop {m['top_diff']:+.3f} colour-dist {m['color_dist']:.3f}"
    return s


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--corpus" in args:
        i = args.index("--corpus")
        rc.CORPUS = Path(args[i + 1])
        del args[i:i + 2]
    out = Path(args[0] if args else str(WORKSPACE) + "/firm-memory-house-style")
    table = run(out)
    (out / "metrics.json").write_text(json.dumps(table, indent=1))
    for key, cols in table.items():
        print(key)
        for name, m in cols.items():
            print(f"  {name:15} {_fmt(m)}")
