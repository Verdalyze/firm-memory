"""Wave 2 G: house.variants end to end on 8 fresh non-R tasks, k=3 (docs/research/2026-12-23-wave2-g-pipeline.md).
Reference pages are other pages of the target's filing by the same bank, never the target and never a page of the
target's slide type (so no dated copy of the target page can leak in). Model calls through llm.ask, pinned, with a
hard cap; a checked spec on disk is reused, never asked for again.

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave2_g_pipeline.py run [KEY ...]
    env -u VIRTUAL_ENV PYTHONPATH=src:scripts uv run python scripts/wave2_g_pipeline.py blind
"""
import json
import random
import shutil
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import fidelity_validate as fv
from firm_memory import house, llm
from firm_memory import spec as sm
from firm_memory.fidelity import measure

CORPUS = Path(str(Path(__file__).resolve().parents[2]) + "/Firm_Memory_Verdalyze/corpus")
OUT = Path(str(Path(__file__).resolve().parents[2]) + "/firm-memory-wave2-g")
FIDELITY = Path(str(Path(__file__).resolve().parents[2]) + "/firm-memory-fidelity")
MODEL, BUDGET, K, SEED = "claude-sonnet-5-5", 30, 3, 20261223
PACK = (CORPUS / "packs/xbank-v3b.md").read_text()
EV = "0001140361-25-040576-ny20057455x1_exc10img27"  # Evercore's set-A task: its facts are Evercore's opinion section
TASKS = {  # key: set-A task id, or (facts task id, target page, slide type) for a page of the same bank and filing
    "LE-DCF": "0001104659-26-134396-tm2630555d2_ex16-cxxvii15",
    "EV-DCF": (EV, "edgar/0001140361-25-040576/ny20057455x1_exc8/ny20057455x1_exc10img31.jpg", "DCF"),
    "CV-FF": "0001104659-26-134396-tm2630555d2_ex16-cxxviimg006",
    "MO-FF": "0001104659-26-134396-tm2630555d2_ex16-cxxvimg007",
    "MQ-FF": "0001193125-25-310152-g63318page103",
    "KR-PREC": "0001213900-25-102147-ex99c1_022",
    "EV-COMPS": "0001140361-25-040576-ny20057455x1_exc10img29",
    "CV-PREC": "0001104659-26-134396-tm2630555d2_ex16-cxxviimg009",
}
SWARM_C = {"0001104659-25-125664-tm2534188d1_ex99-cvimg007", "0001104659-26-134396-tm2630555d2_ex16-cxxviimg010",
           "0001193125-25-310152-g63318page108", "0001104659-26-134396-tm2630555d2_ex16-cxxvimg023",
           "0001193125-26-495326-g123773g33q33", "0001193125-26-495326-g123773g34q34",
           "0001140361-25-040576-ny20057455x1_exc10img33", "0001213900-25-115118-exc-2_017"}
FORBID = ["Goldman", "Morgan Stanley", "J.P. Morgan", "JPMorgan", "Centerview", "Center View", "Moelis", "Leerink",
          "Evercore", "Kroll", "Duff & Phelps", "Macquarie", "Lazard", "Jefferies", "Houlihan", "Barclays", "BofA",
          "Guggenheim", "PJT", "Perella", "UBS", "RBC", "Piper", "Stifel", "William Blair", "CIBC", "GuideCap"]
_lock, _calls = threading.Lock(), [0]


def ask(prompt):
    with _lock:
        if _calls[0] >= BUDGET:
            raise RuntimeError("call budget spent")
        _calls[0] += 1
        (OUT / "calls.txt").write_text(str(_calls[0]))
    return llm.ask(prompt, cwd=OUT, model=MODEL, tools="", timeout=900)


def task_of(key):
    v = TASKS[key]
    if isinstance(v, str):
        return json.loads((CORPUS / "bench/tasks" / f"{v}.json").read_text())
    base = json.loads((CORPUS / "bench/tasks" / f"{v[0]}.json").read_text())
    return dict(base, id=None, slide=v[1], slide_type=v[2], rubric=[])


