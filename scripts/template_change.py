"""TC: adversarial challenge to template-change detection (protocol docs/research/protocols/TC-template-change.md).

  env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/template_change.py extract --corpus <checkout>/corpus
  env -u VIRTUAL_ENV PYTHONPATH=src uv run python scripts/template_change.py analyse

Outputs go to <workspace>/firm-memory-tc/ (pages.json, results.json). No model calls.
"""
import argparse
import html
import itertools
import json
import random
import re
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).parent))
from fidelity_validate import SKIP_TYPES, norm_bank, robust_scale  # noqa: E402
from firm_memory import fidelity as fd  # noqa: E402
from _workspace import WORKSPACE

OUT = WORKSPACE / "firm-memory-tc"
BANKS = ("bac", "bar", "citi", "db", "gs", "jpm", "rbc", "ubs", "wf")
D3 = {"gs": "goldman sachs", "citi": "citi", "bac": "bank of america", "jpm": "j.p. morgan", "bar": "barclays"}
MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"
DATE = re.compile(rf"\b({MONTHS})\s+(\d{{1,2}}),?\s+(20\d\d)\b|\b(\d{{1,2}})/(\d{{1,2}})/(20\d\d)\b", re.I)
BOILER = re.compile(r"forward[- ]looking|non-gaap|cautionary|disclaimer|safe harbor|important information|"
                    r"^\s*appendix\s*$|supplemental information", re.I | re.M)
WIDTH_KEYS = {"margin_l", "margin_r", "left_align"}


def cover_date(text):
    m = DATE.search(text or "")
    if not m:
        return None
    if m.group(1):
        mon = MONTHS.split("|").index(m.group(1).lower()) + 1
        return f"{m.group(3)}-{mon:02d}-{int(m.group(2)):02d}"
    return f"{m.group(6)}-{int(m.group(4)):02d}-{int(m.group(5)):02d}"


