"""Wave 2, workstream J: learn to rank compose.py's strict-valid layout variants from blind pairwise judgments
(docs/research/2026-12-23-wave2-j-ranking.md, protocol docs/research/protocols/J-ranker.md).

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave2_j.py build OUT   # variants, PNGs, features
    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave2_j.py pairs OUT   # frozen pair list
    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave2_j.py judge OUT   # Opus calls (resumable)
    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave2_j.py fit OUT     # LOFO analysis
"""
import json
import random
import re
import shutil
import sys
import tempfile
from pathlib import Path

import renderer_ceiling as rc
import swarm_d
from firm_memory import compose as cp
from firm_memory import llm
from firm_memory import rank
from firm_memory import render_pptx as rp
from _workspace import WORKSPACE

ROOT = WORKSPACE
SWARM_C = ROOT / "firm-memory-swarm-c"
SOHO = [ROOT / f"firm-memory-deck-soho-native{s}/deck.spec.json" for s in ("", "-2", "-3")]
SHAPES = [(1056, 816), (1600, 900)]  # letter landscape and 16:9
STYLES = [None, "morgan-stanley", "goldman-sachs", "citi", "jp-morgan"]  # a set is one content in one frame
MODEL = "claude-opus-5-5"
BUDGET = 80
SEED = 20261223
# Filing family of each swarm C task prefix (siblings: v1/v2/samples of one task, and tasks on the same filing).
C_FAMILY = {"CV-DCF": "surgery", "MO-DCF": "surgery", "EV-PREC": "coolco", "GS-DCF": "5and2", "GS-FF": "bumble",
            "MS-FF": "bumble", "KR-COMPS": "lakeshore", "MQ-DCF": "golden"}
C_STYLE = {"GS": "goldman-sachs", "MS": "morgan-stanley"}
_BANKS = re.compile(r"Goldman,? Sachs(?: & Co\.)?(?: LLC)?|Goldman|Morgan Stanley(?: & Co\. LLC)?|Centerview(?: Partners)?"
                    r"(?: LLC)?|Evercore(?: Group L\.L\.C\.)?|Moelis(?: & Company LLC)?|Macquarie(?: Capital)?|Kroll"
                    r"|Citigroup(?: Global Markets Inc\.)?|\bCiti\b|J\.? ?P\.? ?Morgan|Lazard")


def scrub(o):
    """Every real bank's name in the content replaced, so no page names one."""
    if isinstance(o, str):
        return _BANKS.sub("the Advisor", o)
    if isinstance(o, list):
        return [scrub(v) for v in o]
    if isinstance(o, dict):
        return {k: scrub(v) for k, v in o.items()}
    return o


def _subset(slide, idx):
    sl = dict(slide, panels=[{k: v for k, v in slide["panels"][i].items() if k != "row"} for i in idx])
    return sl


def sets():
    """(set id, family, style, slide) for every content set."""
    for d, path in enumerate(SOHO, 1):
        for i, sl in enumerate(json.loads(path.read_text())["slides"], 1):
            yield f"SOHO{d}.{i}", "soho", "morgan-stanley", sl
    yield "MS9", "soho", "morgan-stanley", swarm_d.ms9()
    yield "MS19", "soho", "morgan-stanley", swarm_d.ms19()
    yield "MS18", "soho", "morgan-stanley", swarm_d.MS18
    yield "GS6", "selectmedical", "goldman-sachs", swarm_d.gs6()
    yield "GS5", "selectmedical", "goldman-sachs", swarm_d.GS5
    yield "CITI14", "ulysses", "citi", swarm_d.citi14()
    # Hand subsets of two dense pages (screened for strict yield; disclosed): bring in two more filing families.
    yield "CITI14.a", "ulysses", "citi", _subset(swarm_d.citi14(), [0, 1])  # DCF build + firm-value bridge
    yield "EV-PREC-v2.a", "coolco", None, _subset(json.loads((SWARM_C / "EV-PREC-v2.spec.json").read_text())
                                                  ["slides"][0], [0, 1])  # precedents + selection criteria
    for f in sorted(SWARM_C.glob("*.spec.json")):
        sid = f.name.removesuffix(".spec.json")
        task = "-".join(sid.split("-")[:2])
        yield sid, C_FAMILY[task], C_STYLE.get(task.split("-")[0]), json.loads(f.read_text())["slides"][0]


