"""Wave 3, workstream O: what, if anything, predicts the owner's blind layout choices
(protocol docs/research/protocols/O-human-predictors.md, results docs/research/2026-12-23-wave3-o-predictors.md).

    # features must measure the renderer the PNGs were judged on (wave 2 J build, commit 14b6988), plus collide.py:
    git archive 14b6988 src | tar -x -C OLD && cp src/firm_memory/collide.py OLD/src/firm_memory/
    env -u VIRTUAL_ENV PYTHONPATH=OLD/src:.:scripts uv run python scripts/wave3_o.py features   # per-variant features
    env -u VIRTUAL_ENV PYTHONPATH=.:src:scripts uv run python scripts/wave3_o.py screen     # single-feature LOCO screen
    env -u VIRTUAL_ENV PYTHONPATH=.:src:scripts uv run python scripts/wave3_o.py judge      # Opus prompt variants
    env -u VIRTUAL_ENV PYTHONPATH=.:src:scripts uv run python scripts/wave3_o.py opus       # Opus agreement

Human labels and per-pair outputs stay in PRIVATE (outside the repository); only aggregates are printed.
"""
import json
import math
import random
import shutil
import statistics
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from _workspace import WORKSPACE

ROOT = WORKSPACE
HUMAN = ROOT / "firm-memory-human-pairs"
WAVE2J = ROOT / "firm-memory-wave2-j"
PRIVATE = ROOT / "firm-memory-wave3-o"
REPO = Path(__file__).resolve().parent.parent
MODEL, BUDGET, SEED, N_OPUS = "claude-opus-5-5", 40, 20261222, 19


# --- statistics (stdlib) -------------------------------------------------------------------------------------------

def binom_tail(k, n, p=0.5):
    """P(X >= k) for X ~ Binomial(n, p)."""
    return min(1.0, sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1)))


def clopper_pearson(k, n, a=0.05):
    """Exact 95% interval for k successes in n."""
    def solve(f, target):  # f increasing in p
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if f(mid) < target else (lo, mid)
        return (lo + hi) / 2
    lower = 0.0 if k == 0 else solve(lambda p: binom_tail(k, n, p), a / 2)
    upper = 1.0 if k == n else solve(lambda p: binom_tail(k + 1, n, p), 1 - a / 2)
    return lower, upper


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = run
    return adj


def inversions(seq):
    return sum(seq[i] > seq[j] for i in range(len(seq)) for j in range(i + 1, len(seq)))


def loco(diffs, human_a, contents, eps):
    """Leave-one-content-out sign prediction. diffs: feature A - B; human_a: the human picked A. The direction
    (+1: the human picks the higher value) is the majority over other contents' non-tied pairs."""
    s = [0 if abs(d) <= eps else (1 if d > 0 else -1) * (1 if h else -1) for d, h in zip(diffs, human_a)]
    full = (sum(s) > 0) - (sum(s) < 0)
    correct = predicted = folds = same = 0
    for c in sorted(set(contents)):
        train = sum(x for x, cc in zip(s, contents) if cc != c)
        d = (train > 0) - (train < 0)
        folds += 1
        same += d == full and d != 0
        for x, cc in zip(s, contents):
            if cc == c and x and d:
                predicted += 1
                correct += x == d
    return {"correct": correct, "predicted": predicted, "folds": folds, "folds_same": same,
            "insample": sum(x > 0 for x in s), "insample_n": sum(x != 0 for x in s), "direction": full}


def n_needed(rate, alpha, power=0.8):
    """Smallest n where the exact one-sided binomial test at `alpha` has `power` against `rate`."""
    for n in range(5, 2000):
        k = next(k for k in range(n + 2) if binom_tail(k, n) <= alpha)
        if k <= n and binom_tail(k, n, rate) >= power:
            return n


# --- data ----------------------------------------------------------------------------------------------------------

def board():
    """Answered board questions: [{q, pair_id, A, B, repeat, human_a}]."""
    key = json.loads((HUMAN / "board-key.json").read_text())["key"]
    ans = {a["q"]: a["c"] for a in json.loads((HUMAN / "board-answers-1.json").read_text()) if a.get("c")}
    return [dict(r, human_a=ans[r["q"]] == "A") for r in key if r["q"] in ans]


def unique_pairs():
    return [r for r in board() if not r["repeat"]]


# --- features ------------------------------------------------------------------------------------------------------

