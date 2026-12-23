"""Swarm E: validate the design-fidelity yardstick (src/firm_memory/fidelity.py) on real bank pages only, then score
existing candidates as % of the way from floor (another bank's real page) to ceiling (the bank's own real page).

  env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/fidelity_validate.py validate --corpus <checkout>/corpus
  ... judge --corpus <checkout>/corpus          # <= 40 pinned Opus calls: "same house?" on real page pairs
  ... folder --corpus <c> --dir <candidate PNG/JPG folder> --refs <folder of the template's real pages>

Outputs go to OUT. Style only: no H25 outcome metric (p_ai, content, pair) is read or computed here.
"""
import argparse
import json
import random
import re
import struct
import subprocess
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median

from firm_memory import fidelity as fd

sys.path.insert(0, str(Path(__file__).parent))
from firm_memory.fidelity import STYLE_KEYS, auc, features, layout_distance, progress, set_distance, style_distance

OUT = Path(str(Path(__file__).resolve().parents[2]) + "/firm-memory-fidelity")
HOUSE = Path(str(Path(__file__).resolve().parents[2]) + "/firm-memory-house-style")
H25_RUN1 = "claude-sonnet-5-5-xbank-v3b-20261221235209"
SKIP_TYPES = re.compile(r"cover|disclaimer|divider|content|agenda|title|section|blank|back", re.I)
ALIAS = {"duffphelps": "kroll", "jpmorgan": "j.p. morgan", "centerviewpartners": "centerview partners", "macquarie": "macquarie",
         "bofa": "bank of america", "bankofamerica": "bank of america"}
MODEL = "claude-opus-5-5"


def norm_bank(raw):
    if not raw or "/" in raw or " and " in raw.lower() or "," in raw:
        return None
    k = re.sub(r"[^a-z]", "", raw.lower())
    for pre, name in ALIAS.items():
        if k.startswith(pre):
            return name
    return re.sub(r"[\s,.]*(ltd|llc|inc|securities|& co|& company|group limited|capital)\.?$", "", raw.lower().strip())


