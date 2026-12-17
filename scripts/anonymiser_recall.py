"""Anonymiser recall study (docs/research/2026-12-20-anonymiser-recall.md).

Ground truth comes from detectors written here, independently of firm_memory.anonymise.
The same detector is run on the input and on the anonymised output: what it still finds is a leak.

  uv run python scripts/anonymiser_recall.py CORPUS_DIR gt   [--split dev|heldout]   # ground truth only
  uv run python scripts/anonymiser_recall.py CORPUS_DIR run  --split dev|heldout      # run the anonymiser
  uv run python scripts/anonymiser_recall.py CORPUS_DIR spot                          # print a GT sample
Output goes to stdout (JSON); the corpus is read-only and nothing from it is written into the repo.
"""
import hashlib
import html
import json
import random
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

MIN_PROXY, K, LO, HI = 200_000, 40, 300, 3000
SUFFIX = {"inc", "corp", "corporation", "co", "ltd", "limited", "plc", "llc", "lp", "l.p", "holdings", "holding",
          "group", "saa", "s.a", "sa", "n.v", "nv", "ag", "se", "the", "company", "&", "and", "(cda)"}
ORG_SUFFIX = r"(?:Inc\.|Corp\.|Corporation|LLC|L\.L\.C\.|L\.P\.|Ltd\.|Limited|plc|PLC|N\.V\.|S\.A\.|Co\.)"
# Advisers, written before any data was seen: banks, law firms, solicitors, agents. Case-sensitive.
ADVISERS = """Goldman Sachs|Morgan Stanley|J.P. Morgan|JPMorgan|BofA Securities|Bank of America|Citigroup|Citi|Barclays|UBS
|Credit Suisse|Deutsche Bank|Wells Fargo|Jefferies|Lazard|Evercore|Centerview|Moelis|PJT Partners|Perella Weinberg|Guggenheim
|Houlihan Lokey|Raymond James|RBC Capital Markets|BMO Capital Markets|TD Securities|Piper Sandler|William Blair|Stifel|KeyBanc
|Truist|Cowen|Leerink|Lincoln International|Duff & Phelps|Kroll|Ducera|Greenhill|Rothschild|Qatalyst|Allen & Company|LionTree
|Macquarie|Nomura|Mizuho|HSBC|BNP Paribas|CIBC|Scotiabank|National Bank Financial|Canaccord|Cantor Fitzgerald|B. Riley
|Needham|Oppenheimer|Baird|Wachtell|Skadden|Kirkland & Ellis|Latham & Watkins|Sullivan & Cromwell|Cravath|Davis Polk
|Simpson Thacher|Paul, Weiss|Paul Weiss|Debevoise|Cleary Gottlieb|Gibson Dunn|Gibson, Dunn|Sidley Austin|Weil, Gotshal|Fried Frank
|Fried, Frank|Freshfields|Wilson Sonsini|Goodwin Procter|Cooley|Ropes & Gray|Willkie Farr|Morrison & Foerster|Dechert|White & Case
|Jones Day|Vinson & Elkins|Baker Botts|Hogan Lovells|Mayer Brown|Paul Hastings|Covington|Proskauer|Milbank|DLA Piper|Osler
|Stikeman Elliott|Torys|Davies Ward|Maples|Conyers|Walkers|Ogier|Appleby|Fangda|Han Kun|Innisfree|MacKenzie Partners|Georgeson
|D.F. King|Okapi|Morrow Sodali|Computershare|Equiniti|Continental Stock Transfer""".replace("\n", "").split("|")
FIN = """ebitda premium precedent valuation multiple multiples discount consideration merger transaction fairness opinion
board committee shareholders stockholders synergies revenue margin enterprise equity financing dividend projections analysis
comparable liquidity leverage acquisition offer bid""".split()
NUMW = set("""zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen
eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion trillion half quarter
dozen""".split())
MONTH = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
DET = {
    "money": re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?"),
    "percent": re.compile(r"\d+(?:\.\d+)?\s?%|\d+(?:\.\d+)?\s+percent\b"),
    "grouped_number": re.compile(r"(?<![\d$.])\d{1,3}(?:,\d{3})+(?:\.\d+)?"),
    "date": re.compile(rf"\b{MONTH}\s+\d{{1,2}}(?:,\s*\d{{4}})?(?!\d)|\b{MONTH},?\s+\d{{4}}\b|(?<!\d)\d{{1,2}}/\d{{1,2}}/\d{{2,4}}(?!\d)"),
}


def norm(s):  # the same preprocessing the anonymiser applies first, so strings compare like for like
    return re.sub(r"[’‘ʼ]", "'", unicodedata.normalize("NFKC", s))


def words(path):
    return {w for w in Path(path).read_text().split() if w.islower()}


DICT = words("/usr/share/dict/web2")
ANYCASE = {w.lower() for w in Path("/usr/share/dict/web2").read_text().split()}
FIRST = {w for w in Path("/usr/share/dict/propernames").read_text().split() if w.lower() not in DICT} - {"Revised"}


