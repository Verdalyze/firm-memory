"""Rank: a transparent pairwise ranker for compose.py's strict-valid layout variants (workstream J,
docs/research/2026-12-23-wave2-j-ranking.md; protocol docs/research/protocols/J-ranker.md).

`features` turns a measured candidate into compose's score terms plus four geometric features. `fit` is an
L2-regularised logistic regression on feature differences (Bradley-Terry, no intercept, both orientations of each
pair). `analyse` runs leave-one-filing-family-out evaluation against compose's hand weights and chance.
Experimental: compose does not use it.
"""
import math

from . import compose as cp
from . import render_pptx as rp

TERMS = ["hole", "fill", "band", "ragged", "grid", "balance", "split"]
GEOM = ["band_rel", "width_balance", "depth_balance", "stretch"]
FEATURES = TERMS + GEOM
READ = ["type_spread", "chart_share"]  # secondary model only (readability; controller note after wave2-g)
L2 = 1.0  # pre-registered, not tuned


def _panels(slide):
    return slide.get("panels", []) + [p for k in ("side", "below") for p in (slide.get(k) or {}).get("panels", [])]


def _chars(p):
    cells = list(p.get("columns", [])) + [c for r in p.get("rows", []) for c in r.get("cells", [])]
    return sum(len(str(c)) for c in cells) + len(p.get("title", ""))


def features(m, slide, terms):
    """compose's score terms, plus: band_rel (tallest empty band over the filled share), width_balance (largest
    gap between a block's share of its row's width and its share of that row's content), depth_balance (spread of
    table row pitch: max/min - 1) and stretch (largest |log(slot width / natural width)| of a table); and, for the
    secondary model, type_spread (largest / smallest body type size - 1) and chart_share (football-field block's
    share of the block area; 0 without a chart)."""
    f = {k: float(terms[k]) for k in TERMS}
    f["band_rel"] = terms["band"] / max(terms["filled"], 0.05)
    body = m["body"]
    blocks = []  # (box, content chars, table panel or None)
    for p in _panels(slide):
        if p["kind"] == "table":
            e = next((e for e in body if e[0] == "graphicFrame" and e[1] == f"Table: {p.get('title', '')}"), None)
            if e:
                blocks.append((e, _chars(p), p))
    bul = cp._bullet_blocks(body)
    if bul:
        blocks.append((bul[0], sum(_chars(p) for p in _panels(slide) if p["kind"] == "bullets"), None))
    wb = 0.0
    for a in blocks:
        row = [b for b in blocks if b is a or cp._beside(a[0], b[0])]
        if len(row) < 2:
            continue
        w, c = sum(b[0][4] for b in row), sum(b[1] for b in row)
        wb = max(wb, abs(a[0][4] / w - a[1] / max(c, 1)))
    f["width_balance"] = wb
    pitch, st = [], 0.0
    for e, _, p in blocks:
        if p is None or not p.get("rows"):
            continue
        pitch.append(e[5] / (len(p["rows"]) + 1))
        if e[6]:
            nat = sum(rp._natural(p["columns"], p["rows"], min(e[6])))
            st = max(st, abs(math.log(e[4] / nat)))
    f["depth_balance"] = max(pitch) / min(pitch) - 1 if len(pitch) > 1 else 0.0
    f["stretch"] = st
    sizes = [z for e in body for z in e[6]]
    f["type_spread"] = max(sizes) / min(sizes) - 1 if sizes else 0.0
    x0, y0 = min(e[2] for e in body), min(e[3] for e in body)
    chart = cp._chart_block(body, x0, y0)
    area = lambda e: e[4] * e[5]
    boxes = chart + [b[0] for b in blocks]
    f["chart_share"] = area(chart[0]) / sum(map(area, boxes)) if chart else 0.0
    return f


def fit(X, y, l2=L2, iters=3000, lr=0.1):
    """Logistic regression without intercept on pair differences X (rows of floats), labels y in {0, 1};
    full-batch gradient descent on mean log loss + l2/(2n) * |w|^2. Returns the weights."""
    n, d = len(X), len(X[0])
    w = [0.0] * d
    for _ in range(iters):
        g = [l2 * wj / n for wj in w]
        for x, t in zip(X, y):
            p = 1 / (1 + math.exp(-max(min(sum(a * b for a, b in zip(w, x)), 30), -30)))
            for j in range(d):
                g[j] += (p - t) * x[j] / n
        w = [wj - lr * gj for wj, gj in zip(w, g)]
    return w


def _scale(vs, names):
    """Per-feature standard deviation over the given variants (1 if constant)."""
    out = []
    for k in names:
        xs = [v["features"][k] for v in vs]
        mu = sum(xs) / len(xs)
        sd = (sum((x - mu) ** 2 for x in xs) / len(xs)) ** 0.5
        out.append(sd or 1.0)
    return out


def _diff(va, vb, names, sd):
    return [(va["features"][k] - vb["features"][k]) / s for k, s in zip(names, sd)]


def decisive(judgments):
    """Unique-pair judgments with a winner: [(winner vid, loser vid)]. Repeats and ties are left out."""
    out = []
    for j in judgments:
        if j.get("repeat_of") is not None or j.get("choice") not in ("A", "B"):
            continue
        out.append((j["left"], j["right"]) if j["choice"] == "A" else (j["right"], j["left"]))
    return out


