"""Swarm C: spec v1 vs opt-in spec v2 (projections + page anatomy) on set-A tasks, rendered and measured against the
real page (docs/research/2026-12-23-swarm-c-generation.md). Model calls only through llm.ask with the pinned id;
a spec already on disk is never asked for again, and a hard cap stops the run at BUDGET calls.

    env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/swarm_c_generate.py generate [--sample N]
    env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/swarm_c_generate.py measure
"""
import json
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from firm_memory import llm, render_pptx as rp
from firm_memory import spec as sm
from firm_memory.fidelity import measure

CORPUS = Path(str(Path(__file__).resolve().parents[2]) + "/Firm_Memory_Verdalyze/corpus")
OUT = Path(str(Path(__file__).resolve().parents[2]) + "/firm-memory-swarm-c")
MODEL, BUDGET = "claude-sonnet-5-5", 40
PACK = (CORPUS / "packs/xbank-v3b.md").read_text()
STYLES = {"Goldman Sachs": "goldman-sachs", "Morgan Stanley": "morgan-stanley", "Citi": "citi",
          "J.P. Morgan": "jp-morgan", "J.P.Morgan": "jp-morgan"}
TASKS = {  # set A only (checked against set-r.txt below)
    "GS-DCF": "0001104659-25-125664-tm2534188d1_ex99-cvimg007",
    "CV-DCF": "0001104659-26-134396-tm2630555d2_ex16-cxxviimg010",
    "MQ-DCF": "0001193125-25-310152-g63318page108",
    "MO-DCF": "0001104659-26-134396-tm2630555d2_ex16-cxxvimg023",
    "MS-FF": "0001193125-26-495326-g123773g33q33",
    "GS-FF": "0001193125-26-495326-g123773g34q34",
    "EV-PREC": "0001140361-25-040576-ny20057455x1_exc10img33",
    "KR-COMPS": "0001213900-25-115118-exc-2_017",
}
_lock, _calls = threading.Lock(), [0]


def ask(prompt):
    with _lock:
        if _calls[0] >= BUDGET:
            raise RuntimeError("call budget spent")
        _calls[0] += 1
        (OUT / "calls.txt").write_text(str(_calls[0]))
    return llm.ask(prompt, cwd=OUT, model=MODEL, tools="", timeout=900)


def task(tid):
    return json.loads((CORPUS / "bench/tasks" / f"{tid}.json").read_text())


def proxy_text(t):
    return (CORPUS / "edgar" / t["accession"] / "proxy.txt").read_text()


def size_of(img):
    out = __import__("subprocess").run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(img)],
                                       capture_output=True, text=True).stdout
    return tuple(int(x) for x in re.findall(r"\d+", out)[-2:])


def render_probe(t):
    """Trial render at the real page's shape in the bank's house style; its error is a problem for the repair."""
    def probe(spec):
        for opts in ({}, {"horizontal_bands": True}):
            try:
                rp.render(spec, OUT / "probe.pptx", size_of(CORPUS / t["slide"]), style=STYLES.get(t["bank"]), **opts)
                return []
            except (ValueError, KeyError, TypeError) as e:
                err = str(e)
        return [f"the renderer cannot draw this spec: {err[:200]}; shorten that text or remove content"]
    return probe


def generate(key, version, sample=1):
    name = f"{key}-v{version}" + (f"-s{sample}" if sample > 1 else "")
    path = OUT / f"{name}.spec.json"
    if path.exists():
        return
    t = task(TASKS[key])
    asked = []
    counted = lambda p: asked.append(1) or ask(p)
    spec, probs = sm.make_spec(t, PACK, counted, version=version,
                               proxy_text=proxy_text(t) if version == 2 else None,
                               probe=render_probe(t) if "--probe" in sys.argv else None)
    path.write_text(json.dumps(spec, indent=1))
    (OUT / f"{name}.check.json").write_text(json.dumps({"calls": len(asked), "problems": probs}, indent=1))


