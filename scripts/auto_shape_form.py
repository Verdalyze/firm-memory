"""AUTO-shape-to-form arm (docs/research/protocols/AUTO-shape-to-form.md): a bank-practice prior P(form | data shape),
learned on the fit half of EDGAR pages, used by deck.choose when it picks one layout per page.

Choosers (bench hooks, weight from env SF_W):
  auto_shape_form:mode_chooser   per-page prior = P_fit(form | shape)
  auto_shape_form:mix_chooser    deck-level quotas n_shape x P_fit(form | shape), assigned to pages with a choice

  python scripts/auto_shape_form.py check                 # P_chk(form | shape) from the check half (once)
  python scripts/auto_shape_form.py run CONFIG SPLIT MODULE:FUNC   # reuse baseline candidates and renders
  python scripts/auto_shape_form.py measure CONFIG [CONFIG ...]    # A1, A2 and guards per split
"""
import json
import os
import shutil
import sys
from collections import Counter
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).parent))
import auto_bench as ab  # noqa: E402

OUT = ab.OUT.parent / "shape-to-form"
BASE = ab.OUT / "best"


def fit_table():
    return ab.load_reference()["practice"]


def check_table():
    f = OUT / "check-practice.json"
    if not f.exists():
        sys.path.insert(0, str(Path(__file__).parent))
        from wave4_r import form_of as real_form
        pairs = [(ab.data_shape(a.get("title", ""), a.get("text", "")), real_form(a))
                 for acc, _, a in ab.real_pages() if ab.half(acc) == "check"]
        table, n = ab.practice(pairs)
        OUT.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"practice": table, "n": n}, indent=1))
    return json.loads(f.read_text())["practice"]


def page_shape(pg):
    """Shape of a page as the chooser sees it: its first candidate's title and strings."""
    return ab.frame_shape(pg["candidates"][0]["slide"])


def _weights(w):
    from firm_memory import deck
    return dict(deck.WEIGHTS, prior=float(os.environ.get("SF_W", "0.1")) if w is None else w)


def _choose(pages, w):
    from firm_memory import deck
    return deck.choose(pages, weights=_weights(w), skeleton=True, exempt_parallel=False)


def mode_chooser(pages, w=None, table=None):
    table = table or fit_table()
    return _choose([dict(p, prior=table.get(page_shape(p), {})) for p in pages], w)


def assign(shapes, offered, table, base=None):
    """Form per page so that each shape's form counts follow n_shape x P(form | shape). Pages offered one form count
    first; then pages with a choice, in order, take the offered form with the largest deficit (ties: higher P, then
    the base pick's form). Returns [form or None]."""
    n = Counter(shapes)
    used = Counter((s, o[0]) for s, o in zip(shapes, offered) if len(o) == 1)
    out = [o[0] if len(o) == 1 else None for o in offered]
    for i, (s, o) in enumerate(zip(shapes, offered)):
        if len(o) < 2:
            continue
        p = table.get(s, {})
        f = max(o, key=lambda f: (n[s] * p.get(f, 0) - used[(s, f)], p.get(f, 0), base is not None and base[i] == f))
        used[(s, f)] += 1
        out[i] = f
    return out


def mix_chooser(pages, w=None, table=None):
    from firm_memory import deck
    table = table or fit_table()
    offered = [sorted({c["form"] for c in p["candidates"]}) for p in pages]
    base = [p["candidates"][k]["form"] for p, k in zip(pages, deck.choose(pages, skeleton=True, exempt_parallel=False))]
    forms = assign([page_shape(p) for p in pages], offered, table, base)
    return _choose([dict(p, prior={f: 1.0} if f else {}) for p, f in zip(pages, forms)], w)


# --- run on the baseline's candidates, re-rendering only pages whose pick changed ----------------------------------
def run(config, which, chooser):
    dst = ab.OUT / config
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copy(BASE / "gen.jsonl", dst / "gen.jsonl")
    if not (dst / "decks").exists():
        shutil.copytree(BASE / "decks", dst / "decks")
    orig = ab.score
    ab.score = lambda *a, **k: None  # first pass only writes the plan
    try:
        ab.run(config, which, None, chooser)
    finally:
        ab.score = orig
    basep = {(d["deck"], r["content"]): r["pick"] for d in json.loads((BASE / "plan-all.json").read_text()) for r in d["pages"]}
    changed = 0
    for d in json.loads((dst / f"plan-{which}.json").read_text()):
        for r in d["pages"]:
            if r["pick"] != basep[(d["deck"], r["content"])]:
                changed += 1
                for ext in (".json", ".png", ".pptx"):
                    Path(r["out"]).with_suffix(ext).unlink(missing_ok=True)
    print(f"{config} {which}: {changed} pages differ from baseline", flush=True)
    ab.run(config, which, None, chooser)
    return changed


