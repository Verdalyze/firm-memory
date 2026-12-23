"""Wave 3 L: house.variants(fit=True) on 12 fresh non-R tasks plus wave 2 G's 3 failed ones, k=3
(docs/research/2026-12-23-wave3-l-fit.md). References and scoring exactly as wave 2 G (scripts/wave2_g_pipeline.py).

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
      uv run python scripts/wave3_l_fit.py run [KEY ...]   # a valid spec on disk is reused, never asked for again
    ... wave3_l_fit.py baseline     # no calls: the fit checks applied to wave 2 G's final specs
    ... wave3_l_fit.py blind        # all survivors as v###.png, key outside the folder
"""
import json
import random
import shutil
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import wave2_g_pipeline as g
from firm_memory import fit as ft
from firm_memory import house, llm
from firm_memory import spec as sm
from firm_memory.fidelity import measure
from _workspace import WORKSPACE

OUT = Path(str(WORKSPACE) + "/firm-memory-wave3-l")
MODEL, BUDGET, K, SEED = "claude-sonnet-5-5", 45, 3, 20261224
L = "0001104659-26-134396-tm2630555d2_ex16-"
TASKS = {
    "LE-FF": L + "cxxvii12", "LE-PREC": L + "cxxvii14", "CV-COMPS": L + "cxxviimg008", "MO-COMPS": L + "cxxvimg029",
    "GC-COMPS": "0001140361-25-037401-ny20055980x2_ex-ciiislide13",
    "GC-PREC": "0001140361-25-037401-ny20055980x2_ex-ciiislide15",
    "GC-FF": "0001140361-25-037401-ny20055980x2_ex-ciiislide7",
    "EV-PREM": "0001140361-25-040576-ny20057455x1_exc10img35",
    "MQ-SUM": "0001193125-25-310152-g63318page104", "MQ-PREC": "0001193125-25-310152-g63318page107",
    "KR-PREC2": "0001213900-25-115118-exc-2_019", "KR-COMPS2": "0001213900-25-115118-exc-2_020",
    "KR-SUM": "0001213900-25-102147-ex99c1_012",  # added after the GuideCap filing gave fewer than 3 reference pages
    # wave 2 G's three tasks with no survivor, re-run
    "KR-PREC": g.TASKS["KR-PREC"], "EV-COMPS": g.TASKS["EV-COMPS"], "CV-PREC": g.TASKS["CV-PREC"],
}
RERUN = {"KR-PREC", "EV-COMPS", "CV-PREC"}
_lock, _calls = threading.Lock(), [0]
REPROBE = "--reprobe" in sys.argv


def ask(prompt):
    with _lock:
        if _calls[0] >= BUDGET:
            raise RuntimeError("call budget spent")
        _calls[0] += 1
        (OUT / "calls.txt").write_text(str(_calls[0]))
    return llm.ask(prompt, cwd=OUT, model=MODEL, tools="", timeout=900)


def task_of(key):
    return json.loads((g.CORPUS / "bench/tasks" / f"{TASKS[key]}.json").read_text())


def kind(p):
    """The class of one probe or check problem."""
    p = p.lower()
    for k, words in (("names", ("do not name",)), ("role", ("role:",)), ("date", ("date:",)), ("thin", ("thin page",)),
                     ("over", ("characters;", "rows; a full", "columns; a full", "half-width lines", "bar and strip rows",
                               "wrap to about")),
                     ("fit", ("does not fit", "renderer cannot draw")),
                     ("layout", ("trial layout", "your arrangement"))):
        if any(w in p for w in words):
            return k
    return "check"


def run(key):
    t = task_of(key)
    out = OUT / key
    refs, score_refs = g.references(t)
    assert len(refs) >= 3, (key, refs)
    floor, scale = g.floor_and_scale(t["bank"])
    proxy = (g.CORPUS / "edgar" / t["accession"] / "proxy.txt").read_text()
    old = out / "result.json"
    prev = json.loads(old.read_text()) if old.exists() else {}
    # a valid spec is reused; with --reprobe an invalid one is re-checked by the current probe, with no call
    reuse = json.loads((out / "spec.json").read_text()) if prev.get("valid") or (prev and REPROBE) else None
    asked = []
    res = house.variants(t, refs, K, lambda p: asked.append(1) or ask(p), out=out, pack=g.PACK, proxy_text=proxy,
                         floor=floor, scale=scale, score_refs=score_refs, forbid=g.FORBID, spec=reuse, fit=True)
    real = g.CORPUS / t["slide"]
    shutil.copy(real, out / "real.jpg")
    rm = measure(real)
    facts = sm.v2_facts(t, proxy)
    attempts = (prev.get("attempts") or []) + ([res["problems"]] if REPROBE and not prev.get("valid") else []) \
        if reuse else res["attempts"]
    row = {"key": key, "bank": t["bank"], "slide_type": t["slide_type"], "target": t["slide"], "refs": refs,
           "calls": len(asked) + prev.get("calls", 0) * bool(reuse), "valid": not res["problems"],
           "attempts": attempts, "attempt_kinds": [sorted({kind(p) for p in a}) for a in attempts],
           "reprobed": bool(reuse) and not prev.get("valid") or prev.get("reprobed", False),
           "problems": res["problems"][:10], "pool": res["pool"], "rejected": res["rejected"],
           "budget": ft.budget(res["profile"], house.size_of(refs[0])),
           "render_errors": res.get("render_errors", []), "template": res.get("template"),
           "real": {"gap": rm["gap"], "dark": rm["dark"],
                    "numbers": len(sm.numbers_in(g.page_meta(real).get("text") or ""))},
           "roles": (sm.role_warnings(res["spec"], facts) + ft.date_warnings(res["spec"], facts)) if res["spec"] else [],
           "variants": [{k: (str(v) if isinstance(v, Path) else v) for k, v in x.items() if k != "slide"}
                        for x in res["variants"]]}
    (out / "result.json").write_text(json.dumps(row, indent=1))
    (out / "profile.json").write_text(json.dumps(res["profile"], indent=1))
    print(key, json.dumps({k: row[k] for k in ("calls", "valid", "attempt_kinds", "pool", "rejected")}),
          [(v["family"], v.get("style_pct"), round(v.get("gap", 0), 3), v["numbers"]) for v in row["variants"]],
          flush=True)