def _strings(spec):
    return list(sm._strings(spec.get("slides", [])))


def anatomy(spec):
    sl = (spec.get("slides") or [{}])[0]
    panels = sl.get("panels", []) if sl.get("layout") == "tables" else []
    years = lambda cols: sum(bool(re.search(r"20\d\d|Q[1-4]|Stub|Terminal", c or "")) for c in cols) >= 3
    return {"strip": bool(sl.get("strip")),
            "grids": sum(p.get("kind") == "grid" for p in panels),
            "spanners": sum(len(p.get("spanners") or []) for p in panels),
            "bullets": sum(p.get("kind") == "bullets" for p in panels),
            "build_rows": sum(len(p.get("rows", [])) for p in panels if p.get("kind") == "table"
                              and years(p.get("columns") or [])),
            "panels": len(panels)}


def measure_all():
    exp = sorted(OUT.glob("*.spec.json"))
    rows = {}
    for f in exp:
        name = f.name[:-10]
        key = name.split("-v")[0]
        t = task(TASKS[key])
        spec = json.loads(f.read_text())
        chk = json.loads((OUT / f"{name}.check.json").read_text())
        real = CORPUS / t["slide"]
        size = tuple(int(x) for x in re.findall(r"\d+", __import__("subprocess").run(
            ["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(real)], capture_output=True, text=True).stdout)[-2:])
        style = STYLES.get(t["bank"])
        facts = sm.v2_facts(t, proxy_text(t)) if "-v2" in name else t["facts"]
        r = {"calls": chk["calls"], "valid": not chk["problems"], "problems": chk["problems"][:8],
             "numbers": len([n for s in _strings(spec) for n in sm.numbers_in(s)]),
             "receipts": len(spec.get("receipts") or []), "style": style or "default",
             "recheck": len(sm.check(spec, facts)) if spec else None, **anatomy(spec)}
        r["roles"] = sm.role_warnings(spec, facts)
        for opts, tag in (({}, "ok"), ({"horizontal_bands": True}, "ok with horizontal_bands")):
            try:
                rp.render(spec, OUT / f"{name}.pptx", size, style=style, **opts)
                png = rp.to_png(OUT / f"{name}.pptx", OUT, width=size[0])[0]
                r.update({k: v for k, v in measure(png).items() if k in ("ink", "dark", "gap", "bands", "lower")},
                         render=tag)
                break
            except (ValueError, KeyError, TypeError) as e:
                r["render"] = f"fails: {e}"[:160]
        rows[name] = r
    for key, tid in TASKS.items():
        rows[f"{key}-real"] = {k: v for k, v in measure(CORPUS / task(tid)["slide"]).items()
                               if k in ("ink", "dark", "gap", "bands", "lower")}
    (OUT / "metrics.json").write_text(json.dumps(rows, indent=1))
    for k, r in sorted(rows.items()):
        print(k, json.dumps({a: b for a, b in r.items() if a != "problems"}))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    r_set = set((CORPUS / "bench/set-r.txt").read_text().split())
    assert not r_set & set(TASKS.values()), "set-R task in the list"
    _calls[0] = int((OUT / "calls.txt").read_text()) if (OUT / "calls.txt").exists() else 0
    if sys.argv[1] == "generate":
        sample = int(sys.argv[sys.argv.index("--sample") + 1]) if "--sample" in sys.argv else 1
        keys = sys.argv[sys.argv.index("--keys") + 1].split(",") if "--keys" in sys.argv else list(TASKS)
        versions = (2,) if sample > 1 else (1, 2)
        jobs = [(k, v) for k in keys for v in versions]
        with ThreadPoolExecutor(4) as ex:
            for fut in [ex.submit(generate, k, v, sample) for k, v in jobs]:
                try:
                    fut.result()
                except Exception as e:  # one failed call must not stop the batch
                    print("failed:", e, file=sys.stderr)
        print("calls so far:", _calls[0])
    else:
        measure_all()