def train(variants, pairs, names=FEATURES, l2=L2):
    """(weights, sd) from decisive pairs [(winner, loser)], both orientations."""
    used = [variants[v] for p in pairs for v in p]
    sd = _scale(used, names)
    X, y = [], []
    for w, l in pairs:
        d = _diff(variants[w], variants[l], names, sd)
        X += [d, [-x for x in d]]
        y += [1, 0]
    return fit(X, y, l2), sd


def utility(v, w, sd, names=FEATURES):
    return sum(wj * v["features"][k] / s for wj, k, s in zip(w, names, sd))


def _binom_tail(k, n):
    """P(X >= k) for X ~ Binomial(n, 1/2)."""
    return sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n if n else 1.0


def analyse(variants, judgments, names=FEATURES):
    """Leave-one-family-out held-out pairwise accuracy of the fitted ranker vs compose's hand weights vs chance,
    per family (mean and worst), McNemar exact test, judge consistency on swapped repeats, ties, position bias,
    acceptance, and the weights fitted on all families."""
    pairs = decisive(judgments)
    fams = sorted({variants[w]["family"] for w, _ in pairs})
    rows, folds = [], []
    for fam in fams:
        test = [p for p in pairs if variants[p[0]]["family"] == fam]
        trainp = [p for p in pairs if variants[p[0]]["family"] != fam]
        w, sd = train(variants, trainp, names)
        folds.append(w)
        for win, lose in test:
            du = utility(variants[win], w, sd, names) - utility(variants[lose], w, sd, names)
            dh = variants[win]["hand"] - variants[lose]["hand"]
            rows.append({"family": fam, "set": variants[win]["set"], "ranker": 1.0 if du > 0 else 0.5 if du == 0 else 0.0,
                         "hand": 1.0 if dh > 0 else 0.5 if dh == 0 else 0.0})
    acc = lambda key, rs: round(sum(r[key] for r in rs) / len(rs), 3) if rs else None
    per = {f: {"n": len([r for r in rows if r["family"] == f]),
               "ranker": acc("ranker", [r for r in rows if r["family"] == f]),
               "hand": acc("hand", [r for r in rows if r["family"] == f])} for f in fams}
    b = sum(1 for r in rows if r["ranker"] == 1 and r["hand"] == 0)  # ranker right, hand wrong
    c = sum(1 for r in rows if r["ranker"] == 0 and r["hand"] == 1)
    uniq = [j for j in judgments if j.get("repeat_of") is None and "choice" in j]
    by_id = {j["id"]: j for j in judgments}
    reps = []
    for j in judgments:
        if j.get("repeat_of") is None or "choice" not in j or "choice" not in by_id.get(j["repeat_of"], {}):
            continue
        o = by_id[j["repeat_of"]]
        pick = lambda x: x["left"] if x["choice"] == "A" else x["right"] if x["choice"] == "B" else "tie"
        reps.append(pick(j) == pick(o))
    allj = [j for j in judgments if j.get("choice") in ("A", "B", "tie")]
    w_all, sd_all = train(variants, pairs, names)
    acc_rows = [(variants[j[s]]["hand"], j[f"accept_{k}"]) for j in uniq for s, k in (("left", "A"), ("right", "B"))
                if isinstance(j.get(f"accept_{k}"), bool)]
    return {
        "calls": len(judgments), "errors": sum(1 for j in judgments if "error" in j),
        "unique_judged": len(uniq), "ties": sum(1 for j in uniq if j["choice"] == "tie"), "decisive": len(pairs),
        "heldout": {"n": len(rows), "ranker": acc("ranker", rows), "hand": acc("hand", rows), "chance": 0.5,
                    "ranker_family_mean": round(sum(v["ranker"] for v in per.values()) / len(per), 3) if per else None,
                    "hand_family_mean": round(sum(v["hand"] for v in per.values()) / len(per), 3) if per else None,
                    "ranker_family_worst": min((v["ranker"] for v in per.values()), default=None),
                    "hand_family_worst": min((v["hand"] for v in per.values()), default=None),
                    "mcnemar_ranker_right_hand_wrong": b, "mcnemar_hand_right_ranker_wrong": c,
                    "mcnemar_p_one_sided": round(_binom_tail(b, b + c), 4),
                    "hand_vs_chance_p_one_sided": round(_binom_tail(sum(1 for r in rows if r["hand"] == 1), len(rows)), 4),
                    "ranker_vs_chance_p_one_sided": round(_binom_tail(sum(1 for r in rows if r["ranker"] == 1), len(rows)), 4),
                    "per_family": per},
        "consistency": {"repeats": len(reps), "agree": sum(reps)},
        "position": {"A": sum(1 for j in allj if j["choice"] == "A"), "B": sum(1 for j in allj if j["choice"] == "B"),
                     "tie": sum(1 for j in allj if j["choice"] == "tie")},
        "accept": {"n": len(acc_rows), "accepted": sum(1 for _, a in acc_rows if a),
                   "hand_auc": _auc([h for h, a in acc_rows if a], [h for h, a in acc_rows if not a])},
        "weights_all": {k: round(x, 3) for k, x in zip(names, w_all)},
        "sign_stable": {k: sum(1 for w in folds if (w[i] > 0) == (w_all[i] > 0)) for i, k in enumerate(names)},
        "folds": len(folds),
    }


def _auc(pos, neg):
    if not pos or not neg:
        return None
    s = sum(1.0 if p > q else 0.5 if p == q else 0.0 for p in pos for q in neg)
    return round(s / (len(pos) * len(neg)), 3)
