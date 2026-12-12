"""Rule-recovery study (docs/research/2026-12-20-rule-recovery.md): plant habits in generated firm histories,
run the unchanged pipeline on the Office files, and measure what it recovers.

    uv run python scripts/rule_recovery.py main            # D in 2..32, 40 seeds, mixed formats
    uv run python scripts/rule_recovery.py format          # D = 8, one format per firm
    uv run python scripts/rule_recovery.py noise           # D = 8, p_noise 0.5 (exploratory)
    uv run python scripts/rule_recovery.py r1              # remedy R1 vs current rule on fresh seeds 1000-1039
    uv run python scripts/rule_recovery.py r3              # ranking remedies R3a-c vs sum_grade on fresh seeds 3000-3039

Every name is invented. Results go to stdout and corpus/bench/rule-recovery-<cond>.jsonl (git-ignored).
"""
import json
import math
import random
import sys
import tempfile
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

from firm_memory.ingest import ingest
from firm_memory.ooxml_write import make_docx, make_xlsx
from firm_memory.pptx_write import make_pptx
from firm_memory.standard import rules_from

PLANTED = {"pptx": ["title: topic → sentence", "text: source line added", "text: summary box removed", "text: numbers reformatted"],
           "xlsx": ["format: number format changed", "text: source line added"]}
PLANTED["docx"] = PLANTED["pptx"]
ALL_PLANTED = set(PLANTED["pptx"]) | set(PLANTED["xlsx"])
P_PLANT, P_UNDO, P_CM_PLANT, P_CM_NOISE = 0.35, 0.3, 0.3, 0.1
PEOPLE = {"Ines Marlow": "partner", "Rafe Okoro": "partner", "Lena Vos": "associate", "Tariq Bell": "associate",
          "Mia Sato": "analyst", "Owen Pryce": "analyst"}
TOPICS = ["Valuation summary", "Trading comparables", "Precedent transactions", "Financial overview",
          "Process timeline", "Shareholder structure"]
SHEETS = ["Comps", "Precedents", "Summary", "Returns"]
FILLER = ["Management expects continued momentum in core markets", "Integration planning continues with both teams"]
SOURCE = "Source: Company filings, FactSet as of Mar-2026"
SUMMARY = "Key takeaways: strong growth and clear margin upside"
OPPOSITE = [("text: cut >20%", "text: expanded >20%"), ("font: size up", "font: size down"),
            ("shape: moved left", "shape: moved right"), ("shape: moved up", "shape: moved down"),
            ("title: lengthened", "title: shortened"), ("font: bold on", "font: bold off"),
            ("table: rows added", "table: rows removed"), ("slide: added", "slide: removed"),
            ("shape: enlarged", "shape: shrunk")]


def _facts(rng):
    ev, mult, pct = rng.randint(120, 900), round(rng.uniform(6, 14), 1), rng.randint(3, 25)
    return [f"EV of € {ev} m implies {mult} x LTM EBITDA", f"Peer median trades at {round(mult + rng.uniform(-1, 1), 1)} x",
            f"Revenue grew {pct} % in FY2025", f"Margin of {rng.randint(10, 35)} % against peers at {rng.randint(10, 35)} %"]


def _unit(rng, fmt, i):
    if fmt == "xlsx":
        rows = [["Company", "EV/EBITDA"]] + [[f"Peer {chr(65 + k)}{i}", round(rng.uniform(6, 14), 1)] for k in range(4)]
        return {"title": SHEETS[i % 4], "rows": rows, "fmt": "0.0", "done": set()}
    t = TOPICS[(i + rng.randint(0, 5)) % len(TOPICS)]
    return {"title": t, "topic": t, "lines": [SUMMARY] + _facts(rng), "size": 14, "x": 1_000_000, "done": set()}


def _plant(u, habit, fmt):
    if habit == "title: topic → sentence":
        u["title"] = f"{u['topic']} supports a range of 8.0x to 9.5x LTM EBITDA."
    elif habit == "text: source line added":
        (u["rows"].append([SOURCE]) if fmt == "xlsx" else u["lines"].append(SOURCE))
    elif habit == "text: summary box removed":
        u["lines"] = [x for x in u["lines"] if x != SUMMARY]
    elif habit == "text: numbers reformatted":
        u["lines"] = [x.replace(" x", "x").replace("€ ", "€").replace(" m ", "m ").replace(" %", "%") for x in u["lines"]]
    elif habit == "format: number format changed":
        u["fmt"] = '0.0"x"'


