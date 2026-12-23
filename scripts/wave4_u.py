"""Wave 4 U: the registered board-2 arms (docs/research/protocols/Board2-human.md, Amendment 1). Rules are not changed here.

    PYTHONPATH=src:scripts python3 scripts/wave4_u.py type     # H-type: type_spread of every page, exact binomial
    PYTHONPATH=src:scripts python3 scripts/wave4_u.py judge    # H-banker: Opus banker persona, blind, 30 base pairs + 6 repeats
    PYTHONPATH=src:scripts python3 scripts/wave4_u.py report   # agreement, flip rate, Holm; aggregates only

Per-pair data (owner labels, model verdicts) stay in PRIVATE, outside the repository.
The banker prompt is wave3_o.prompts()["banker"] (the 24 rules of ib-deck-rules.json), frozen by hash before any call.
"""
import hashlib
import json
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from wave3_o import binom_tail, clopper_pearson, holm, prompts
from _workspace import WORKSPACE

ROOT = WORKSPACE
HUMAN, SWEEP = ROOT / "firm-memory-human-pairs", ROOT / "firm-memory-wave3-k/sweep4"
PRIVATE = ROOT / "firm-memory-board2-arms"
REPO = Path(__file__).resolve().parent.parent
ANSWERS_SHA = "5c0a97ff9c74d6f03e505a67767c353bc6fe59072166753a87ad1b275e437254"
PROMPT_SHA = "86b9d8c0004bafcf64987970a133ef724b55640b596d7703ae9f55570a44b5cf"  # frozen before the first call
MODEL, BUDGET = "claude-opus-5-5", 40


