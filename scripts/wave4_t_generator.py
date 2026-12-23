"""Wave 4 T: a stronger generator (Fable) or a Fable design critic, against Sonnet alone, on wave 3 L's harness
(docs/research/protocols/T-generator.md).

    env -u VIRTUAL_ENV PYTHONPATH=src:scripts FONTCONFIG_FILE=/opt/homebrew/etc/fonts/fonts.conf \
      uv run python scripts/wave4_t_generator.py gen a|b      # (a) Sonnet, (b) Fable generator, L's run()
    ... wave4_t_generator.py critic 1|2                         # (c) critic round 1, or round 2 repairs
    ... wave4_t_generator.py summary                            # measures, paired bootstrap, summary.json
    ... wave4_t_generator.py sheets                             # contact sheets real | a | b | c
"""
import json
import random
import shutil
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import wave2_g_pipeline as g
import wave3_l_fit as l
from firm_memory import fit as ft
from firm_memory import house, llm
from firm_memory import spec as sm
from firm_memory.fidelity import measure
from _workspace import WORKSPACE

OUT = Path(str(WORKSPACE) + "/firm-memory-wave4-t")
REPO = Path(__file__).resolve().parents[1]
SONNET, FABLE = "claude-sonnet-5-5", "claude-fable-5-2"
# Fable: 1 smoke call already spent, 12 for critic round 1, at most 27 for (b); round 2 gets what (b) leaves
CAPS = {SONNET: 40, FABLE: 40}
B_CAP, A_CAP = 27, 36
KEYS = ["LE-FF", "LE-PREC", "CV-COMPS", "MO-COMPS", "EV-PREM", "MQ-SUM", "MQ-PREC", "KR-PREC2", "KR-SUM", "KR-PREC",
        "EV-COMPS", "CV-PREC"]
SEED = 20261222
_lock, _local = threading.Lock(), threading.local()


def ledger():
    p = OUT / "calls.json"
    return json.loads(p.read_text()) if p.exists() else {"smoke": [{"model": FABLE, "calls": 1}], "calls": []}


def asker(model, arm, cap):
    """llm.ask with a hard per-model and per-arm cap; every call and its token usage go to calls.json."""
    def ask(prompt, cwd=None, tools=""):
        key = getattr(_local, "key", "?")
        with _lock:
            led = ledger()
            used = sum(c["model"] == model for c in led["calls"]) + (model == FABLE)
            mine = sum(c["arm"] == arm for c in led["calls"])
            if used >= CAPS[model] or mine >= cap:
                raise RuntimeError(f"call budget spent ({model} {used}, arm {arm} {mine})")
            led["calls"].append({"model": model, "arm": arm, "key": key, "pending": True})
            i = len(led["calls"]) - 1
            (OUT / "calls.json").write_text(json.dumps(led, indent=1))
        d = OUT / arm / key
        d.mkdir(parents=True, exist_ok=True)
        n = len(list(d.glob("prompt-*.txt"))) + 1
        (d / f"prompt-{n}.txt").write_text(prompt)
        usage = []
        try:
            reply = llm.ask(prompt, cwd=cwd or OUT, model=model, tools=tools, timeout=1200, usage=usage)
        finally:
            with _lock:
                led = ledger()
                led["calls"][i] = {"model": model, "arm": arm, "key": key, **(usage[0] if usage else {})}
                (OUT / "calls.json").write_text(json.dumps(led, indent=1))
        (d / f"reply-{n}.txt").write_text(reply)
        return reply
    return ask


def gen(arm):
    """(a) or (b): wave 3 L's run() into OUT/<arm>, with this arm's model and cap."""
    model, cap = {"a": (SONNET, A_CAP), "b": (FABLE, B_CAP)}[arm]
    l.OUT = OUT / arm
    l.OUT.mkdir(parents=True, exist_ok=True)
    l.ask = asker(model, arm, cap)

    def one(key):
        _local.key = key
        try:
            l.run(key)
        except Exception as e:  # one task's failure must not stop the batch
            print(key, "failed:", repr(e)[:300], file=sys.stderr, flush=True)
            (l.OUT / key).mkdir(exist_ok=True)
            (l.OUT / key / "error.txt").write_text(repr(e))
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(one, KEYS))