def _words(pdf):
    """[(page_w, page_h, [(x0, y0, x1, y1, word)])] from pdftotext -bbox."""
    out = subprocess.run(["pdftotext", "-bbox", str(pdf), "-"], capture_output=True, text=True).stdout
    pages = []
    for pm in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', out, re.S):
        ws = [(float(a), float(b), float(c), float(d), t) for a, b, c, d, t in re.findall(
            r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>', pm.group(3))]
        ws = [w[:4] + (html.unescape(w[4]),) for w in ws]
        pages.append((float(pm.group(1)), float(pm.group(2)), ws))
    # Amendment 23 Dec: pdftotext reports the unrotated page size but word boxes in displayed space, so a /Rotate 90
    # page (RBC 2023Q3, a landscape deck stored portrait) needs its width and height swapped.
    info = subprocess.run(["pdfinfo", "-f", "1", "-l", str(len(pages)), str(pdf)], capture_output=True, text=True).stdout
    rot = {int(n): int(r) for n, r in re.findall(r"Page\s+(\d+) rot:\s+(\d+)", info)}
    return [(ph, pw, ws) if rot.get(i + 1, 0) % 180 else (pw, ph, ws) for i, (pw, ph, ws) in enumerate(pages)]


def title_line(pw, ph, ws):
    """The tallest-word line in the top 22% of the page: text, height and width per character (fractions of the page
    width / height)."""
    top = [w for w in ws if w[1] < 0.22 * ph]
    if not top:
        return None
    hmax = max(w[3] - w[1] for w in top)
    line = [w for w in top if w[3] - w[1] > 0.85 * hmax]
    y = min(w[1] for w in line)
    line = sorted((w for w in line if abs(w[1] - y) < 0.5 * hmax), key=lambda w: w[0])
    text = " ".join(w[4] for w in line)
    chars = sum(len(w[4]) for w in line)
    return {"text": re.sub(r"[^a-z ]", "", text.lower()).strip(), "h": hmax / ph,
            "wpc": sum(w[2] - w[0] for w in line) / chars / pw if chars else None}


def fonts(pdf):
    out = subprocess.run(["pdffonts", str(pdf)], capture_output=True, text=True).stdout.splitlines()[2:]
    return sorted({re.sub(r"^[A-Z]{6}\+", "", ln.split()[0]) for ln in out if ln.strip()})


def created(pdf):
    m = re.search(r"CreationDate:\s+(.*)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout)
    return m.group(1).strip() if m else None


def d1_deck(pdf):
    stem = pdf.stem
    bank, _, q = stem.split("-")
    png = OUT / "png" / stem
    png.mkdir(parents=True, exist_ok=True)
    if not any(png.iterdir()):
        subprocess.run(["pdftoppm", "-png", "-scale-to-x", "1000", "-scale-to-y", "-1", str(pdf), str(png / "p")],
                       check=True, capture_output=True)
    words = _words(pdf)
    rows = []
    for i, img in enumerate(sorted(png.glob("p-*.png"))):
        pw, ph, ws = words[i] if i < len(words) else (1, 1, [])
        text = " ".join(w[4] for w in ws)
        boiler = i == 0 or len(ws) < 25 or bool(BOILER.search(text[:400]))
        rows.append({"set": "D1", "bank": bank, "book": stem, "filing": stem, "date": f"{q[:4]}-{int(q[5]) * 3:02d}-28",
                     "page": i + 1, "path": str(img), "aspect": round(pw / ph, 3), "boiler": boiler,
                     "type": (title_line(pw, ph, ws) or {}).get("text") or None, "title": title_line(pw, ph, ws)})
    meta = {"fonts": fonts(pdf), "created": created(pdf), "pages": len(rows)}
    return rows, (stem, meta)


def d2_pages(corpus):
    dates = {}
    for ln in open(corpus / "edgar" / "manifest.jsonl"):
        r = json.loads(ln)
        dates[r["accession"]] = r["date"]
    books = defaultdict(list)
    for j in sorted(corpus.glob("edgar/*/*/*.json")):
        try:
            d = json.loads(j.read_text())
        except (ValueError, OSError):
            continue
        if isinstance(d, dict) and j.with_suffix(".jpg").exists() and norm_bank(d.get("bank")):
            books[(norm_bank(d["bank"]), j.parts[-3], j.parts[-2])].append((j, d))
    rows = []
    for (bank, acc, ex), pages in books.items():
        if len(pages) < 3:
            continue
        # presentation date: first full date on the exhibit's first page (all pages of the exhibit, any bank)
        first = sorted(j for j in (corpus / "edgar" / acc / ex).glob("*.json"))[0]
        try:
            pres = cover_date(json.loads(first.read_text()).get("text"))
        except (ValueError, OSError, AttributeError):
            pres = None
        for j, d in pages:
            typ = (d.get("slide_type") or "").strip().lower()
            rows.append({"set": "D2", "bank": bank, "book": f"{acc}/{ex}", "filing": acc, "date": dates.get(acc),
                         "pres": pres, "page": j.stem, "path": str(j.with_suffix(".jpg")), "type": typ or None,
                         "boiler": not typ or bool(SKIP_TYPES.search(typ))})
    n = defaultdict(set)
    for r in rows:
        n[r["bank"]].add(r["book"])
    return [r for r in rows if len(n[r["bank"]]) >= 4 or r["bank"] in D3.values()]


def _aspect(path):
    o = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", path], capture_output=True, text=True).stdout
    w, h = (int(x) for x in re.findall(r"pixel\w+: (\d+)", o))
    return round(w / h, 3)


def _feat(r):
    try:
        f = fd.features(r["path"])
    except Exception as e:  # a broken image is reported, not fatal
        print("skip", r["path"], e, file=sys.stderr)
        return None
    f.pop("rows"), f.pop("cols"), f.pop("rules_y")
    return f


def extract(corpus: Path):
    OUT.mkdir(exist_ok=True)
    decks = sorted((corpus / "research/vintage-panel/raw").glob("*-deck-*.pdf"))
    with ThreadPoolExecutor(8) as ex:
        got = list(ex.map(d1_deck, decks))
    rows = [r for rs, _ in got for r in rs]
    meta = dict(m for _, m in got)
    d2 = d2_pages(corpus)
    with ThreadPoolExecutor(8) as ex:
        for r, a in zip(d2, ex.map(_aspect, [r["path"] for r in d2])):
            r["aspect"] = a
    rows += d2
    cache = OUT / "pages.json"
    have = {r["path"]: r.get("f") for r in json.loads(cache.read_text())["pages"]} if cache.exists() else {}
    todo = [r for r in rows if have.get(r["path"]) is None]
    with ThreadPoolExecutor(8) as ex:
        for r, f in zip(todo, ex.map(_feat, todo)):
            have[r["path"]] = f
    for r in rows:
        r["f"] = have.get(r["path"])
    cache.write_text(json.dumps({"pages": [r for r in rows if r["f"]], "decks": meta}))
    print(len(rows), "pages;", sum(1 for r in rows if r["f"]), "with features")


# ---------------------------------------------------------------- analysis

def sdist(a, b, S, drop=()):
    """fidelity.style_distance (v1 terms) with optional feature keys left out (control e)."""
    terms = [fd._term(a[k], b[k], S[k]) for k in fd.STYLE_KEYS if k not in drop]
    ca, cb = a["title_rgb"], b["title_rgb"]
    terms.append((0.0 if ca is cb else 1.0) if ca is None or cb is None else
                 min(sum((p - q) ** 2 for p, q in zip(ca, cb)) ** 0.5 / 441.67 / 0.25, 1))
    pa, pb = sum(a["palette"]), sum(b["palette"])
    terms.append(0.0 if not (pa or pb) else 1.0 if not (pa and pb) else
                 sum(abs(p - q) for p, q in zip(a["palette"], b["palette"])) / 2)
    return sum(terms) / len(terms)


def same_canvas(p, q):
    return abs(p["aspect"] / q["aspect"] - 1) <= 0.03


CONTROLS = {  # name: (page filter, pair filter, dropped keys)
    "naive": (None, None, ()),
    "a_same_filing": (None, lambda p, q: p["filing"] == q["filing"], ()),
    "b_canvas": (None, same_canvas, ()),
    "c_boilerplate": (lambda p: not p["boiler"], None, ()),
    "d_exhibit": (None, lambda p, q: p["type"] is not None and p["type"] == q["type"], ()),
    "e_width": (None, None, WIDTH_KEYS),
}
ALL = (lambda p: not p["boiler"], lambda p, q: same_canvas(p, q) and p["type"] is not None and p["type"] == q["type"]
       and p["filing"] == q["filing"], WIDTH_KEYS)


class Window:
    """All page pairs of a set of books, distances computed once; any assignment of books to groups A/B is scored."""

    def __init__(self, pages, S, control):
        pf, qf, drop = control
        pages = [p for p in pages if pf is None or pf(p)]
        self.books = sorted({p["book"] for p in pages})
        bi = {b: i for i, b in enumerate(self.books)}
        self.pairs = [(bi[p["book"]], bi[q["book"]], sdist(p["f"], q["f"], S, drop))
                      for i, p in enumerate(pages) for q in pages[i + 1:] if qf is None or qf(p, q)]

    def stat(self, group):
        """group: {book: 'A'|'B'} -> (cross, within, ratio); None when either side has no pairs."""
        g = [group.get(b) for b in self.books]
        n = defaultdict(int)
        for x in g:
            n[x] += 1
        cross, within = [], []
        for i, j, d in self.pairs:
            gi, gj = g[i], g[j]
            if gi is None or gj is None:
                continue
            if gi != gj:
                cross.append(d)
            elif i != j or n[gi] == 1:  # 1-book period: its own page pairs stand in
                within.append(d)
        if not cross or not within:
            return None
        c, w = median(cross), median(within)
        return c, w, c / w if w else float("inf")

    def permutation_p(self, group, cap=2000, seed=20261223):
        obs = self.stat(group)
        if obs is None:
            return None
        books = [b for b in self.books if b in group]
        k = sum(1 for b in books if group[b] == "A")
        splits = list(itertools.combinations(books, k))
        if len(splits) > 5000:
            rnd = random.Random(seed)
            splits = [tuple(rnd.sample(books, k)) for _ in range(cap)]
        null = []
        for sa in splits:
            st = self.stat({b: "A" if b in sa else "B" for b in books})
            if st:
                null.append(st[0] - st[1])
        null.sort()
        return sum(1 for x in null if x >= obs[0] - obs[1]) / len(null), len(null)


def verdict(st, tau=1.10):
    return None if st is None else st[2] > tau


def chrono_group(books, key):
    """Books sorted by date (key: book -> date), earlier half A, later half B."""
    order = sorted(books, key=lambda b: (key(b) or "9999", b))
    h = len(order) // 2
    return {b: ("A" if i < h else "B") for i, b in enumerate(order)}


def cap_pages(pages, per_book=12):
    by = defaultdict(list)
    for p in pages:
        by[p["book"]].append(p)
    out = []
    for b, ps in by.items():
        out += ps[::max(1, len(ps) // per_book)][:per_book]
    return out


def analyse():
    data = json.loads((OUT / "pages.json").read_text())
    P, meta = data["pages"], data["decks"]
    for p in P:
        p["f"]["aspect"] = p["aspect"]
        if p["set"] == "D1":
            p["filing"] = p["bank"]  # one IR team presents every quarter: threat (a) does not apply
    S = robust_scale([p["f"] for p in P])
    res = {"scale": S, "n_pages": len(P)}
    controls = {**CONTROLS, "all": ALL}

    # ---- D1 earnings decks
    d1 = defaultdict(list)
    for p in P:
        if p["set"] == "D1":
            d1[p["bank"]].append(p)
    year = lambda b: b.split("-")[-1][:4]
    chrono, placebo = [], []
    for bank, pages in sorted(d1.items()):
        for y in ("2023", "2024", "2025", "2026"):
            yp = [p for p in pages if year(p["book"]) == y]
            books = sorted({p["book"] for p in yp})
            W = {c: Window(yp, S, ctl) for c, ctl in controls.items()}
            splits = [((a,), (b,)) for a, b in itertools.combinations(books, 2)]
            splits += [(sa, tuple(b for b in books if b not in sa))
                       for sa in itertools.combinations(books, len(books) // 2)]
            seen = set()
            for sa, sb in splits:
                key = frozenset((sa, sb))
                if not sb or key in seen:
                    continue
                seen.add(key)
                g = {**{b: "A" for b in sa}, **{b: "B" for b in sb}}
                placebo.append({"bank": bank, "year": y, "per_side": f"{len(sa)}v{len(sb)}",
                                **{c: W[c].stat(g) for c in W}})
        for y0, y1 in (("2023", "2024"), ("2024", "2025"), ("2025", "2026")):
            wp = [p for p in pages if year(p["book"]) in (y0, y1)]
            g = {p["book"]: ("A" if year(p["book"]) == y0 else "B") for p in wp}
            row = {"bank": bank, "window": f"{y0}-{y1}"}
            for c, ctl in controls.items():
                w = Window(wp, S, ctl)
                row[c] = w.stat(g)
                if c in ("naive", "all"):
                    row[c + "_perm"] = w.permutation_p(g)
            chrono.append(row)
        qs = sorted({p["book"] for p in pages})
        for qa, qb in zip(qs, qs[1:]):
            wp = [p for p in pages if p["book"] in (qa, qb)]
            row = {"bank": bank, "window": f"{qa}>{qb}"}
            for c, ctl in controls.items():
                row[c] = Window(wp, S, ctl).stat({qa: "A", qb: "B"})
            chrono.append(row)
    res["d1_chrono"], res["d1_placebo"] = chrono, placebo

    # ---- D1 threat e (width) and f (dates)
    width = []
    for bank, pages in sorted(d1.items()):
        qs = sorted({p["book"] for p in pages})
        for qa, qb in zip(qs, qs[1:]):
            ta = {p["title"]["text"]: p["title"] for p in pages if p["book"] == qa and p["title"] and p["title"]["wpc"]}
            tb = {p["title"]["text"]: p["title"] for p in pages if p["book"] == qb and p["title"] and p["title"]["wpc"]}
            common = [t for t in ta if t in tb and len(t) >= 8]
            if not common:
                continue
            wr = median(tb[t]["wpc"] / ta[t]["wpc"] for t in common)
            hr = median(tb[t]["h"] / ta[t]["h"] for t in common)
            fa, fb = set(meta[qa]["fonts"]), set(meta[qb]["fonts"])
            width.append({"bank": bank, "from": qa, "to": qb, "titles": len(common), "width_ratio": wr,
                          "height_ratio": hr, "fonts_gone": sorted(fa - fb), "fonts_new": sorted(fb - fa),
                          "aspect_a": median(p["aspect"] for p in pages if p["book"] == qa),
                          "aspect_b": median(p["aspect"] for p in pages if p["book"] == qb)})
    res["d1_width"] = width
    res["d1_created"] = {k: v["created"] for k, v in meta.items()}

    # ---- D2 fairness books
    d2 = defaultdict(list)
    for p in P:
        if p["set"] == "D2":
            d2[p["bank"]].append(p)
    rnd = random.Random(20261223)
    d2c, d2p, d2info = [], [], {}
    for bank, pages in sorted(d2.items()):
        pages = cap_pages(pages)
        books = sorted({p["book"] for p in pages})
        bdate = {p["book"]: p["date"] for p in pages}
        bpres = {p["book"]: p["pres"] for p in pages}
        d2info[bank] = {"books": len(books), "filings": len({p["filing"] for p in pages}), "pages": len(pages),
                        "pres_missing": sum(1 for b in books if not bpres[b]),
                        "pres": {b: (bdate[b], bpres[b]) for b in books}}
        if len(books) < 4:
            continue
        W = {c: Window(pages, S, ctl) for c, ctl in controls.items()}
        gf = chrono_group(books, bdate.get)
        gp = chrono_group(books, lambda b: bpres[b] or bdate[b])
        row = {"bank": bank, "books": len(books), "moved_by_date": sum(gf[b] != gp[b] for b in books)}
        for c in W:
            row[c] = W[c].stat(gf)
        row["f_dates"] = W["naive"].stat(gp)
        row["naive_perm"] = W["naive"].permutation_p(gf)
        row["all_perm"] = W["all"].permutation_p(gp)
        # within-period distance, same filing vs other filing (threat a)
        same, other = [], []
        fil = {p["book"]: p["filing"] for p in pages}
        for i, j, d in W["naive"].pairs:
            bi, bj = W["naive"].books[i], W["naive"].books[j]
            if bi != bj and gf[bi] == gf[bj]:
                (same if fil[bi] == fil[bj] else other).append(d)
        row["within_same_filing"] = median(same) if same else None
        row["within_other_filing"] = median(other) if other else None
        d2c.append(row)
        # placebo 1: inside one filing; placebo 2: all books, dates ignored
        byf = defaultdict(list)
        for b in books:
            byf[fil[b]].append(b)
        for f, fb in byf.items():
            if len(fb) >= 4:
                for _ in range(200):
                    sh = rnd.sample(fb, len(fb))
                    g = {b: ("A" if i < len(fb) // 2 else "B") for i, b in enumerate(sh)}
                    d2p.append({"bank": bank, "kind": "one_filing", "per_side": len(fb) // 2,
                                **{c: W[c].stat(g) for c in ("naive", "c_boilerplate", "d_exhibit", "b_canvas")}})
        for _ in range(200):
            sh = rnd.sample(books, len(books))
            g = {b: ("A" if i < len(books) // 2 else "B") for i, b in enumerate(sh)}
            d2p.append({"bank": bank, "kind": "all_books", "per_side": len(books) // 2,
                        **{c: W[c].stat(g) for c in ("naive", "a_same_filing", "c_boilerplate", "d_exhibit")}})
    res["d2_chrono"], res["d2_placebo"], res["d2_info"] = d2c, d2p, d2info

    # ---- D3 template reuse: earnings deck vs fairness pages, per feature
    def med_profile(ps):
        out = {k: median([p["f"][k] for p in ps if p["f"][k] is not None] or [float("nan")])
               for k in list(fd.STYLE_KEYS) + ["dark", "ink", "body_bottom", "row_fill", "aspect", "right_align"]}
        rgb = [p["f"]["title_rgb"] for p in ps if p["f"]["title_rgb"]]
        out["title_rgb"] = [median(c[i] for c in rgb) for i in range(3)] if rgb else None
        pal = [p["f"]["palette"] for p in ps if sum(p["f"]["palette"])]
        out["palette"] = [sum(c[i] for c in pal) / len(pal) for i in range(24)] if pal else [0.0] * 24
        return out

    def fdiff(a, b, k):
        if k == "title_rgb":
            return None if not (a[k] and b[k]) else sum((x - y) ** 2 for x, y in zip(a[k], b[k])) ** .5 / 441.67 / .25
        if k == "palette":
            return sum(abs(x - y) for x, y in zip(a[k], b[k])) / 2
        sc = S.get(k) or {"dark": .05, "ink": .05, "body_bottom": .05, "row_fill": .1, "right_align": .1, "aspect": .03}[k]
        return abs(a[k] - b[k]) / sc
    fair = {b: med_profile([p for p in ps if not p["boiler"]]) for b, ps in d2.items()
            if sum(1 for p in ps if not p["boiler"]) >= 8}
    earn = {b: med_profile([p for p in d1[b] if not p["boiler"]]) for b in D3}
    keys = list(fd.STYLE_KEYS) + ["title_rgb", "palette", "dark", "ink", "body_bottom", "row_fill", "aspect"]
    reuse = {}
    for k in keys:
        base = [fdiff(fair[x], fair[y], k) for x, y in itertools.combinations(sorted(fair), 2)]
        base = median([v for v in base if v is not None and v == v])
        per = {b: fdiff(earn[b], fair[D3[b]], k) for b in D3 if D3[b] in fair}
        reuse[k] = {"cross_bank_fairness": base, "same_bank_earn_vs_fair": per,
                    "closer_than_cross": sum(1 for v in per.values() if v is not None and v < base), "of": len(per)}
    # page-level: does the bank's earnings deck pick its own fairness pages out of the pool?
    ident = {}
    epages = {b: [p for p in d1[b] if not p["boiler"]][::6] for b in D3}
    for b, fb in D3.items():
        fpages = [p for p in d2.get(fb, []) if not p["boiler"]][:40]
        if not fpages:
            continue
        own = [median(sdist(p["f"], q["f"], S) for q in epages[b]) for p in fpages]
        other = [median(sdist(p["f"], q["f"], S) for q in epages[o]) for o in D3 if o != b for p in fpages]
        ident[b] = {"fair_pages": len(fpages), "auc_own_deck_vs_other_decks": fd.auc(own, other),
                    "median_own": median(own), "median_other": median(other)}
    res["d3_reuse"], res["d3_ident"], res["d3_profiles"] = reuse, ident, {"earn": earn, "fair": fair}
    (OUT / "results.json").write_text(json.dumps(res, indent=1, default=str))
    print("written", OUT / "results.json")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["extract", "analyse"])
    ap.add_argument("--corpus", type=Path)
    a = ap.parse_args()
    extract(a.corpus) if a.cmd == "extract" else analyse()