def _panels(slide):
    return ([("main", p) for p in slide.get("panels", [])]
            + [(k, p) for k in ("side", "below") for p in (slide.get(k) or {}).get("panels", [])])


def _png(path):
    from firm_memory import fidelity
    w, h, rows, n = fidelity._load(path)
    row, col = [0] * h, [0] * w
    for y, r in enumerate(rows):
        for x in range(w):
            b, g, rr = r[x * n], r[x * n + 1], r[x * n + 2]
            lo, hi = min(rr, g, b), max(rr, g, b)
            if lo < 215 or hi - lo > 60:
                row[y] += 1
                col[x] += 1
    xs, ys = [x for x in range(w) if col[x]], [y for y in range(h) if row[y]]
    run = best = 0
    for x in range(xs[0], xs[-1] + 1):
        run = 0 if col[x] else run + 1
        best = max(best, run)
    cx, cy, tot = (xs[0] + xs[-1]) / 2, (ys[0] + ys[-1]) / 2, sum(row)
    left = sum(c for x, c in enumerate(col) if x < cx)
    top = sum(c for y, c in enumerate(row) if y < cy)
    return {"ink": tot / (w * h), "ws_vband": best / w, "ws_lr": abs(2 * left - tot) / tot, "ws_tb": abs(2 * top - tot) / tot}


def variant_features(v):
    from firm_memory import collide, compose as cp, fidelity, rank
    sl = json.loads((WAVE2J / f"{v['vid']}.spec.json").read_text())["slides"][0]
    m = cp.measure(sl, v["style"], tuple(v["size"]))
    hand, terms = cp.score(m, v["style"], 7.0, sl, **cp.STRICT)
    assert hand is not None and abs(hand - v["hand"]) < 1e-3, v["vid"]  # the variant that was judged
    f = {k: float(terms[k]) for k in ("hole", "fill", "band", "ragged", "grid", "balance", "split", "filled")}
    f["score"] = hand
    rf = rank.features(m, sl, terms)
    f.update({k: rf[k] for k in rank.GEOM + rank.READ})
    fid = fidelity.features(v["png"])
    f.update({k: float(fid[k]) if fid[k] is not None else 0.0 for k in
              ("dark", "gap", "bands", "lower", "rules_body", "margin_l", "margin_r", "line_h", "chroma",
               "left_align", "right_align")})
    f.update(_png(v["png"]))
    kinds = [c[0] for c in collide.collisions(m["xml"])]
    f.update({"coll_total": len(kinds), **{f"coll_{k}": kinds.count(k) for k in ("line", "text", "fill")}})
    W, H, body = m["W"], m["H"], m["body"]
    x0, y0 = min(e[2] for e in body), min(e[3] for e in body)
    x1, y1 = max(e[2] + e[4] for e in body), max(e[3] + e[5] for e in body)
    chart = cp._chart_block(body, x0, y0)
    bullets = cp._bullet_blocks(body)
    frames = [e for e in body if e[0] == "graphicFrame"]
    titles = [e for e in body if e[1].startswith("Panel title")]
    blocks = frames + chart + bullets
    edges = lambda xs: len({round(x / W, 2) for x in xs})
    f["n_left_edges"] = edges([e[2] for e in blocks + titles])
    f["n_right_edges"] = edges([e[2] + e[4] for e in blocks + titles])
    # reading order: each panel's block in logical order, then its visual Z position
    logical = chart[:]
    for where, p in _panels(sl):
        if p["kind"] == "bullets":
            logical += bullets[:1]
        else:
            logical += [e for e in frames if e[1].split(": ", 1)[-1] == p.get("title", "")][:1]
    line = lambda e: round(e[3] / (0.02 * H))
    visual = sorted(range(len(logical)), key=lambda i: (line(logical[i]), logical[i][2]))
    f["ro_inversions"] = inversions(visual)
    tops = sorted({e[3] for e in blocks})
    f["n_rows"] = sum(1 for i, t in enumerate(tops) if i == 0 or t - tops[i - 1] > 0.02 * H)
    f["max_per_row"] = max(sum(1 for b in blocks if b is a or cp._beside(a, b)) for a in blocks)
    box = (x1 - x0) * (y1 - y0)
    f["table_share"] = sum(e[4] * e[5] for e in frames) / box
    f["notes_share"] = sum(e[4] * e[5] for e in bullets) / box
    chars = sum(rank._chars(p) for _, p in _panels(sl)) + len(json.dumps(sl.get("groups", ""))) + len(
        json.dumps(sl.get("strip", "")))
    f["chars_per_area"] = chars / (sum(e[4] * e[5] for e in blocks) / (W * H)) / 1000
    sizes = [z for e in body for z in e[6]]
    f["mean_pt"], f["min_pt"] = statistics.mean(sizes), min(sizes)
    f["n_panels"] = len(_panels(sl)) + bool(chart)
    f["title_len"] = len(sl.get("title", ""))
    return f, fid