RULES = json.loads((REPO / "docs/research/literature/ib-deck-rules.json").read_text())
CRITIC = """You are the design critic for one page of a bank's board book (a fairness-opinion presentation). A writer
produced the slide spec below from the brief below; the firm's renderer draws it in the bank's house style. Your job
is to make the page better as a bank page, by editing the spec. Do not score it.

{look}

Judge it against these deck rules, written from real bank books:
{rules}

Look for, in this order: content the facts support that a bank page of this type carries and this page lacks (more
peers, deals, metrics, statistics, the target's own row, implied values); wrong or missing units, sourcing and notes;
labels a banker would not write; panels that are fragmented, padded with material this page type does not carry, or
badly ordered; anything over the house limits. Keep what is already right.

Hard constraints: every number you show must be in the facts, or carry a receipt whose formula uses only numbers from
the facts (as the schema says). Stay within the house limits in the brief. Never name a real bank or adviser. Keep
spec v2 and the slide type.

The writer's brief:
<<<
{brief}
>>>

The writer's spec:
{spec}

Your reply (this overrides the brief's reply format): ONLY one JSON object,
{{"edits": [{{"rule": "R<n> or design", "change": "one concrete edit"}}], "spec": {{the full revised spec v2}}}}
If the page needs no edit, return "edits": [] and the spec unchanged.
"""


def critic_prompt(brief, spec, png=None, problems=None):
    look = (f"First read the render of this spec with the Read tool: {png}" if png else
            "There is no render: the spec failed the firm's checks.")
    if problems:
        look += ("\nThe current spec fails these checks; your revision must fix every one:\n- "
                 + "\n- ".join(problems[:30]))
    rules = "\n".join(f"R{i}. {r['rule']}" for i, r in enumerate(RULES, 1))
    return CRITIC.format(look=look, rules=rules, brief=brief, spec=json.dumps(spec))


def row_of(key, res, calls):
    """The result row of wave 3 L's run() for an already-checked spec."""
    t = l.task_of(key)
    proxy = (g.CORPUS / "edgar" / t["accession"] / "proxy.txt").read_text()
    facts = sm.v2_facts(t, proxy)
    real = g.CORPUS / t["slide"]
    rm = measure(real)
    return {"key": key, "bank": t["bank"], "slide_type": t["slide_type"], "calls": calls, "valid": not res["problems"],
            "problems": res["problems"][:10], "pool": res["pool"], "rejected": res["rejected"],
            "real": {"gap": rm["gap"], "dark": rm["dark"],
                     "numbers": len(sm.numbers_in(g.page_meta(real).get("text") or ""))},
            "roles": (sm.role_warnings(res["spec"], facts) + ft.date_warnings(res["spec"], facts)) if res["spec"] else [],
            "variants": [{k: (str(v) if isinstance(v, Path) else v) for k, v in x.items() if k != "slide"}
                         for x in res["variants"]]}


def check_spec(key, spec, out):
    """No call: the spec through the same checks, probe and compose as the generator arms."""
    t = l.task_of(key)
    refs, score_refs = g.references(t)
    floor, scale = g.floor_and_scale(t["bank"])
    proxy = (g.CORPUS / "edgar" / t["accession"] / "proxy.txt").read_text()
    return house.variants(t, refs, l.K, None, out=out, pack=g.PACK, proxy_text=proxy, floor=floor, scale=scale,
                          score_refs=score_refs, forbid=g.FORBID, spec=spec, fit=True)