def board():
    """[{q, A, B, repeat_of_q, human_a, img_a, img_b}] for the 36 answered questions."""
    raw = (HUMAN / "board-2-answers-1.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == ANSWERS_SHA, "answers file changed"
    ans = {a["q"]: a["c"] for a in json.loads(raw)}
    html = (HUMAN / "board-2/index.html").read_text()
    s = html.index("const Q=") + len("const Q=")
    imgs = {x["q"]: x for x in json.JSONDecoder().raw_decode(html[s:])[0]}
    key = json.loads((HUMAN / "board-2-key.json").read_text())["key"]
    assert len(key) == 36 and all(ans.get(r["q"]) in ("A", "B") for r in key)
    return [dict(r, human_a=ans[r["q"]] == "A", img_a=imgs[r["q"]]["a"], img_b=imgs[r["q"]]["b"]) for r in key]


def type_spread(vid):
    """rank.features' definition (largest / smallest body type size - 1) on the pptx the board PNG was made from."""
    from firm_memory import compose as cp
    sizes = [z for e in cp.read(SWEEP / "png" / f"{vid}.pptx")["body"] for z in e[6]]
    return max(sizes) / min(sizes) - 1 if sizes else 0.0


def htype():
    b = [r for r in board() if r["repeat_of_q"] is None]
    ts = {v: type_spread(v) for r in b for v in (r["A"], r["B"])}
    rows = []
    for r in b:
        d = ts[r["A"]] - ts[r["B"]]
        rows.append({"q": r["q"], "differs": abs(d) > 1e-6, "owner_lower": None if abs(d) <= 1e-6 else (d < 0) == r["human_a"]})
    dec = [x for x in rows if x["differs"]]
    k = sum(x["owner_lower"] for x in dec)
    out = {"base_pairs": len(b), "pairs_where_type_spread_differs": len(dec), "owner_picked_lower": k,
           "p_one_sided": binom_tail(k, len(dec)) if dec else 1.0,
           "ci95": clopper_pearson(k, len(dec)) if dec else None,
           "pages": len(ts), "type_spread_min_median_max": [min(ts.values()), sorted(ts.values())[len(ts) // 2], max(ts.values())]}
    PRIVATE.mkdir(exist_ok=True)
    (PRIVATE / "type.json").write_text(json.dumps({"summary": out, "per_vid": ts, "rows": rows}, indent=1))
    print(json.dumps(out, indent=1))


def judge():
    from firm_memory import llm
    text = prompts()[0]["banker"]
    assert hashlib.sha256(text.encode()).hexdigest() == PROMPT_SHA, "prompt differs from the frozen one"
    PRIVATE.mkdir(exist_ok=True)
    log = PRIVATE / "banker.jsonl"
    prior = [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []
    if not prior:
        (PRIVATE / "banker-prompt.txt").write_text(text)
    done = {j["q"] for j in prior if "choice" in j}
    todo = [r for r in board() if r["q"] not in done][:BUDGET - len(prior)]

    def one(r):
        with tempfile.TemporaryDirectory() as td:  # only the two images, named A and B as the owner saw them
            shutil.copy(HUMAN / "board-2/img" / f"{r['img_a']}.png", Path(td) / "A.png")
            shutil.copy(HUMAN / "board-2/img" / f"{r['img_b']}.png", Path(td) / "B.png")
            try:
                ans = llm.extract_json(llm.ask(text, Path(td), MODEL, timeout=600))
            except (llm.ModelCallError, ValueError) as e:
                ans = {"error": str(e)[:200]}
        return {"q": r["q"], **ans}

    with ThreadPoolExecutor(4) as ex, log.open("a") as f:
        for rec in ex.map(one, todo):
            f.write(json.dumps(rec) + "\n")
            f.flush()
            print(rec["q"], rec.get("choice", rec.get("error")), flush=True)
    print(len(prior) + len(todo), "calls used of", BUDGET)


def report():
    b = {r["q"]: r for r in board()}
    recs = {}
    for l in (PRIVATE / "banker.jsonl").read_text().splitlines():
        j = json.loads(l)
        if j["q"] not in recs or "choice" in j:
            recs[j["q"]] = j
    # model pick as "page shown on side A"; None for tie or error
    pick = {q: (None if recs.get(q, {}).get("choice") not in ("A", "B") else recs[q]["choice"] == "A") for q in b}
    base = [q for q in b if b[q]["repeat_of_q"] is None]
    dec = [q for q in base if pick[q] is not None]
    k = sum(pick[q] == b[q]["human_a"] for q in dec)
    out = {"calls": len((PRIVATE / "banker.jsonl").read_text().splitlines()), "base_pairs": len(base),
           "banker_decisive": len(dec), "banker_ties_or_errors": len(base) - len(dec),
           "agree_with_owner": k, "p_one_sided": binom_tail(k, len(dec)) if dec else 1.0,
           "ci95": clopper_pearson(k, len(dec)) if dec else None}
    # order-swap: a repeat shows the same two pages with sides swapped; same page = the picks on A flip
    reps = [q for q in b if b[q]["repeat_of_q"]]
    same = flip = tie = 0
    for q in reps:
        o = b[q]["repeat_of_q"]
        if pick[q] is None or pick[o] is None:
            tie += 1
        elif pick[q] != pick[o]:
            same += 1  # side A flips, so the same page is chosen both times
        else:
            flip += 1
    out["swap"] = {"repeats": len(reps), "same_page": same, "flipped_page": flip, "tie_or_error_involved": tie,
                   "flip_rate_decisive": flip / (same + flip) if same + flip else None,
                   "flip_rate_counting_ties_as_flips": (flip + tie) / len(reps)}
    out["owner_swap_same_page"] = sum(1 for q in reps if (b[q]["human_a"] != b[b[q]["repeat_of_q"]]["human_a"]))
    out["position_A_share_banker"] = [sum(v is True for v in pick.values()), sum(v is not None for v in pick.values())]
    out["position_A_share_owner"] = [sum(b[q]["human_a"] for q in b), len(b)]
    # secondary: compose's hand score (higher = better) on base pairs, vs owner and vs banker
    picks = json.loads((SWEEP / "picks.json").read_text())
    hs = {q: (None if picks[b[q]["A"]]["score"] == picks[b[q]["B"]]["score"] else picks[b[q]["A"]]["score"] > picks[b[q]["B"]]["score"]) for q in base}
    for name, other in (("owner", {q: b[q]["human_a"] for q in base}), ("banker", {q: pick[q] for q in base})):
        d = [q for q in base if hs[q] is not None and other[q] is not None]
        out[f"hand_score_vs_{name}"] = [sum(hs[q] == other[q] for q in d), len(d)]
    print(json.dumps(out, indent=1))
    (PRIVATE / "report.json").write_text(json.dumps(out, indent=1))
    t = json.loads((PRIVATE / "type.json").read_text())["summary"]
    ps = [t["p_one_sided"], out["p_one_sided"]]
    h = holm(ps)
    s = sorted(ps)  # worst case for 3 tests: H-gpt has the largest p, so only the two known p-values are multiplied up
    up = [min(1.0, 3 * s[0]), min(1.0, max(3 * s[0], 2 * s[1]))]
    low = ps[0] <= ps[1]
    ho = {"p_raw": {"H-type": ps[0], "H-banker": ps[1]}, "p_holm_2_tests": {"H-type": h[0], "H-banker": h[1]},
          "p_holm_3_tests_upper_bound": {"H-type": up[0] if low else up[1], "H-banker": up[1] if low else up[0]}}
    print(json.dumps(ho, indent=1))
    (PRIVATE / "holm.json").write_text(json.dumps(ho, indent=1))


if __name__ == "__main__":
    {"type": htype, "judge": judge, "report": report}[sys.argv[1]]()