def features():
    from firm_memory import fidelity
    vs = {v["vid"]: v for v in json.loads((REPO / "docs/research/wave2-j/variants.json").read_text())}
    need = {r[s] for r in board() for s in ("A", "B")}
    out, fids = {}, {}
    for vid, v in vs.items():  # fidelity features for every variant: the typicality peers
        fids[vid] = fidelity.features(v["png"])
    for vid in sorted(need):
        out[vid], _ = variant_features(vs[vid])
        v = vs[vid]
        peers = [p for p, w in vs.items() if w["style"] == v["style"] and w["size"] == v["size"]
                 and w["content"] != v["content"]]
        out[vid]["style_typ"] = statistics.median(fidelity.style_distance(fids[vid], fids[p]) for p in peers)
        out[vid]["layout_typ"] = statistics.median(fidelity.layout_distance(fids[vid], fids[p]) for p in peers)
        out[vid]["content"] = v["content"]
        print(vid, flush=True)
    PRIVATE.mkdir(exist_ok=True)
    (PRIVATE / "features.json").write_text(json.dumps(out, indent=1))


def screen():
    fs = json.loads((PRIVATE / "features.json").read_text())
    pairs = unique_pairs()
    names = [k for k in next(iter(fs.values())) if k != "content"]
    human_a = [r["human_a"] for r in pairs]
    contents = [fs[r["A"]]["content"] for r in pairs]
    rows = []
    for k in names:
        vals = [f[k] for f in fs.values()]
        spread = statistics.pstdev(vals)
        diffs = [fs[r["A"]][k] - fs[r["B"]][k] for r in pairs]
        eps = 1e-6 * spread if spread else math.inf
        ties = sum(abs(d) <= eps for d in diffs)
        r = loco(diffs, human_a, contents, eps)
        r.update(feature=k, ties=ties, degenerate=ties > 0.8 * len(pairs))
        r["acc"] = r["correct"] / r["predicted"] if r["predicted"] else None
        r["ci"] = clopper_pearson(r["correct"], r["predicted"]) if r["predicted"] else None
        r["p"] = binom_tail(r["correct"], r["predicted"]) if r["predicted"] else 1.0
        rows.append(r)
    live = [r for r in rows if not r["degenerate"]]
    for r, a in zip(live, holm([r["p"] for r in live])):
        r["p_holm"] = a
        r["candidate"] = a < 0.05 and r["predicted"] >= 0.6 * len(pairs) and r["folds_same"] >= 0.9 * r["folds"]
    rows.sort(key=lambda r: r["p"])
    hand = next(r for r in rows if r["feature"] == "score")
    report = {"pairs": len(pairs), "contents": len(set(contents)), "features": len(rows), "screened": len(live),
              "degenerate": [r["feature"] for r in rows if r["degenerate"]], "rows": rows,
              "hand_score_insample": [hand["insample"], hand["insample_n"]],
              "power": {"alpha_0.05": n_needed(0.65, 0.05), f"alpha_0.05/{len(live)}": n_needed(0.65, 0.05 / len(live))}}
    (REPO / "docs/research/wave3-o").mkdir(exist_ok=True)
    (REPO / "docs/research/wave3-o/screen.json").write_text(json.dumps(report, indent=1))
    for r in rows:
        print(f"{r['feature']:15} acc {r['correct']}/{r['predicted']} p {r['p']:.3f} holm {r.get('p_holm', '-')}"
              f" folds {r['folds_same']}/{r['folds']} insample {r['insample']}/{r['insample_n']} dir {r['direction']}")
    print(report["power"], report["degenerate"])


# --- Opus prompt variants ------------------------------------------------------------------------------------------