def page_meta(jpg):
    try:
        d = json.loads(Path(jpg).with_suffix(".json").read_text())
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def references(t, n=5):
    """Up to n pages of the same bank in the target's filing, the target's own book first; never the target and
    never a page of the target's slide type. Second list: every such page (up to 16) for scoring."""
    target = str(CORPUS / t["slide"])
    bank = fv.norm_bank(t["bank"])
    typ = t["slide_type"].strip().lower()
    same_type = lambda p: (page_meta(p).get("slide_type") or "").strip().lower() in (typ, "dcf" if "discounted" in typ else typ)
    pages = [p for p in fv.template_pages(CORPUS, t["accession"], bank, cap=400) if p != target and not same_type(p)]
    book = Path(target).parent
    own = [p for p in pages if Path(p).parent == book]
    pool = own if len(own) >= 3 else pages
    pick = pool[::max(1, len(pool) // n)][:n]
    return pick, pages[::max(1, len(pages) // 16)][:16]


def floor_and_scale(bank):
    P = fv.pool(CORPUS)
    F = json.loads((FIDELITY / "features.json").read_text())
    S = json.loads((FIDELITY / "validation.json").read_text())["scale"]
    return fv.floor_set(P, F, fv.norm_bank(bank)), S


def run(key):
    t = task_of(key)
    out = OUT / key
    refs, score_refs = references(t)
    assert len(refs) >= 3, (key, refs)
    floor, scale = floor_and_scale(t["bank"])
    proxy = (CORPUS / "edgar" / t["accession"] / "proxy.txt").read_text()
    old = out / "spec.json"
    reuse = json.loads(old.read_text()) if old.exists() and json.loads((out / "result.json").read_text())["valid"] else None
    asked = []
    res = house.variants(t, refs, K, lambda p: asked.append(1) or ask(p), out=out, pack=PACK, proxy_text=proxy,
                         floor=floor, scale=scale, score_refs=score_refs, forbid=FORBID, spec=reuse)
    real = CORPUS / t["slide"]
    shutil.copy(real, out / "real.jpg")
    rm = measure(real)
    row = {"key": key, "bank": t["bank"], "slide_type": t["slide_type"], "target": t["slide"], "refs": refs,
           "score_refs": len(score_refs), "calls": len(asked), "valid": not res["problems"],
           "problems": res["problems"][:10], "pool": res["pool"], "rejected": res["rejected"],
           "render_errors": res.get("render_errors", []), "template": res.get("template"),
           "real": {"gap": rm["gap"], "dark": rm["dark"],
                    "numbers": len(sm.numbers_in(page_meta(real).get("text") or ""))},
           "roles": sm.role_warnings(res["spec"], sm.v2_facts(t, proxy)) if res["spec"] else [],
           "variants": [{k: (str(v) if isinstance(v, Path) else v) for k, v in x.items() if k != "slide"}
                        for x in res["variants"]]}
    (out / "result.json").write_text(json.dumps(row, indent=1))
    (out / "profile.json").write_text(json.dumps(res["profile"], indent=1))
    print(key, json.dumps({k: row[k] for k in ("calls", "valid", "pool", "rejected", "real")}),
          [(v["family"], v.get("style_pct"), round(v.get("gap", 0), 3), v["numbers"]) for v in row["variants"]])


def blind():
    """All variant PNGs as v###.png in OUT/blind, in a random order (SEED); the key goes to OUT/blind-key.json."""
    pngs = sorted(OUT.glob("*/variant*.png"))
    rng = random.Random(SEED)
    ids = rng.sample(range(100, 1000), len(pngs))
    d = OUT / "blind"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir()
    key = {}
    for i, p in zip(ids, pngs):
        shutil.copy(p, d / f"v{i}.png")
        key[f"v{i}.png"] = f"{p.parent.name}/{p.name}"
    (OUT / "blind-key.json").write_text(json.dumps(dict(sorted(key.items())), indent=1))
    print(len(key), "images in", d)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    r_set = set((CORPUS / "bench/set-r.txt").read_text().split())
    r_acc = {"-".join(x.split("-")[:3]) for x in r_set}
    ids = [v if isinstance(v, str) else v[0] for v in TASKS.values()]
    assert not r_set & set(ids) and not SWARM_C & set(ids), "set-R or swarm-C task in the list"
    assert not r_acc & {task_of(k)["accession"] for k in TASKS}, "set-R filing in the list"
    _calls[0] = int((OUT / "calls.txt").read_text()) if (OUT / "calls.txt").exists() else 0
    if sys.argv[1] == "run":
        def safe(key):
            try:
                run(key)
            except Exception as e:  # one task's failure must not stop the batch
                print(key, "failed:", repr(e)[:300], file=sys.stderr)
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(safe, sys.argv[2:] or TASKS))
        print("calls so far:", _calls[0])
    else:
        blind()