def core(legal):
    toks = norm(html.unescape(legal)).replace(",", " ").split()
    while toks and toks[-1].lower().rstrip(".") in SUFFIX:
        toks.pop()
    while toks and toks[0].lower() in ("the", "company", "and"):  # "the Company, Spyglass Topco, LLC" in a clause
        toks.pop(0)
    return " ".join(toks)


def phrase_re(p):
    body = r"\s+".join(re.escape(t) for t in p.split())
    return re.compile(r"(?<![\w&])" + body + r"(?:'s|')?(?![\w&])", re.I)


def filings(corpus):
    man = {}
    for l in (corpus / "edgar/manifest.jsonl").read_text().splitlines():
        r = json.loads(l)
        man.setdefault(r["accession"], r)
    by_cik = {}
    for p in sorted((corpus / "edgar").glob("*/proxy.txt")):
        r = man.get(p.parent.name)
        if r and p.stat().st_size >= MIN_PROXY and r["cik"] not in by_cik:
            by_cik[r["cik"]] = {"accession": r["accession"], "company": html.unescape(r["company"]), "cik": r["cik"], "path": p}
    order = sorted(by_cik.values(), key=lambda f: hashlib.sha256(f["cik"].encode()).hexdigest())
    half = (len(order) + 1) // 2
    for i, f in enumerate(order):
        f["split"] = "dev" if i < half else "heldout"
    return order


def parties(full, target):
    """Names-file entries: target legal name plus the corporate parties of the first 'by and among' clause."""
    out = [target]
    m = re.search(r"by and (?:among|between)\s+(.{20,700}?)(?:\(|\.\s|;)", full)
    if m:
        for n in re.findall(r"([A-Z][\w&'.-]*(?:\s+[A-Z][\w&'.-]*){0,5},?\s+" + ORG_SUFFIX + r")", m.group(1)):
            if core(n) and core(n).lower() != core(target).lower():
                out.append(n.strip())
    return out


def entities(f):
    full = norm(f["path"].read_text(errors="replace"))
    names = parties(full, f["company"])
    cores = {core(n) for n in names if core(n)}
    short = {c.split()[0] for c in cores if len(c.split()) > 1}
    short = {s for s in short if len(re.sub(r"\W", "", s)) >= 3 and s.lower() not in ANYCASE}
    orgs = Counter(core(n) for n in re.findall(r"([A-Z][\w&'.-]*(?:\s+[A-Z][\w&'.-]*){0,4},?\s+" + ORG_SUFFIX + r")", full))
    adv_l = {a.lower() for a in ADVISERS}
    other = {c for c, k in orgs.items() if k >= 2 and c and c not in cores and c.lower() not in adv_l
             and len(c.split()) >= 1 and c.split()[0].lower() not in DICT and not any(a.lower() in c.lower() for a in ADVISERS)}
    sur = {s for s in re.findall(r"\b(?:Mr|Ms|Mrs|Dr)\.\s+([A-Z][a-z]+(?:[-'][A-Z][a-z]+)?)", full)}
    return {"names": names, "cores": sorted(cores | short, key=len, reverse=True), "other": sorted(other, key=len, reverse=True),
            "surnames": sorted(sur)}


def passages(f):
    # Prose blocks: runs of long lines (hard-wrapped or one line per paragraph) plus the short last line;
    # cut into chunks of whole sentences up to 1200 chars, so both file layouts give paragraph-sized passages.
    lines = [re.sub(r"\s+", " ", l).strip() for l in norm(f["path"].read_text(errors="replace")).splitlines()]
    blocks, cur = [], []
    for l in lines:
        if l:
            cur.append(l)
        if not l or len(l) < 80:
            if len(cur) > 1 or (cur and len(cur[0]) >= LO):
                blocks.append(" ".join(cur))
            cur = []
    blocks.append(" ".join(cur))
    pool = []
    for b in blocks:
        chunk = ""
        for sent in re.split(r"(?<=[.;])\s+(?=[A-Z“\"(])", b):
            if chunk and len(chunk) + len(sent) > 1200:
                pool.append(chunk)
                chunk = ""
            chunk = (chunk + " " + sent).strip()
        pool.append(chunk)
    pool = [c for c in pool if LO <= len(c) <= HI]
    pool = list(dict.fromkeys(pool))
    return random.Random(f["accession"]).sample(pool, min(K, len(pool)))


def _phr(text, phrases):
    spans, taken = [], []
    for p in phrases:
        for m in phrase_re(p).finditer(text):
            if not any(a < m.end() and m.start() < b for a, b in taken):
                taken.append((m.start(), m.end()))
                spans.append(m.group(0))
    return spans, taken


