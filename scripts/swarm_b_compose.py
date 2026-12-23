"""Swarm B: compose 3-4 diverse layouts for the four renderer-ceiling oracles and the Soho deck, in each bank's
house style, and render them to PNG (docs/research/2026-12-23-swarm-b-variability.md).

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/swarm_b_compose.py OUTDIR
"""
import json
import sys
from pathlib import Path

import renderer_ceiling as rc
from firm_memory import compose as cp
from firm_memory import render_pptx as rp
from _workspace import WORKSPACE

SOHO = Path(str(WORKSPACE) + "/firm-memory-deck-soho-native/deck.spec.json")
ORACLES = {"MS9": "morgan-stanley", "GS6": "goldman-sachs", "MS19": "morgan-stanley", "CITI14": "citi"}


def jobs():
    for key, style in ORACLES.items():
        tid, sl = rc.v2(key)
        yield key, sl, style, rc.size_of(rc.page_path(tid))
    for i, sl in enumerate(json.loads(SOHO.read_text())["slides"], 1):
        yield f"SOHO{i}", sl, "morgan-stanley", (1056, 816)


def main(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    summary = {}
    for key, sl, style, size in jobs():
        strict = cp.compose(sl, style=style, size=size, k=4)
        res = cp.compose(sl, style=style, size=size, k=4, limits=cp.RELAXED)  # rendered for the eye check
        rows = []
        for j, c in enumerate(res["picked"], 1):
            spec = {"spec": 2, "deck": rc.DECK, "slides": [c["slide"]]}
            pptx = out / f"{key}-{j}.pptx"
            rp.render(spec, pptx, size, style=style)
            png = rp.to_png(pptx, out, width=size[0])[0]
            (out / f"{key}-{j}.spec.json").write_text(json.dumps(spec, indent=1))
            m = cp.measure(c["slide"], style, size)
            verdict = cp.score(m, style, 7.0, c["slide"], **cp.STRICT)[1]
            rows.append({"png": str(png), "family": c["family"], "score": c["score"],
                         "strict": "pass" if isinstance(verdict, dict) else verdict,
                         "terms": {k: round(v, 3) for k, v in c["terms"].items() if isinstance(v, float)},
                         "lead": [round(v, 2) for v in c["desc"]["lead"]]})
        summary[key] = {"pool": res["pool"], "rejected": res["rejected"], "strict_pool": strict["pool"],
                        "strict_rejected": strict["rejected"], "strict_picked": len(strict["picked"]), "picked": rows}
        print(key, "relaxed pool", res["pool"], res["rejected"], "| strict pool", strict["pool"], strict["rejected"],
              "picked", len(strict["picked"]))
        for r in rows:
            print("  ", Path(r["png"]).name, r["family"], r["score"], r["strict"], r["lead"])
    (out / "summary.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