def baseline():
    """No calls: wave 2 G's final specs through the same fit checks, in G's own auto profiles."""
    rows = {}
    for d in sorted(p for p in g.OUT.iterdir() if (p / "spec.json").exists() and (p / "profile.json").exists()):
        spec, prof = json.loads((d / "spec.json").read_text()), json.loads((d / "profile.json").read_text())
        if not spec.get("slides"):
            continue
        t = g.task_of(d.name)
        facts = sm.v2_facts(t, (g.CORPUS / "edgar" / t["accession"] / "proxy.txt").read_text())
        size = house.size_of(d / "real.jpg")
        b = ft.budget(prof, size)
        sl = spec["slides"][0]
        tidy = ft.tidy(sl, prof, b)
        rows[d.name] = {"over": ft.over(sl, b), "thin": ft.thin(sl, t["slide_type"]),
                        "roles": sm.role_warnings(spec, facts) + ft.date_warnings(spec, facts),
                        "source_footnotes": sum(f.lower().lstrip().startswith("source") for f in sl.get("footnotes") or []),
                        "hidden_subtitle": bool((sl.get("subtitle") or "").strip()) and not prof.get("subtitle"),
                        "tidy_moved_subtitle": bool((sl.get("subtitle") or "").strip()) and not tidy["subtitle"],
                        "budget": {k: b[k] for k in ("rows", "fill_rows", "columns", "title_chars", "subtitle_chars", "notes_chars")}}
        print(d.name, json.dumps(rows[d.name])[:600])
    (OUT / "baseline-g.json").write_text(json.dumps(rows, indent=1))


def summary():
    """One line per task and the pooled measures for the write-up."""
    rows = [json.loads((OUT / k / "result.json").read_text()) for k in TASKS if (OUT / k / "result.json").exists()]
    surv = sum(len(r["variants"]) for r in rows)
    print(f"tasks {len(rows)}, survivors {surv}/{K * len(rows)} = {surv / K / len(rows):.0%}, "
          f"zero-survivor tasks {sum(not r['variants'] for r in rows)}")
    for r in rows:
        r["attempt_kinds"] = [sorted({kind(p) for p in a}) for a in r["attempts"]]
        vs = r["variants"]
        print(f"{r['key']:9} {r['bank'][:12]:12} {r['slide_type'][:18]:18} calls {r['calls']} attempts "
              f"{r['attempt_kinds']} reprobed {r.get('reprobed', False)} valid {r['valid']} n={len(vs)} "
              f"style {[v.get('style_pct') for v in vs]} gap {[round(v.get('gap', 0), 3) for v in vs]} "
              f"nums {vs[0]['numbers'] if vs else None}/{r['real']['numbers']} real gap {r['real']['gap']:.3f} "
              f"roles {r['roles']}")


def blind():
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
    r_set = set((g.CORPUS / "bench/set-r.txt").read_text().split())
    r_acc = {"-".join(x.split("-")[:3]) for x in r_set}
    fresh = {k: v for k, v in TASKS.items() if k not in RERUN}
    used = g.SWARM_C | {v if isinstance(v, str) else v[0] for v in g.TASKS.values()}
    assert not r_set & set(TASKS.values()), "set-R task in the list"
    assert not r_acc & {task_of(k)["accession"] for k in TASKS}, "set-R filing in the list"
    assert not used & set(fresh.values()), "swarm-C or wave 2 G task among the fresh ones"
    _calls[0] = int((OUT / "calls.txt").read_text()) if (OUT / "calls.txt").exists() else 0
    if sys.argv[1] == "run":
        def safe(key):
            try:
                run(key)
            except Exception as e:  # one task's failure must not stop the batch
                print(key, "failed:", repr(e)[:300], file=sys.stderr, flush=True)
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(safe, [a for a in sys.argv[2:] if not a.startswith("--")] or TASKS))
        print("calls so far:", _calls[0])
    elif sys.argv[1] == "summary":
        summary()
    elif sys.argv[1] == "baseline":
        baseline()
    else:
        blind()