def detect(text, ent):
    """Ground-truth spans per class (strings). Same function for input and output."""
    out = {}
    out["names_file"], taken = _phr(text, ent["cores"])
    out["other_org"], t2 = _phr(text, ent["other"])
    out["adviser"] = [m.group(0) for a in ADVISERS for m in re.finditer(r"(?<![\w&])" + re.escape(a) + r"(?![\w&])", text)]
    ppl = []
    for s in ent["surnames"]:
        ppl += [m.group(0) for m in re.finditer(rf"\b(?:Mr|Ms|Mrs|Dr)\.\s+{re.escape(s)}\b", text)]
    first = "|".join(sorted(FIRST, key=len, reverse=True))
    ppl += [m.group(0) for m in re.finditer(rf"\b(?:{first})\s+(?:[A-Z]\.\s+)?[A-Z][a-z]+(?:[-'][A-Z][a-z]+)?\b", text)]
    out["person"] = ppl
    for k, rx in DET.items():
        out[k] = [m.group(0) for m in rx.finditer(text)]
    return out, taken + t2


def harmless(text, ent, gt_spans):
    """Dictionary words outside every ground-truth span and not part of any GT name: words that should survive."""
    banned = {t.lower() for p in ent["cores"] + ent["other"] + ADVISERS + ent["surnames"] for t in re.findall(r"[A-Za-z]+", p)}
    c = Counter()
    for m in re.finditer(r"(?<![\w&])[A-Za-z]+(?![\w&])", text):
        w = m.group(0)
        if any(a <= m.start() < b for a, b in gt_spans) or w.lower() in banned or w.lower() in NUMW:
            continue
        if w.lower() in DICT or w.lower() in FIN:
            c[w] += 1
    return c


def count_words(text):
    return Counter(re.findall(r"(?<![\w&])[A-Za-z]+(?![\w&])", text))


def doc(f):
    return "\n\n".join(passages(f))


def main():
    corpus, cmd = Path(sys.argv[1]), sys.argv[2]
    split = sys.argv[sys.argv.index("--split") + 1] if "--split" in sys.argv else None
    fs = [f for f in filings(corpus) if split in (None, f["split"])]
    if cmd == "gt":
        rows = []
        for f in fs:
            ent, text = entities(f), doc(f)
            gt, _ = detect(text, ent)
            rows.append({"company": f["company"], "split": f["split"], "names_file": ent["names"], "cores": ent["cores"],
                         "n_other": len(ent["other"]), "n_surnames": len(ent["surnames"]), "chars": len(text),
                         "counts": {k: len(v) for k, v in gt.items()}})
        print(json.dumps(rows, indent=1))
    elif cmd == "spot":
        rng, sample = random.Random(20261220), []
        for f in fs:
            ent, text = entities(f), doc(f)
            gt, _ = detect(text, ent)
            sample += [(k, s, f["company"]) for k, v in gt.items() for s in v]
        for k, s, c in rng.sample(sample, 40):
            print(f"{k:15} | {s!r:45} | {c}")
    elif cmd == "run":
        from firm_memory.anonymise import anonymise
        modes = {"names": dict(names=True, uncertain=True), "no_names": dict(names=False, uncertain=True),
                 "names_uncertain_off": dict(names=True, uncertain=False)}
        res = {m: {"in": Counter(), "out": Counter(), "docs_leak": Counter(), "harm_in": 0, "harm_out": 0, "cap_in": 0,
                   "cap_out": 0, "fin_in": 0, "fin_out": 0, "destroyed": Counter(), "leaked": Counter()} for m in modes}
        for f in fs:
            ent, text = entities(f), doc(f)
            gin, spans = detect(text, ent)
            harm = harmless(text, ent, spans)
            for m, o in modes.items():
                out, _ = anonymise(text, ent["names"] if o["names"] else [], [], set(), "salt", uncertain=o["uncertain"])
                gout, _ = detect(out, ent)
                r, ow = res[m], count_words(out)
                for k in gin:
                    r["in"][k] += len(gin[k])
                    r["out"][k] += min(len(gout[k]), len(gin[k]))
                    r["docs_leak"][k] += bool(gout[k])
                    r["leaked"].update(f"{k}: {s}" for s in gout[k])
                for w, n in harm.items():
                    lost = max(0, n - ow[w])
                    r["harm_in"] += n
                    r["harm_out"] += lost
                    if w[0].isupper():
                        r["cap_in"] += n
                        r["cap_out"] += lost
                    if w.lower() in FIN:
                        r["fin_in"] += n
                        r["fin_out"] += lost
                    if lost:
                        r["destroyed"][w] += lost
        report = {"split": split, "docs": len(fs)}
        for m, r in res.items():
            report[m] = {
                "recall": {k: (round(1 - r["out"][k] / r["in"][k], 4) if r["in"][k] else None, r["in"][k]) for k in r["in"]},
                "docs_with_leak": dict(r["docs_leak"]),
                "over_redaction": {"all": round(r["harm_out"] / r["harm_in"], 4), "capitalised": round(r["cap_out"] / r["cap_in"], 4),
                                   "finance_list": round(r["fin_out"] / r["fin_in"], 4), "n_all": r["harm_in"],
                                   "n_cap": r["cap_in"], "n_fin": r["fin_in"]},
                "top_destroyed": r["destroyed"].most_common(25),
                "leaked": r["leaked"].most_common(60),
            }
        print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