FALLBACK_RULES = [  # fixed before any call; used only if agent M's ib-deck-rules.json is absent
    "Blocks placed side by side share the same top edge and the same bottom edge.",
    "Block edges sit on a common column grid: few distinct left and right edges across the page.",
    "Tables are sized to their content: no stretched, half-empty columns, no wrapped row labels, numbers right-aligned.",
    "No large empty band or orphaned white space; footnotes and source sit at the bottom of the page.",
    "The reading order (left to right, top to bottom) follows the logic: the primary analysis is the largest block, "
    "top-left or full width.",
    "Type sizes are consistent across tables of the same rank; nothing below 8 pt.",
    "A chart and the table that supports it line up on the same axis or rows.",
    "White space is spread evenly: margins and gutters are equal, the page is not heavy on one side.",
]

BASE_Q = ("Which layout needs fewer edits before it would fit in a top-bank board book? Judge layout only "
          "(arrangement, use of space, alignment, balance, legibility), not the content or wording. If they are "
          "equally good or equally bad, answer tie.")


def rules():
    p = REPO / "docs/research/literature/ib-deck-rules.json"
    if not p.exists():
        return FALLBACK_RULES, "fallback"
    data = json.loads(p.read_text())
    items = data.get("rules", data) if isinstance(data, dict) else data
    texts = [r.get("rule") or r.get("text") or r.get("statement") if isinstance(r, dict) else str(r) for r in items]
    return [t for t in texts if t][:25], "ib-deck-rules.json"


def prompts():
    rs, src = rules()
    banker = ("You are a managing director at a top investment bank who has reviewed thousands of board-book pages "
              "and is strict about layout. You are reviewing two alternative layouts of the same slide. Both show "
              "exactly the same content; only the arrangement differs. Read A.png and B.png in the current folder.\n\n"
              "Check each layout against these house rules:\n" + "\n".join(f"- {r}" for r in rs) + "\n\n" + BASE_Q +
              '\n\nReply with JSON only: {"violations_A": ["<rule broken>", ...], "violations_B": [...], '
              '"choice": "A" | "B" | "tie", "reason": "<one sentence>"}')
    describe = ("You are reviewing two alternative layouts of the same slide for an investment bank's board book. Both "
                "show exactly the same content; only the arrangement differs. Read A.png and B.png in the current "
                "folder.\n\nFirst describe each layout on its own: which blocks there are, where each sits, their "
                "widths and heights, where the empty space is, and how the edges line up. Only after both "
                "descriptions, answer: " + BASE_Q +
                '\n\nReply with JSON only: {"describe_A": "<3-5 sentences>", "describe_B": "<3-5 sentences>", '
                '"choice": "A" | "B" | "tie", "reason": "<one sentence>"}')
    return {"banker": banker, "describe": describe}, src


def plan():
    ups = sorted(unique_pairs(), key=lambda r: r["q"])
    picked = random.Random(SEED).sample(ups, N_OPUS)
    return [(c, r) for r in sorted(picked, key=lambda r: r["q"]) for c in ("banker", "describe")]