def _noise(rng, u, fmt):
    kinds = ["reword", "cut", "expand"] + (["move", "size"] if fmt == "pptx" else [])
    k = rng.choice(kinds)
    if fmt == "xlsx":
        body = [r for r in u["rows"][1:] if len(r) == 2]
        if k == "reword" and body:
            body[0][0] = body[0][0] + " Holdings"
        elif k == "cut" and len(body) > 2:
            u["rows"] = [r for r in u["rows"] if r not in body[: len(body) // 2 + 1]]
        else:
            u["rows"] += [[f"Peer X{len(u['rows'])}", 9.9], [f"Peer Y{len(u['rows'])}", 8.8]]
        return k
    facts = [x for x in u["lines"] if x not in (SUMMARY, SOURCE)]
    if k == "reword" and facts:
        i = u["lines"].index(facts[0])
        u["lines"][i] = u["lines"][i].replace("trades", "is valued").replace("grew", "rose").replace("implies", "points to")
    elif k == "cut" and len(facts) > 1:
        u["lines"] = [x for x in u["lines"] if x not in facts[: max(2, len(facts) // 2)]]
    elif k == "expand" or k in ("reword", "cut"):
        u["lines"] += FILLER
        k = "expand"
    elif k == "move":
        u["x"] += rng.choice([-1, 1]) * 1_500_000
    elif k == "size":
        u["size"] += rng.choice([-2, 2])
    return k


def _clone(units):
    return [{**u, "lines": list(u.get("lines", [])), "rows": [list(r) for r in u.get("rows", [])], "done": set(u["done"])}
            for u in units]


def history(rng, fmt, n_units=4, p_noise=0.25):
    """Three versions of one deliverable, plus what was planted at each step and which comments go where."""
    v = [[_unit(rng, fmt, i) for i in range(n_units)]]
    log, notes, last_noise = [], {0: [], 1: [], 2: []}, {}
    for step in (1, 2):
        nxt = _clone(v[-1])
        for i, u in enumerate(nxt):
            options = [h for h in PLANTED[fmt] if h not in u["done"]]
            if step == 2 and i in last_noise and rng.random() < P_UNDO:  # reviewer undoes an earlier noise edit
                nxt[i] = {**_clone([v[0][i]])[0], "done": u["done"]}
                for h in u["done"]:
                    _plant(nxt[i], h, fmt)
                log.append((step, i, "noise", "undo"))
            elif options and rng.random() < P_PLANT:
                h = rng.choice(options)
                _plant(u, h, fmt)
                u["done"].add(h)
                log.append((step, i, "planted", h))
                if rng.random() < P_CM_PLANT:
                    notes[step - 1].append(i)
            elif rng.random() < p_noise:
                log.append((step, i, "noise", _noise(rng, u, fmt)))
                last_noise[i] = step
                if rng.random() < P_CM_NOISE:
                    notes[step - 1].append(i)
        v.append(nxt)
    return v, log, notes


def _write(path, fmt, units, prev, props, comment_units, author, tracked):
    cms = [{"slide": i + 1, "para": 0, "sheet": i + 1, "ref": "A1", "author": author, "initials": "",
            "date": props["modified"], "text": "Please follow our house format here"} for i in comment_units]
    if fmt == "pptx":
        slides = [{"title": u["title"], "body": [{"text": x, "size": u["size"]} for x in u["lines"]],
                   "shapes": [{"name": "Logo", "x": u["x"], "y": 300_000, "w": 900_000, "h": 400_000}]} for u in units]
        return make_pptx(path, slides, props, [{k: c[k] for k in ("slide", "author", "initials", "date", "text")} for c in cms])
    if fmt == "xlsx":
        sheets = [{"name": u["title"], "rows": u["rows"],
                   "formats": {f"B{r}": u["fmt"] for r, row in enumerate(u["rows"], 1) if r > 1 and len(row) == 2}} for u in units]
        return make_xlsx(path, sheets, props, notes=[{k: c[k] for k in ("sheet", "ref", "author", "text")} for c in cms])
    paras, cm, who = [], [], {"author": author, "date": props["modified"]}
    for i, u in enumerate(units):
        p = prev[i] if (tracked and prev) else None
        start = len(paras)
        if p and p["title"] != u["title"]:
            paras.append({"style": "Heading1", "text": "", "del": p["title"], "ins": u["title"], **who})
        else:
            paras.append({"style": "Heading1", "text": u["title"]})
        old = p["lines"] if p else u["lines"]
        for tag, i1, i2, j1, j2 in SequenceMatcher(None, old, u["lines"], autojunk=False).get_opcodes():
            if tag == "equal":
                paras += old[i1:i2]
            elif tag == "replace" and i2 - i1 == j2 - j1:  # an edited line is one tracked change, as Word records it
                paras += [{"text": "", "del": a, "ins": b, **who} for a, b in zip(old[i1:i2], u["lines"][j1:j2])]
            else:
                paras += [{"text": "", "del": a, **who} for a in old[i1:i2]]
                paras += [{"text": "", "ins": b, **who} for b in u["lines"][j1:j2]]
        if i in comment_units:
            cm.append({"para": start, "author": author, "date": props["modified"], "text": "Please follow our house format here"})
    return make_docx(path, paras, props, cm)


def firm(seed, D, fmt="mixed", p_noise=0.25, root=None):
    rng = random.Random(seed * 1000 + D)
    names = list(PEOPLE)
    root = Path(root)
    planted_log, applied = [], defaultdict(set)
    for d in range(D):
        f = rng.choice(["pptx", "docx", "xlsx"]) if fmt == "mixed" else fmt
        matter = root / "in" / f"Matter {d // 2 + 1}"
        matter.mkdir(parents=True, exist_ok=True)
        vs, log, notes = history(rng, f, p_noise=p_noise)
        tracked = f == "docx" and rng.random() < 0.5
        authors = [rng.choice(names) for _ in vs]
        for k, units in enumerate(vs):
            props = {"modified": f"2026-0{1 + (d % 8)}-{10 + 7 * k:02d}T09:00:00Z", "last_modified_by": authors[k]}
            # a tracked Word version holds earlier steps accepted and this step's edits as tracked changes
            _write(matter / f"Deliverable {d} v{k + 1}.{f}", f, units, vs[k - 1] if k else None, props,
                   notes.get(k, []), authors[min(k + 1, 2)], tracked)
        for step, i, kind, what in log:
            planted_log.append({"deliverable": d, "fmt": f, "step": step, "unit": i + 1, "kind": kind, "what": what,
                                "tracked": tracked})
            if kind == "planted":
                applied[what].add(d)
    summary = ingest(root / "in", "Sim", root / "store", PEOPLE)
    edits = [json.loads(x) for x in (root / "store" / "edits.jsonl").read_text().splitlines()]
    comments = [json.loads(x) for x in (root / "store" / "comments.jsonl").read_text().splitlines()]
    return planted_log, applied, edits, comments, summary


def r1(rules, D):
    keep = []
    by = {r["pattern"]: r for r in rules}
    opp = {a: b for x, y in OPPOSITE for a, b in ((x, y), (y, x))}
    for r in rules:
        o = by.get(opp.get(r["pattern"]))
        if r["deliverables"] >= max(2, math.ceil(0.25 * D)) and (o is None or r["sum_grade"] >= 2 * o["sum_grade"]):
            keep.append(r)
    return keep


def _fmt_of(deliverable):
    return "docx" if deliverable.endswith("(docx)") else "xlsx" if deliverable.endswith("(xlsx)") else "pptx"


def _can_show(p, f):
    if p.startswith("format: "):
        return f == "xlsx"
    if p.startswith(("shape: ", "chart: ")):
        return f == "pptx"
    if p.startswith(("font: ", "color: ")):
        return f in ("pptx", "docx")
    return True


def r2(edits, comments):
    """R2 (pre-registered): drop Excel row edits that are a source line seen twice; share bar over eligible
    deliverables (formats that can show the pattern); direction test as R1."""
    src = {(e["matter"], e["deliverable"], e["to_version"], e["slide"]) for e in edits if e["pattern"] == "text: source line added"}
    kept = [e for e in edits if not (e["pattern"] in ("table: rows added", "table: rows removed")
                                     and (e["matter"], e["deliverable"], e["to_version"], e["slide"]) in src)]
    rules = rules_from(kept, comments)
    fmts = Counter(_fmt_of(d) for d in {(e["matter"], e["deliverable"]) for e in edits} for d in [d[1]])
    by = {r["pattern"]: r for r in rules}
    opp = {a: b for x, y in OPPOSITE for a, b in ((x, y), (y, x))}
    out = []
    for r in rules:
        eligible = sum(n for f, n in fmts.items() if _can_show(r["pattern"], f))
        o = by.get(opp.get(r["pattern"]))
        if r["deliverables"] >= max(2, math.ceil(0.25 * eligible)) and (o is None or r["sum_grade"] >= 2 * o["sum_grade"]):
            out.append(r)
    return out


def _eligible(edits):
    """Eligible deliverables per pattern, exactly as standard.rules_from counts them for R2's share bar."""
    from firm_memory.standard import _can_show as can, _fmt as fmt_of
    src = {(e["matter"], e["deliverable"], e.get("to_version"), e["slide"]) for e in edits if e["pattern"] == "text: source line added"}
    kept = [e for e in edits if not (e["pattern"] in ("table: rows added", "table: rows removed")
                                     and (e["matter"], e["deliverable"], e.get("to_version"), e["slide"]) in src)]
    fmts = Counter(fmt_of(d) for _, d in {(e["matter"], e["deliverable"]) for e in kept})
    return lambda p: sum(n for f, n in fmts.items() if can(p, f))


R3 = {"r3a": lambda r, el: r["deliverables"] / el(r["pattern"]),  # share of eligible deliverables
      "r3b": lambda r, el: r["mean_grade"],                       # quality per edit
      "r3c": lambda r, el: r["sum_grade"] / el(r["pattern"])}     # sum_grade per eligible deliverable


def r3(rules, edits, variant):
    """R3 (pre-registered): the same R2 rules, reordered; ties by sum_grade, then pattern name."""
    el = _eligible(edits)
    return sorted(rules, key=lambda r: (-R3[variant](r, el), -r["sum_grade"], r["pattern"]))


def score(rules, applied):
    T = {h for h, ds in applied.items() if len(ds) >= 2}
    got = {r["pattern"] for r in rules}
    recall = len(got & T) / len(T) if T else None
    precision = len(got & ALL_PLANTED) / len(got) if got else None
    ranked = [r["pattern"] in ALL_PLANTED for r in rules]  # rules_from sorts by sum_grade
    pos = [i for i, x in enumerate(ranked) if x]
    neg = [i for i, x in enumerate(ranked) if not x]
    auc = (sum(p < n for p in pos for n in neg) / (len(pos) * len(neg))) if pos and neg else None
    return {"recall": recall, "precision": precision, "auc": auc, "rules": len(got), "truth": len(T),
            "false": sorted(got - ALL_PLANTED)}


def v1_labels(planted_log, edits):
    """Share of planted edits whose (deliverable, step, unit) carries an edit with the intended pattern."""
    by = {}
    for e in edits:
        d = int(e["deliverable"].split()[1]) if e["deliverable"].startswith("deliverable") else None
        step = int(e["to_version"].rsplit(" v", 1)[1].split(".")[0]) - 1
        by.setdefault((d, step, e["slide"]), set()).add(e["pattern"])
    hits = [p["what"] in by.get((p["deliverable"], p["step"], p["unit"]), set()) for p in planted_log if p["kind"] == "planted"]
    misses = Counter(p["what"] for p, h in zip([p for p in planted_log if p["kind"] == "planted"], hits) if not h)
    return sum(hits) / len(hits) if hits else None, misses


def run(cond):
    plan = {"main": [(D, s, "mixed", 0.25) for D in (2, 4, 8, 16, 32) for s in range(40)],
            "format": [(8, s, f, 0.25) for f in ("pptx", "docx", "xlsx") for s in range(40)],
            "noise": [(8, s, "mixed", 0.5) for s in range(40)],
            "r1": [(D, s, "mixed", 0.25) for D in (4, 8, 16, 32) for s in range(1000, 1040)],
            "r2": [(D, s, "mixed", 0.25) for D in (4, 8, 16, 32) for s in range(2000, 2040)],
            "r3": [(D, s, "mixed", 0.25) for D in (4, 8, 16, 32) for s in range(3000, 3040)],
            "a1base": [(D, s, "mixed", 0.25) for D in (4, 8, 16, 32) for s in range(2000, 2040)]}[cond]
    out = Path("corpus/bench") / f"rule-recovery-{cond}.jsonl"
    rows = []
    for D, s, fmt, pn in plan:
        with tempfile.TemporaryDirectory() as tmp:
            log, applied, edits, comments, _ = firm(s, D, fmt, pn, tmp)
        rules = rules_from(edits, comments)
        row = {"D": D, "seed": s, "fmt": fmt, "p_noise": pn, **score(rules, applied)}
        row["v1"], miss = v1_labels(log, edits)
        row["v1_misses"] = dict(miss)
        if cond == "r1":
            row["r1"] = score(r1(rules, D), applied)
        if cond == "r2":
            row["r2"] = score(r2(edits, comments), applied)
        if cond == "r3":
            for v in R3:
                ordered = r3(rules, edits, v)
                assert {r["pattern"] for r in ordered} == {r["pattern"] for r in rules}  # H21 condition 1
                row[v] = score(ordered, applied)
                row[v]["order"] = [r["pattern"] for r in ordered]
            row["order"] = [r["pattern"] for r in rules]
        row["slide_add_remove"] = sum(e["pattern"] in ("slide: added", "slide: removed") for e in edits)
        rows.append(row)
    out.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return rows


if __name__ == "__main__":
    for r in run(sys.argv[1])[:3]:
        print(r)