def pool(corpus: Path, per_deck=8, max_decks=6):
    """{bank: [(path, deck, accession, slide_type)]}: banks with 3+ pages in each of 2+ filings (deals), up to 8
    pages a filing, evenly spaced; cover, divider, contents and disclaimer pages left out."""
    decks = defaultdict(lambda: defaultdict(list))
    for j in sorted(corpus.glob("edgar/*/*/*.json")):
        try:
            d = json.loads(j.read_text())
        except (ValueError, OSError):
            continue
        if not isinstance(d, dict) or not j.with_suffix(".jpg").exists():
            continue
        b, typ = norm_bank(d.get("bank")), (d.get("slide_type") or "").strip().lower()
        if b and typ and not SKIP_TYPES.search(typ):
            decks[b][f"{j.parts[-3]}/{j.parts[-2]}"].append((str(j.with_suffix(".jpg")), typ))
    out = {}
    for b, dk in decks.items():
        filings = defaultdict(list)  # one filing = one deal; its exhibits are dated versions of the same book
        for deck, pages in sorted(dk.items()):
            filings[deck.split("/")[0]] += [(p, deck, t) for p, t in pages]
        chosen = []
        for acc, pages in sorted(filings.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:max_decks]:
            if len(pages) >= 3:
                step = max(1, len(pages) // per_deck)
                chosen += [(p, deck, acc, t) for p, deck, t in pages[::step][:per_deck]]
        if len({x[2] for x in chosen}) >= 2 and len(chosen) >= 6:
            out[b] = chosen
    return out


def feats(paths, cache: Path):
    have = json.loads(cache.read_text()) if cache.exists() else {}
    todo = [p for p in paths if p not in have]
    with ThreadPoolExecutor(8) as ex:  # sips runs out of process; the pixel loop holds the GIL
        for p, f in zip(todo, ex.map(_safe_features, todo)):
            have[p] = f
    cache.write_text(json.dumps(have))
    return have


def _safe_features(p):
    try:
        return features(p)
    except Exception as e:  # a broken image is reported, not fatal
        print("skip", p, e, file=sys.stderr)
        return None


def robust_scale(fs):
    """Label-free spread of each style feature across the whole pool: IQR / 1.35, floored at the default / 3."""
    out = {}
    for k in STYLE_KEYS:
        v = sorted(f[k] for f in fs if f[k] is not None)
        iqr = (v[3 * len(v) // 4] - v[len(v) // 4]) / 1.35 if v else 0
        out[k] = max(iqr, fd.SCALE[k] / 3)
    return out


def refs_of(P, F, bank, exclude_acc=None):
    return [F[p] for p, _, acc, _ in P[bank] if acc != exclude_acc and F.get(p)]


def floor_ceiling(P, F, S):
    """Per bank: ceiling = median distance of its own pages to its references from other filings (leave one filing
    out); floor = median distance of other banks' pages to all its references."""
    out = {}
    for b in P:
        own = [set_distance(F[p], refs_of(P, F, b, acc), S) for p, _, acc, _ in P[b] if F.get(p)]
        refs = refs_of(P, F, b)
        other = [set_distance(F[p], refs, S) for o in P if o != b for p, *_ in P[o] if F.get(p)]
        out[b] = {"ceiling": median(own), "floor": median(other), "n": len(own)}
    return out


def _write_bmp(path, w, h, rows_rgb):
    stride = (w * 3 + 3) & ~3
    data = b"".join(bytes(r) + b"\0" * (stride - 3 * w) for r in reversed(rows_rgb))
    head = struct.pack("<2sIHHI", b"BM", 54 + len(data), 0, 0, 54)
    info = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, len(data), 2835, 2835, 0, 0)
    path.write_bytes(head + info + data)


def _transform(src, dst: Path, kind):
    """A perturbed copy of a page: grey, channel-rotated palette, title band pushed down 4% of the height, or the
    body cut into 3%-tall strips shifted right by 0-3% of the width (broken left alignment)."""
    w, h, rows, n = fd._load(src)
    px = [[(row[x * n + 2], row[x * n + 1], row[x * n]) for x in range(w)] for row in rows]
    white = [(255, 255, 255)] * w
    if kind == "grey":
        px = [[((299 * r + 587 * g + 114 * b) // 1000,) * 3 for r, g, b in row] for row in px]
    elif kind == "hue":
        px = [[(b, r, g) for r, g, b in row] for row in px]
    elif kind == "title":
        k, top = int(0.04 * h), int(0.25 * h)
        px = [white] * k + px[:top] + px[top + k:]
    elif kind == "jitter":
        band, out = max(1, int(0.03 * h)), []
        for y, row in enumerate(px):
            sh = int(w * 0.01 * ((y // band) % 4)) if y > 0.2 * h else 0
            out.append(white[:sh] + row[:w - sh])
        px = out
    _write_bmp(dst, w, h, [bytearray(c for p in row for c in (p[2], p[1], p[0])) for row in px])
    return dst


def resized_copy(src, dst: Path, width):
    subprocess.run(["sips", "--resampleWidth", str(width), "-s", "format", "png", str(src), "--out", str(dst)],
                   check=True, capture_output=True)
    return dst


def template_pages(corpus: Path, acc: str, bank: str, cap=16):
    """The real pages of one bank in one filing (one deal's book, all its dated versions): the template reference."""
    pages = []
    for j in sorted((corpus / "edgar" / acc).glob("*/*.json")):
        try:
            d = json.loads(j.read_text())
        except (ValueError, OSError):
            continue
        typ = (d.get("slide_type") or "").strip().lower() if isinstance(d, dict) else ""
        if typ and not SKIP_TYPES.search(typ) and norm_bank(d.get("bank")) == bank and j.with_suffix(".jpg").exists():
            pages.append(str(j.with_suffix(".jpg")))
    return pages[::max(1, len(pages) // cap)][:cap]


def template_fc(ref_feats, floor_feats, S):
    """Ceiling: median distance of each reference page to the others (leave one out). Floor: median distance of
    other banks' real pages to the references."""
    ceil = median(set_distance(r, ref_feats[:i] + ref_feats[i + 1:], S) for i, r in enumerate(ref_feats))
    return {"ceiling": ceil, "floor": median(set_distance(f, ref_feats, S) for f in floor_feats)}


def floor_set(P, F, not_bank=None, n=60):
    xs = [F[p] for b in sorted(P) if b != not_bank for p, *_ in P[b]]
    return xs[::max(1, len(xs) // n)][:n]


def score_against(img_feats: dict, refs: list, fc: dict, S) -> dict:
    d = set_distance(img_feats, refs, S)
    return {"distance": d, "pct": progress(d, fc["ceiling"], fc["floor"])}


def controls(corpus, P, F, S, per_bank=3):
    """Size-only copies (400 and 1600 px wide) and perturbed copies (grey, rotated palette, title band pushed down,
    jittered body) of real pages, each scored against the rest of its own filing: the change in % of floor->ceiling.
    Size-only should barely move; the perturbations should move toward the floor."""
    out, tmp = {}, Path(tempfile.mkdtemp(prefix="fidelity-ctl-"))
    for b in P:
        rows = []
        for p, _, acc, _ in P[b][:: max(1, len(P[b]) // per_bank)][:per_bank]:
            others = [q for q in template_pages(corpus, acc, b) if q != p]
            refs = [x for x in (feats_of(q, F) for q in others) if x]
            fc = template_fc(refs, floor_set(P, F, b), S)
            base = score_against(F[p], refs, fc, S)["pct"]
            stem = Path(p).stem
            r = {"page": stem, "base": base, "span": fc["floor"] - fc["ceiling"]}
            for name in ("w400", "w1600", "grey", "hue", "title", "jitter"):
                d = tmp / f"{stem}-{name}.{'png' if name.startswith('w') else 'bmp'}"
                f = features(resized_copy(p, d, int(name[1:])) if name.startswith("w") else _transform(p, d, name))
                r[name] = score_against(f, refs, fc, S)["pct"] - base
            rows.append(r)
        out[b] = rows
    return out


def feats_of(p, F):
    if p not in F:
        F[p] = _safe_features(p)
    return F[p]


def validate(corpus: Path):
    OUT.mkdir(parents=True, exist_ok=True)
    P = pool(corpus)
    F = feats([p for b in P for p, *_ in P[b]], OUT / "features.json")
    for b in P:
        P[b] = [x for x in P[b] if F.get(x[0])]
    S = robust_scale([F[p] for b in P for p, *_ in P[b]])
    items = [(b, *x) for b in P for x in P[b]]
    same_deck, same_bank, cross, sb_dt, cb_st, sf_dt = [], [], [], [], [], []
    lay_same_type, lay_diff_type, lay_same_bank, lay_cross = [], [], [], []
    for i in range(len(items)):
        bi, pi, di, ai, ti = items[i]
        for j in range(i + 1, len(items)):
            bj, pj, dj, aj, tj = items[j]
            d, ld = style_distance(F[pi], F[pj], S), layout_distance(F[pi], F[pj])
            if bi == bj:
                (same_deck if ai == aj else same_bank).append(d)
                if ti != tj:
                    (sb_dt if ai != aj else sf_dt).append(d)
                (lay_same_bank if ai != aj else []).append(ld)
            else:
                cross.append(d)
                lay_cross.append(ld)
                if ti == tj:
                    cb_st.append(d)
            (lay_same_type if ti == tj else lay_diff_type).append(ld)
    # Bank identification: each page against every bank's reference set, its own filing left out.
    ident, hits, per_bank = [], 0, defaultdict(lambda: [0, 0])
    for b, p, deck, acc, t in items:
        ds = {o: set_distance(F[p], refs_of(P, F, o, acc if o == b else None), S) for o in P}
        ident.append((ds[b], [ds[o] for o in P if o != b]))
        top = min(ds, key=ds.get) == b
        hits += top
        per_bank[b][0] += top
        per_bank[b][1] += 1
    ident_auc = auc([o for o, _ in ident], [x for _, xs in ident for x in xs])
    per_page_auc = median(auc([o], xs) for o, xs in ident)
    # Per-feature diagnostics: how well each style feature alone separates same-bank (other filing) from cross-bank.
    diag = {}
    for k in [*STYLE_KEYS, "title_rgb", "palette", "dark", "gap", "right_align"]:
        sk = {**{x: 1 for x in STYLE_KEYS}, **S}
        one = lambda a, c: (fd._term(a[k], c[k], sk.get(k, 1)) if k in STYLE_KEYS else
                            abs(a[k] - c[k]) if k in ("dark", "gap", "right_align") else
                            style_distance({**_blank(a), k: a[k]}, {**_blank(c), k: c[k]}, S))
        pos, neg = [], []
        rnd = random.Random(0)
        for _ in range(4000):
            (b1, p1, d1, a1, _), (b2, p2, d2, a2, _) = rnd.sample(items, 2)
            if b1 == b2 and a1 != a2:
                pos.append(one(F[p1], F[p2]))
            elif b1 != b2:
                neg.append(one(F[p1], F[p2]))
        diag[k] = auc(pos, neg)
    FC = floor_ceiling(P, F, S)  # bank level: one house style across deals
    res = {"banks": {b: {"pages": len(P[b]), "filings": len({x[2] for x in P[b]}),
                         "top1": f"{per_bank[b][0]}/{per_bank[b][1]}", **FC[b]} for b in P},
           "scale": S, "pairs": {"same_deck": len(same_deck), "same_bank_other_filing": len(same_bank),
                                 "cross_bank": len(cross)},
           "auc_pair_same_bank_other_filing_vs_cross": auc(same_bank, cross),
           "auc_pair_same_deck_vs_cross": auc(same_deck, cross),
           "auc_ident_pooled": ident_auc, "auc_ident_median_page": per_page_auc, "top1": hits / len(items),
           "chance_top1": 1 / len(P),
           "auc_invariance_samebank_difftype_vs_crossbank_sametype": auc(sb_dt, cb_st),
           "auc_invariance_samefiling_difftype_vs_crossbank_sametype": auc(sf_dt, cb_st),
           "layout_auc_same_bank_vs_cross": auc(lay_same_bank, lay_cross),
           "layout_auc_same_type_vs_diff_type": auc(lay_same_type, lay_diff_type),
           "median_style": {"same_deck": median(same_deck), "same_bank_other_filing": median(same_bank),
                            "cross": median(cross), "same_bank_diff_type": median(sb_dt),
                            "cross_bank_same_type": median(cb_st)},
           "feature_auc": diag}
    res["controls"] = controls(corpus, P, F, S)
    res["candidates"] = candidates(corpus, P, F, S)
    (OUT / "validation.json").write_text(json.dumps(res, indent=1, default=str))
    report(res)


def _blank(f):
    """A feature dict whose style terms are all equal to any other blank: isolates one feature's term."""
    return {**{k: 0.0 for k in STYLE_KEYS}, "title_rgb": None, "palette": [0.0] * 24}


def score_folder(folder: Path, refs_dir: Path, P, F, S) -> dict:
    """Style score of every PNG/JPG in `folder` against the real reference pages in `refs_dir` (any template, in the
    corpus or not): distance and % of the way from floor (the pool's real pages of every bank) to ceiling (the
    references against each other)."""
    imgs = lambda d: sorted([*d.glob("*.png"), *d.glob("*.jpg"), *d.glob("*.jpeg")])
    refs = [features(r) for r in imgs(refs_dir)]
    fc = template_fc(refs, floor_set(P, F), S)
    return {"template": fc, **{i.name: score_against(features(i), refs, fc, S) for i in imgs(folder)}}


def candidates(corpus: Path, P, F, S):
    """Each candidate against its target page's own template (the target bank's pages in the target's filing,
    target page left out); floor from other banks' pool pages. The real target page is scored the same way."""
    import renderer_ceiling as rc
    rc.CORPUS = corpus
    out = {"house": {}, "h25_run1": {}}

    def against(tid, bank, imgs):
        acc, target = "-".join(tid.split("-")[:3]), str(rc.page_path(tid))
        refs = [x for x in (feats_of(q, F) for q in template_pages(corpus, acc, bank) if q != target) if x]
        if len(refs) < 3:
            return None
        fc = template_fc(refs, floor_set(P, F, bank), S)
        row = {"refs": len(refs), **fc}
        for name, img in imgs.items():
            row[name] = score_against(features(img), refs, fc, S)["pct"]
        return row

    banks = {"MS9": "morgan stanley", "MS19": "morgan stanley", "GS6": "goldman sachs", "CITI14": "citi"}
    for key, bank in banks.items():
        tid = rc.PAGES[key][0]
        out["house"][key] = against(tid, bank, {"real": rc.page_path(tid),
                                                "styled": next(HOUSE.glob(f"{key}-{bank.replace(' ', '-')}-1.png")),
                                                "navy": HOUSE / f"{key}-navy-1.png"})
    out["house"]["MS9-in-JPM"] = "not scored: a Morgan Stanley page in the J.P. Morgan profile has no JPM target page"
    run = corpus / "bench" / "runs" / H25_RUN1
    for jpg in sorted(run.glob("*.jpg")):
        task = json.loads((corpus / "bench" / "tasks" / f"{jpg.stem}.json").read_text())
        bank, real = norm_bank(task.get("bank")), corpus / task["slide"]
        acc = task["accession"]
        refs = [x for x in (feats_of(q, F) for q in template_pages(corpus, acc, bank) if q != str(real)) if x] if bank else []
        if len(refs) < 3:
            out["h25_run1"][jpg.stem] = {"bank": task.get("bank"), "scored": False, "refs": len(refs)}
            continue
        fc = template_fc(refs, floor_set(P, F, bank), S)
        out["h25_run1"][jpg.stem] = {"bank": bank, "scored": True, "refs": len(refs), **fc,
                                     "candidate": score_against(features(jpg), refs, fc, S)["pct"],
                                     "real": score_against(features(real), refs, fc, S)["pct"]}
    return out


def report(r):
    print(json.dumps({k: v for k, v in r.items() if k not in ("controls", "candidates", "banks")}, indent=1))
    for b, v in r["banks"].items():
        print(f"{b:26} pages {v['pages']:3} filings {v['filings']} top1 {v['top1']:>6} "
              f"ceiling {v['ceiling']:.3f} floor {v['floor']:.3f}")
    for b, rows in r["controls"].items():
        print(b, [(x["page"][-12:], *(round(x[k]) for k in ("base", "w400", "w1600", "grey", "hue", "title", "jitter")))
                  for x in rows])
    for k, v in r["candidates"]["house"].items():
        print(k, v if isinstance(v, str) or v is None else
              f"refs {v['refs']} ceil {v['ceiling']:.3f} floor {v['floor']:.3f} real {v['real']:.0f}% "
              f"styled {v['styled']:.0f}% navy {v['navy']:.0f}%")
    hr = [v for v in r["candidates"]["h25_run1"].values() if v["scored"]]
    if hr:
        print("h25 run1 scored", len(hr), "of", len(r["candidates"]["h25_run1"]),
              "candidate median %", round(median(v["candidate"] for v in hr)),
              "real target median %", round(median(v["real"] for v in hr)),
              "candidate below real", sum(v["candidate"] < v["real"] for v in hr))


def judge(corpus: Path, n=40, skip=0):
    """Pairwise 'same house?' on real pages: a third each same filing, same bank in another filing, other bank."""
    from firm_memory import llm
    P = pool(corpus)
    F = json.loads((OUT / "features.json").read_text())
    for b in P:
        P[b] = [x for x in P[b] if F.get(x[0])]
    S = robust_scale([F[p] for b in P for p, *_ in P[b]])
    rnd, pairs, banks = random.Random(23), [], sorted(P)
    kinds = ["same_filing", "same_bank_other_filing", "cross_bank"]
    while len(pairs) < n:
        kind = kinds[len(pairs) % 3]
        b1 = rnd.choice(banks)
        b2 = b1 if kind != "cross_bank" else rnd.choice([b for b in banks if b != b1])
        x, y = rnd.choice(P[b1]), rnd.choice(P[b2])
        if x[0] != y[0] and (x[2] == y[2]) == (kind == "same_filing"):
            pairs.append((kind, x[0], y[0]))
    prompt = ("Two slide images are in this folder: a.jpg and b.jpg. Read both. Do they come from the same "
              "investment bank's house template? Judge the visual house style only: header and title treatment, "
              "rules, colour palette, type, margins, footer. Ignore the content and the page type. Reply with JSON "
              'only: {"same": true|false, "confidence": 0-100, "reason": "<one sentence>"}')

    def one(pair):
        kind, a, b = pair
        with tempfile.TemporaryDirectory() as t:
            for name, src in (("a.jpg", a), ("b.jpg", b)):
                (Path(t) / name).write_bytes(Path(src).read_bytes())
            try:
                reply = llm.extract_json(llm.ask(prompt, Path(t), MODEL))
            except Exception as e:  # a failed call is recorded, not retried: the budget is hard
                reply = {"error": str(e)[:200]}
        return {"kind": kind, "truth": kind != "cross_bank", "a": a, "b": b, "style": style_distance(F[a], F[b], S), **reply}

    done = json.loads((OUT / "judge.json").read_text()) if skip else []
    with ThreadPoolExecutor(8) as ex:
        rows = done[:skip] + list(ex.map(one, pairs[skip:]))
    (OUT / "judge.json").write_text(json.dumps(rows, indent=1))
    judge_summary(rows)


def judge_summary(rows):
    ok = [r for r in rows if "error" not in r and isinstance(r.get("same"), bool)]
    p_diff = lambda r: 1 - r["confidence"] / 100 if r["same"] else r["confidence"] / 100  # lower = "same house"
    thr = sorted(r["style"] for r in ok)[2 * len(ok) // 3]  # two thirds of the pairs are same-bank by design
    s = {"calls": len(rows), "answered": len(ok),
         "judge_accuracy": sum(r["same"] == r["truth"] for r in ok) / len(ok),
         "style_accuracy_median_split": sum((r["style"] < thr) == r["truth"] for r in ok) / len(ok),
         "judge_auc": auc([p_diff(r) for r in ok if r["truth"]], [p_diff(r) for r in ok if not r["truth"]]),
         "style_auc": auc([r["style"] for r in ok if r["truth"]], [r["style"] for r in ok if not r["truth"]]),
         "agreement_judge_vs_style": sum((r["style"] < thr) == r["same"] for r in ok) / len(ok),
         "by_kind": {k: {"n": len(g), "judge_says_same": sum(r["same"] for r in g),
                         "median_style": median(r["style"] for r in g)}
                     for k in ("same_filing", "same_bank_other_filing", "cross_bank")
                     if (g := [r for r in ok if r["kind"] == k])},
         "reasons_naming_a_bank_or_logo": sum(bool(re.search(r"logo|wordmark|goldman|morgan|citi|moelis|evercore|"
                                                             r"centerview|cibc|houlihan|leerink|kroll|barclays|"
                                                             r"jefferies|blair|pjt|perella|solomon|macquarie|lazard|"
                                                             r"rothschild|name", r.get("reason", ""), re.I)) for r in ok)}
    print(json.dumps(s, indent=1))
    return s


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["validate", "judge", "folder"])
    ap.add_argument("--corpus", type=Path, required=True)
    ap.add_argument("--dir", type=Path, help="folder of candidate PNG/JPG pages")
    ap.add_argument("--refs", type=Path, help="folder of real reference pages of the template")
    ap.add_argument("--n", type=int, default=40, help="judge calls (hard budget 40)")
    ap.add_argument("--skip", type=int, default=0, help="judge: skip the first pairs (already run)")
    a = ap.parse_args()
    if a.cmd == "validate":
        validate(a.corpus)
    elif a.cmd == "judge":
        judge(a.corpus, a.n, a.skip)
    else:
        P = pool(a.corpus)
        F = feats([p for b in P for p, *_ in P[b]], OUT / "features.json")
        for b in P:
            P[b] = [x for x in P[b] if F.get(x[0])]
        S = robust_scale([F[p] for b in P for p, *_ in P[b]])
        print(json.dumps(score_folder(a.dir, a.refs, P, F, S), indent=1))