def build(out: Path, dry=False, respec=False):
    out.mkdir(parents=True, exist_ok=True)
    manifest = []
    for content, fam, _, slide in sets():
        slide = scrub(slide)
        for size, style in [(z, st) for st in STYLES for z in SHAPES]:
            sid = f"{content}@{size[0]}{'_' + style[:2] if style else ''}"
            res = cp.compose(slide, style=style, size=size, k=4)
            if len(res["picked"]) < 2:  # fallback: widen the score slack; still strict-valid only
                res = cp.compose(slide, style=style, size=size, k=4, slack=0.5)
            print(sid, fam, style, "pool", res["pool"], res["rejected"], "picked", len(res["picked"]), flush=True)
            if len(res["picked"]) < 2 or dry:
                continue
            for j, c in enumerate(res["picked"], 1):
                vid = f"{sid}-{j}"
                spec = {"spec": 2, "deck": rc.DECK, "slides": [c["slide"]]}
                (out / f"{vid}.spec.json").write_text(json.dumps(spec, indent=1))
                if respec:  # rewrite the specs only; compose is deterministic, so the variants are the same
                    continue
                pptx = out / f"{vid}.pptx"
                rp.render(spec, pptx, size, style=style)
                png = rp.to_png(pptx, out, width=size[0])[0]
                m = cp.measure(c["slide"], style, size)
                manifest.append({"vid": vid, "set": sid, "content": content, "family": fam, "style": style,
                                 "size": size, "family_layout": c["family"], "png": str(png), "hand": c["score"],
                                 "terms": {k: v for k, v in c["terms"].items()},
                                 "features": rank.features(m, c["slide"], c["terms"])})
    if respec:
        return
    (out / "variants.json").write_text(json.dumps(manifest, indent=1))
    by = {}
    for v in manifest:
        by.setdefault(v["family"], set()).add(v["set"])
    print(len(manifest), "variants;", sum(map(len, by.values())), "sets;", len(by), "families",
          {k: len(v) for k, v in by.items()})


def pairs(out: Path, repeats=10):
    """Frozen judging plan: one random pair per set, sides randomised; then `repeats` of those pairs again with
    sides swapped, interleaved at random."""
    rng = random.Random(SEED)
    vs = json.loads((out / "variants.json").read_text())
    by = {}
    for v in vs:
        by.setdefault(v["set"], []).append(v["vid"])
    rows = []
    for sid, ids in sorted(by.items()):
        a, b = rng.sample(ids, 2)
        rows.append({"id": len(rows), "left": a, "right": b, "repeat_of": None})
    for r in rng.sample(rows, repeats):
        rows.append({"id": len(rows), "left": r["right"], "right": r["left"], "repeat_of": r["id"]})
    order = list(range(len(rows)))
    rng.shuffle(order)
    (out / "pairs.json").write_text(json.dumps([rows[i] for i in order], indent=1))
    print(len(rows), "calls planned over", len(by), "sets")


PROMPT = """You are reviewing two alternative layouts of the same slide for an investment bank's board book. Both show \
exactly the same content; only the arrangement differs. Read the two images A.png and B.png in the current folder.

Question: which layout needs fewer edits before it would fit in a top-bank board book? Judge layout only (arrangement, \
use of space, alignment, balance, legibility), not the content or wording. If they are equally good or equally bad, \
answer tie.

Also say, for each, whether a senior banker would accept it as-is (no layout edits needed).

Reply with JSON only: {"choice": "A" | "B" | "tie", "reason": "<one sentence>", "accept_A": true|false, \
"accept_B": true|false}"""


def judge(out: Path):
    vs = {v["vid"]: v for v in json.loads((out / "variants.json").read_text())}
    plan = json.loads((out / "pairs.json").read_text())
    log = out / "judgments.jsonl"
    lines = [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []
    done = {j["id"] for j in lines if "choice" in j}  # an errored call is retried on the next run, budget allowing
    calls = len(lines)
    for p in plan:
        if p["id"] in done:
            continue
        if calls >= BUDGET:
            print("budget reached")
            break
        with tempfile.TemporaryDirectory() as td:
            shutil.copy(vs[p["left"]]["png"], Path(td) / "A.png")
            shutil.copy(vs[p["right"]]["png"], Path(td) / "B.png")
            calls += 1
            try:
                txt = llm.ask(PROMPT, Path(td), MODEL, timeout=400)
                ans = llm.extract_json(txt)
            except (llm.ModelCallError, ValueError) as e:
                ans = {"error": str(e)[:200]}
        rec = {**p, **ans}
        with log.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        print(calls, p["id"], p["left"], p["right"], ans.get("choice"), ans.get("reason", ans.get("error")), flush=True)


def fit(out: Path):
    vs = {v["vid"]: v for v in json.loads((out / "variants.json").read_text())}
    js = {}
    for l in (out / "judgments.jsonl").read_text().splitlines():
        j = json.loads(l)
        if j["id"] not in js or "choice" in j:  # a successful retry replaces the errored call
            js[j["id"]] = j
    js = list(js.values())
    for v in vs.values():  # recompute from the saved specs, so features added after the build are present
        sl = json.loads((out / f"{v['vid']}.spec.json").read_text())["slides"][0]
        m = cp.measure(sl, v["style"], tuple(v["size"]))
        f = rank.features(m, sl, cp.score(m, v["style"], 7.0, sl, **cp.STRICT)[1])
        assert all(abs(f[k] - v["features"][k]) < 1e-9 for k in rank.FEATURES), v["vid"]  # same variant as judged
        v["features"] = f
    report = {"primary": rank.analyse(vs, js), "secondary_readability": rank.analyse(vs, js, rank.FEATURES + rank.READ)}
    (out / "analysis.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    {"dry": lambda o: build(o, dry=True), "build": build, "respec": lambda o: build(o, respec=True), "pairs": pairs, "judge": judge, "fit": fit}[sys.argv[1]](Path(sys.argv[2]))