# --- arm measures: A1 (check-table practice share), A2 (TV distance), guards -------------------------------------
def rows(config, which="all"):
    """[(split, deck, content, shape, form, baseline-equal pick)] of a config's plan."""
    src = ab.contents()
    sp = ab.split()
    gs = {g: s for s in ("dev", "heldout") for g in sp["splits"][s]}
    base = {(d["deck"], r["content"]): r["pick"] for d in json.loads((BASE / "plan-all.json").read_text()) for r in d["pages"]}
    out = []
    for d in json.loads((ab.OUT / config / f"plan-{which}.json").read_text()):
        for r in d["pages"]:
            if "error" in json.loads(Path(r["out"]).with_suffix(".json").read_text()):
                continue
            out.append((gs[d["deck"].split("@")[0]], d["deck"], r["content"], ab.frame_shape(src[r["content"]]),
                        ab.form(r["slide"]), base[(d["deck"], r["content"])] == r["pick"]))
    return out


def tv_distance(pairs, table, least=5):
    """Page-weighted total variation distance between the (shape, form) mix of pairs and table, shapes with >= least
    pages."""
    by = {}
    for s, f in pairs:
        by.setdefault(s, Counter())[f] += 1
    keep = {s: c for s, c in by.items() if sum(c.values()) >= least}
    tot = sum(sum(c.values()) for c in keep.values())
    if not tot:
        return None
    d = 0.0
    for s, c in keep.items():
        n = sum(c.values())
        t = table.get(s, {})
        d += n * 0.5 * sum(abs(c[f] / n - t.get(f, 0)) for f in set(c) | set(t))
    return d / tot


def sign_p(diffs):
    """One-sided sign test p for 'positive', ties dropped."""
    from math import comb
    pos, n = sum(d > 0 for d in diffs), sum(d != 0 for d in diffs)
    return sum(comb(n, k) for k in range(pos, n + 1)) / 2 ** n if n else 1.0


def measure(configs):
    """configs: [(config, plan/score name)]."""
    chk, fit = check_table(), fit_table()
    res = {}
    for config, which in configs:
        rs = rows(config, which)
        sc = json.loads((ab.OUT / config / f"score-{which}.json").read_text())
        for s in ("dev", "heldout"):
            r = [x for x in rs if x[0] == s]
            if not r:
                continue
            decks = sorted({x[1] for x in r})
            a1 = {d: mean(chk.get(x[3], {}).get(x[4], 0) for x in r if x[1] == d) for d in decks}
            pooled = sc[s]
            pd = [d for d in sc["per deck"] if d["split"] == s]
            res[(config, s)] = {
                "pages": len(r), "changed pages": sum(not x[5] for x in r),
                "A1 practice share (check table, deck mean)": round(mean(a1.values()), 4),
                "A2 TV distance to check table": round(tv_distance([(x[3], x[4]) for x in r], chk), 4),
                "practice share (fit table, deck mean)": round(mean(fit.get(x[3], {}).get(x[4], 0) for x in r), 4),
                "distinct forms (deck mean)": pooled["distinct forms (deck mean)"],
                "graph share (deck mean)": pooled["graph share (deck mean)"],
                "pages with a mid gap": pooled["pages with a mid gap"],
                "share >=95% house type": pooled["share >=95% house type"],
                "invented numbers": pooled["invented numbers"], "pages drawn": pooled["pages"],
                "forms": pooled["forms"], "per deck A1": a1,
                "longest run (deck mean)": pooled["longest run (deck mean)"],
                "form entropy (deck mean)": pooled["form entropy (deck mean)"],
                "fill (median)": pooled["fill (median)"], "cover (median)": pooled["cover (median)"],
                "type sizes (median)": pooled["type sizes (median)"]}
    return res


def compare(config, which="all", baseline="best"):
    m = measure([(baseline, "all"), (config, which)])
    out = {}
    for s in ("dev", "heldout"):
        if (config, s) not in m or (baseline, s) not in m:
            continue
        a, b = m[(config, s)], m[(baseline, s)]
        diffs = [a["per deck A1"][d] - b["per deck A1"][d] for d in a["per deck A1"]]
        out[s] = {"baseline": {k: v for k, v in b.items() if k != "per deck A1"},
                  "arm": {k: v for k, v in a.items() if k != "per deck A1"},
                  "A1 gain": round(a["A1 practice share (check table, deck mean)"] - b["A1 practice share (check table, deck mean)"], 4),
                  "A2 drop": round(b["A2 TV distance to check table"] - a["A2 TV distance to check table"], 4),
                  "decks A1 up/down/tied": [sum(d > 0 for d in diffs), sum(d < 0 for d in diffs), sum(d == 0 for d in diffs)],
                  "sign p (A1 up)": round(sign_p(diffs), 4)}
    return out


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "check":
        print(json.dumps(check_table(), indent=1))
    elif cmd == "run":
        run(args[0], args[1], args[2])
    elif cmd == "compare":
        r = compare(args[0], args[1] if len(args) > 1 else "all")
        (OUT / f"compare-{args[0]}.json").write_text(json.dumps(r, indent=1))
        print(json.dumps(r, indent=1))