def judge():
    from firm_memory import llm
    vs = {v["vid"]: v for v in json.loads((REPO / "docs/research/wave2-j/variants.json").read_text())}
    PRIVATE.mkdir(exist_ok=True)
    log = PRIVATE / "opus.jsonl"
    prior = [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []
    texts, src = prompts()
    if not prior:
        (PRIVATE / "prompts.json").write_text(json.dumps({"rules_source": src, **texts}, indent=1))
    done = {(j["cond"], j["q"]) for j in prior if "choice" in j}
    todo = [(c, r) for c, r in plan() if (c, r["q"]) not in done]
    todo = todo[:BUDGET - len(prior)]

    def one(item):
        cond, r = item
        with tempfile.TemporaryDirectory() as td:
            shutil.copy(vs[r["A"]]["png"], Path(td) / "A.png")
            shutil.copy(vs[r["B"]]["png"], Path(td) / "B.png")
            try:
                ans = llm.extract_json(llm.ask(texts[cond], Path(td), MODEL, timeout=600))
            except (llm.ModelCallError, ValueError) as e:
                ans = {"error": str(e)[:200]}
        return {"cond": cond, "q": r["q"], "pair_id": r["pair_id"], **ans}

    with ThreadPoolExecutor(4) as ex, log.open("a") as f:
        for rec in ex.map(one, todo):
            f.write(json.dumps(rec) + "\n")
            f.flush()
            print(rec["cond"], rec["q"], rec.get("choice", rec.get("error")), flush=True)
    print(len(prior) + len(todo), "calls used of", BUDGET)


def opus():
    """Agreement of each prompt with the human, beside wave 2 J's Opus on the same pairs."""
    hum = {r["q"]: r for r in unique_pairs()}
    recs = {}
    for l in (PRIVATE / "opus.jsonl").read_text().splitlines():
        j = json.loads(l)
        if (j["cond"], j["q"]) not in recs or "choice" in j:
            recs[(j["cond"], j["q"])] = j
    old = {}
    for l in (REPO / "docs/research/wave2-j/judgments.jsonl").read_text().splitlines():
        j = json.loads(l)
        if j.get("choice") and j.get("repeat_of") is None:
            old[j["id"]] = j
    qs = sorted({q for _, q in recs})
    out = {"pairs": len(qs), "calls": sum(1 for l in (PRIVATE / "opus.jsonl").read_text().splitlines())}

    def picks_a(choice, left, r):  # choice as seen in a frame whose left image was `left`
        if choice not in ("A", "B"):
            return None
        return (choice == "A") == (left == r["A"])

    conds = {"banker": {}, "describe": {}, "wave2j": {}}
    for q in qs:
        r = hum[q]
        for c in ("banker", "describe"):
            j = recs.get((c, q), {})
            conds[c][q] = picks_a(j.get("choice"), r["A"], r)
        j = old.get(r["pair_id"])
        conds["wave2j"][q] = picks_a(j["choice"], j["left"], r) if j else None
    ps = []
    for c, d in conds.items():
        dec = [q for q, v in d.items() if v is not None]
        k = sum(d[q] == hum[q]["human_a"] for q in dec)
        out[c] = {"agree": k, "decisive": len(dec), "ties_or_errors": len(d) - len(dec),
                  "p": binom_tail(k, len(dec)) if dec else 1.0, "ci": clopper_pearson(k, len(dec)) if dec else None}
        if c != "wave2j":
            ps.append(out[c]["p"])
    out["banker"]["p_holm"], out["describe"]["p_holm"] = holm(ps)
    for c in ("banker", "describe"):  # agreement between prompts and with wave 2 J (not with the human)
        both = [q for q in qs if conds[c][q] is not None and conds["wave2j"][q] is not None]
        out[c]["same_as_wave2j"] = [sum(conds[c][q] == conds["wave2j"][q] for q in both), len(both)]
        disc = [(conds[c][q] == hum[q]["human_a"], conds["wave2j"][q] == hum[q]["human_a"]) for q in both]
        b, cc = sum(x and not y for x, y in disc), sum(y and not x for x, y in disc)
        out[c]["mcnemar_vs_wave2j"] = {"new_only": b, "old_only": cc,
                                       "p_two_sided": min(1.0, 2 * binom_tail(max(b, cc), b + cc)) if b + cc else 1.0}
    both = [q for q in qs if conds["banker"][q] is not None and conds["describe"][q] is not None]
    out["banker_vs_describe_same"] = [sum(conds["banker"][q] == conds["describe"][q] for q in both), len(both)]
    out["position_A_share"] = {c: [sum(v is True for v in conds[c].values()), sum(v is not None for v in conds[c].values())]
                               for c in conds}
    out["rules_source"] = json.loads((PRIVATE / "prompts.json").read_text())["rules_source"]
    (REPO / "docs/research/wave3-o/opus.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def checklist():
    """Exploratory (controller note after pre-registration): model-free checklist arm. Of the 24 rules in
    docs/research/literature/ib-deck-rules.json, only those that can differ between two arrangements of the same
    content are scored: one type size per element type (type_spread), shapes on a grid (compose grid term) with
    consistent margins (|margin_l - margin_r|). The variant that wins more rules is predicted; equal wins abstain."""
    fs = json.loads((PRIVATE / "features.json").read_text())
    checks = {"type_spread": lambda f: f["type_spread"], "grid": lambda f: f["grid"],
              "margins": lambda f: abs(f["margin_l"] - f["margin_r"])}
    k = n = 0
    for r in unique_pairs():
        a, b = fs[r["A"]], fs[r["B"]]
        wins = sum((c(a) < c(b) - 1e-9) - (c(b) < c(a) - 1e-9) for c in checks.values())
        if wins:
            n += 1
            k += (wins > 0) == r["human_a"]
    out = {"rules_scored": list(checks), "agree": k, "decisive": n, "p": binom_tail(k, n),
           "ci": clopper_pearson(k, n) if n else None}
    (REPO / "docs/research/wave3-o/checklist.json").write_text(json.dumps(out, indent=1))
    print(out)


if __name__ == "__main__":
    {"features": features, "screen": screen, "judge": judge, "opus": opus, "checklist": checklist}[sys.argv[1]]()