def critic(key, rnd, ask):
    _local.key = key
    a = OUT / "a" / key
    c = OUT / "c" / key
    c.mkdir(parents=True, exist_ok=True)
    brief = (a / "prompt-1.txt").read_text()
    if rnd == 1:
        ar = json.loads((a / "result.json").read_text())
        spec = json.loads((a / "spec.json").read_text())
        png = Path(ar["variants"][0]["png"]) if ar["valid"] and ar["variants"] else None
        problems = None if ar["valid"] else ar["problems"]
        state = {"rounds": [], "final": "a" if ar["valid"] else None}
    else:
        state = json.loads((c / "state.json").read_text())
        last = state["rounds"][-1]
        if last["valid"]:
            return
        r1 = c / "r1" / "spec.json"  # absent when round 1's reply was not a spec
        spec = json.loads((r1 if r1.exists() else a / "spec.json").read_text())
        problems, png = last["problems"], None  # a failing revision has no render
    out = c / f"r{rnd}"
    out.mkdir(parents=True, exist_ok=True)
    if png:
        shutil.copy(png, out / "current.png")
    reply = ask(critic_prompt(brief, spec, png and str(out / "current.png"), problems), cwd=out, tools="Read")
    try:
        got = llm.extract_json(reply)
        edits, revised = got.get("edits") or [], got["spec"]
        assert isinstance(revised, dict)
    except (ValueError, KeyError, AssertionError) as e:
        edits, revised = [], None
        res = {"problems": [f"critic reply not a spec: {e}"], "spec": {}, "pool": 0, "rejected": {}, "variants": []}
    if revised is not None:
        res = check_spec(key, revised, out)
    row = row_of(key, res, 1)
    (out / "result.json").write_text(json.dumps(row, indent=1))
    (out / "edits.json").write_text(json.dumps(edits, indent=1))
    state["rounds"].append({"round": rnd, "valid": row["valid"], "problems": row["problems"], "edits": len(edits)})
    if row["valid"]:
        state["final"] = f"r{rnd}"
    (c / "state.json").write_text(json.dumps(state, indent=1))
    print(key, f"r{rnd}", "edits", len(edits), "valid", row["valid"], row["problems"][:3],
          [(v["family"], v.get("style_pct")) for v in row["variants"]], flush=True)


def run_critic(rnd):
    used = sum(c["arm"] == "b" for c in ledger()["calls"])
    cap = 12 if rnd == 1 else 12 + max(0, B_CAP - used)  # round 2 spends only what (b) left
    ask = asker(FABLE, "c", cap)
    keys = KEYS if rnd == 1 else [k for k in KEYS if (OUT / "c" / k / "state.json").exists()
                                  and not json.loads((OUT / "c" / k / "state.json").read_text())["rounds"][-1]["valid"]]

    def one(key):
        try:
            critic(key, rnd, ask)
        except Exception as e:
            print(key, "critic failed:", repr(e)[:300], file=sys.stderr, flush=True)
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(one, keys))


def final(arm, key):
    """(result row, spec, directory) of an arm's final page for one task."""
    if arm in "ab":
        d = OUT / arm / key
    else:
        st = json.loads((OUT / "c" / key / "state.json").read_text())
        d = OUT / ("a" if st["final"] in ("a", None) else "c") / key
        d = d / st["final"] if st["final"] not in ("a", None) else d
    if not (d / "result.json").exists():
        return None, None, d
    return json.loads((d / "result.json").read_text()), json.loads((d / "spec.json").read_text()), d


def invented(key, spec):
    """Numbers on the slide that are neither in the facts nor backed by a receipt built from the facts."""
    if not spec or not spec.get("slides"):
        return 0
    t = l.task_of(key)
    facts = sm.v2_facts(t, (g.CORPUS / "edgar" / t["accession"] / "proxy.txt").read_text())
    return sum(p.startswith("number ") or "is not in the facts" in p for p in sm.check(spec, facts))


def boot(diffs, n=10_000):
    rng = random.Random(SEED)
    means = sorted(sum(rng.choice(diffs) for _ in diffs) / len(diffs) for _ in range(n))
    return round(sum(diffs) / len(diffs), 3), (round(means[int(0.025 * n)], 3), round(means[int(0.975 * n) - 1], 3))


def med(xs):
    xs = sorted(x for x in xs if x is not None)
    return xs[len(xs) // 2] if xs else None


def summary():
    led = ledger()["calls"]
    rows = {}
    for arm in "abc":
        for key in KEYS:
            r, spec, d = final(arm, key)
            if r is None:
                rows[arm, key] = None
                continue
            v1 = r["variants"][0] if r["variants"] and r["valid"] else None
            attempts = r.get("attempts") or []
            rows[arm, key] = {"valid": r["valid"], "n": len(r["variants"]) if r["valid"] else 0,
                              "style": v1.get("style_pct") if v1 else None, "gap": v1.get("gap") if v1 else None,
                              "numbers": round(v1["numbers"] / r["real"]["numbers"], 2) if v1 and r["real"]["numbers"] else None,
                              "invented": invented(key, spec), "roles": len(r["roles"]),
                              "first_kinds": sorted({l.kind(p) for p in attempts[0]}) if attempts else None,
                              "dir": str(d)}
    cut = {arm: [k for k in KEYS if rows[arm, k] is None] for arm in "abc"}
    out = {"rows": {f"{a}/{k}": v for (a, k), v in rows.items()}, "cut": cut, "tests": {}, "cost": {}}
    for arm in "abc":
        ok = [rows[arm, k] for k in KEYS if rows[arm, k]]
        calls = [c for c in led if c["arm"] == (arm if arm != "c" else "c")]
        if arm == "c":  # (c) also pays for (a)'s generation
            calls = calls + [c for c in led if c["arm"] == "a"]
        tok = {t: sum(c.get(t, 0) for c in calls) for t in ("input_tokens", "output_tokens", "cache_read_input_tokens",
                                                             "cache_creation_input_tokens", "cost_usd")}
        acc = sum(r["valid"] for r in ok)
        out["cost"][arm] = {"calls": len(calls), **{k: round(v, 3) for k, v in tok.items()}, "accepted": acc,
                            "calls_per_accepted": round(len(calls) / acc, 2) if acc else None,
                            "usd_per_accepted": round(tok["cost_usd"] / acc, 3) if acc else None}
        print(f"({arm}) tasks {len(ok)}/12 valid {acc} survivors {sum(r['n'] for r in ok)}/{3 * len(ok)} "
              f"style med {med([r['style'] for r in ok if r['valid']])} gap med {med([r['gap'] for r in ok if r['valid']])} "
              f"numbers/real med {med([r['numbers'] for r in ok])} invented {sum(r['invented'] for r in ok)} "
              f"roles {sum(r['roles'] for r in ok)} cost {out['cost'][arm]}")
    for arm in "bc":
        pairs = [k for k in KEYS if rows["a", k] and rows[arm, k]]
        dv = [rows[arm, k]["valid"] - rows["a", k]["valid"] for k in pairs]
        ds = [(rows[arm, k]["style"] or 0) - (rows["a", k]["style"] or 0) for k in pairs]
        out["tests"][f"{arm}-a"] = {"tasks": len(pairs), "valid": boot(dv), "style": boot(ds)}
        print(f"{arm} vs a over {len(pairs)} tasks: valid diff {boot(dv)}, style diff {boot(ds)}")
    for k in KEYS:
        print(f"{k:9}", " | ".join(f"{a}: " + (f"v{int(rows[a, k]['valid'])} n{rows[a, k]['n']} s{rows[a, k]['style']} "
                                         f"num{rows[a, k]['numbers']} inv{rows[a, k]['invented']} "
                                         f"role{rows[a, k]['roles']} first{rows[a, k]['first_kinds']}"
                                         if rows[a, k] else "cut") for a in "abc"))
    (OUT / "summary.json").write_text(json.dumps(out, indent=1))


def sheets():
    """One PNG per task: real page | (a) | (b) | (c), variant 1 each, 540 px high; a grey tile where none exists."""
    d = OUT / "sheets"
    d.mkdir(exist_ok=True)
    for key in KEYS:
        tiles = [g.CORPUS / l.task_of(key)["slide"]]
        for arm in "abc":
            r, _, _ = final(arm, key)
            tiles.append(Path(r["variants"][0]["png"]) if r and r["valid"] and r["variants"] else None)
        args, ins = [], []
        for i, p in enumerate(tiles):
            if p:
                args += ["-i", str(p)]
            else:
                args += ["-f", "lavfi", "-i", "color=c=gray:s=960x540:d=1"]
            ins.append(f"[{i}]scale=-2:540,setsar=1[t{i}]")
        f = ";".join(ins) + ";" + "".join(f"[t{i}]" for i in range(4)) + "hstack=inputs=4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args, "-filter_complex", f, "-frames:v", "1",
                        str(d / f"{key}.png")], check=True)
    print("sheets in", d)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[1]
    if cmd == "gen":
        gen(sys.argv[2])
    elif cmd == "critic":
        run_critic(int(sys.argv[2]))
    elif cmd == "summary":
        summary()
    elif cmd == "sheets":
        sheets()
