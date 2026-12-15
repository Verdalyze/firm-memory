"""Office robustness study (docs/research/2026-12-20-office-robustness.md).

  python -I scripts/office_robustness.py manifest CORPUS_ROOT > docs/research/office-robustness-manifest.tsv
  python -I scripts/office_robustness.py run CORPUS_ROOT MANIFEST > results.jsonl
  python -I scripts/office_robustness.py summary results.jsonl

Files are untrusted data: each is read in its own `python -I` subprocess with a hard timeout; nothing in the corpus
is executed. The detectors below inspect zip parts directly and share no code with the readers.
"""
import hashlib
import json
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

DIRS = ("test-data/slideshow", "test-data/document", "test-data/spreadsheet")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
HARD_TIMEOUT = 60
LIMIT_S = 10.0
ACCOUNT_PARTS = re.compile(r"^(word/people\.xml|xl/persons/.*\.xml|ppt/authors\.xml|ppt/commentAuthors\.xml)$")
META_PARTS = re.compile(r"^(docProps/.*\.xml|word/people\.xml|xl/persons/.*\.xml|ppt/authors\.xml|ppt/commentAuthors\.xml"
                        r"|word/comments.*\.xml|xl/comments.*\.xml|xl/threadedComments/.*\.xml|ppt/comments/.*\.xml)$")


def _local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _parse(z, name):
    try:
        return ET.fromstring(z.read(name))
    except Exception:
        return None


def detect(path):
    """Independent ground truth from zip parts: features present and emails held in metadata."""
    out = {"comments": False, "tracked": False, "account_emails": [], "meta_emails": []}
    try:
        z = zipfile.ZipFile(path)
        names = z.namelist()
    except Exception:
        return out
    acct, meta = set(), set()
    for n in names:
        if not META_PARTS.match(n) and not n.startswith("word/document"):
            continue
        root = _parse(z, n)
        if root is None:
            continue
        for el in root.iter():
            ln = _local(el.tag)
            if META_PARTS.match(n):
                for k, v in el.attrib.items():  # userId, providerId, author, initials, name ...
                    (acct if ACCOUNT_PARTS.match(n) else meta).update(EMAIL.findall(v))
                if n.startswith("docProps/") and el.text:
                    meta.update(EMAIL.findall(el.text))
                if n.startswith("xl/comments") and ln == "author" and el.text:
                    meta.update(EMAIL.findall(el.text))
            if n.startswith("word/document") and ln in ("ins", "del", "moveFrom", "moveTo"):
                for k, v in el.attrib.items():
                    if _local(k) == "author":
                        meta.update(EMAIL.findall(v))
                if any(_local(t.tag) in ("t", "delText") and (t.text or "").strip() for t in el.iter()):
                    out["tracked"] = n == "word/document.xml" or out["tracked"]
            if ln == "cm" and n.startswith("ppt/comments/"):
                out["comments"] = True
            if ln == "comment" and n == "word/comments.xml":
                out["comments"] = True
            if ln == "comment" and n.startswith("xl/comments"):
                aid = int(el.get("authorId") or 0)
                authors = [a.text or "" for a in root.iter() if _local(a.tag) == "author"]
                if not (aid < len(authors) and authors[aid].startswith("tc=")):
                    out["comments"] = True
            if ln == "threadedComment" and n.startswith("xl/threadedComments/"):
                out["comments"] = True
    out["account_emails"], out["meta_emails"] = sorted(acct), sorted(meta | acct)
    return out


def one(path):
    """Worker: read one file, print one JSON line."""
    from firm_memory import office, versions
    rec = {"error": None, "error_type": None}
    t = time.perf_counter()
    try:
        r = office.read_office(path)
    except ValueError as e:
        r, rec["error_type"], rec["error"] = None, "ValueError", str(e)[:300]
    except BaseException as e:  # H1: anything else is a crash
        r, rec["error_type"], rec["error"] = None, type(e).__name__, str(e)[:300]
    rec["seconds"] = round(time.perf_counter() - t, 4)
    if r is not None:
        dump = json.dumps(r, default=str)
        ident = [r["props"].get(k) for k in r["props"]] + [c.get(k) for c in r["comments"] for k in ("author", "initials")] \
            + [v.get("author") for v in r.get("revisions", [])]
        rec.update(n_units=len(r["slides"]), n_comments=len(r["comments"]), n_revisions=len(r.get("revisions", [])),
                   n_text_units=sum(bool(s["text"].strip()) for s in r["slides"]),
                   dump_emails=sorted(set(EMAIL.findall(dump))),
                   ident_emails=sorted({e for v in ident if isinstance(v, str) for e in EMAIL.findall(v)}))
        try:  # H5: versions.py on real shapes
            rec["self_diff"] = len(versions.diff_versions(r, r, "m", "d"))
            rec["diff_error"] = None
        except BaseException as e:
            rec["self_diff"], rec["diff_error"] = None, f"{type(e).__name__}: {str(e)[:200]}"
    print(json.dumps(rec))


def manifest(root):
    root = Path(root)
    head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    print(f"# source: https://github.com/apache/poi @ {head} (Apache-2.0)\npath\tsha256\tbytes")
    for d in DIRS:
        for p in sorted((root / d).rglob("*")):
            if p.is_file() and p.suffix.lower() in (".pptx", ".docx", ".xlsx"):
                print(f"{p.relative_to(root)}\t{hashlib.sha256(p.read_bytes()).hexdigest()}\t{p.stat().st_size}")


def run(root, man):
    root = Path(root)
    for line in Path(man).read_text().splitlines()[2:]:
        rel, sha, _ = line.split("\t")
        p = root / rel
        assert hashlib.sha256(p.read_bytes()).hexdigest() == sha, rel
        rec = {"path": rel, "kind": p.suffix.lower()[1:]}
        try:
            res = subprocess.run([sys.executable, "-I", __file__, "one", str(p)], capture_output=True, text=True,
                                 timeout=HARD_TIMEOUT)
            rec.update(json.loads(res.stdout.strip().splitlines()[-1]) if res.stdout.strip() else
                       {"error_type": "WorkerDied", "error": res.stderr[-300:]})
        except subprocess.TimeoutExpired:
            rec.update(error_type="Timeout", error=f">{HARD_TIMEOUT}s", seconds=HARD_TIMEOUT)
        rec["truth"] = detect(p)
        print(json.dumps(rec), flush=True)


def summary(path):
    recs = [json.loads(l) for l in Path(path).read_text().splitlines()]
    kinds = ("pptx", "docx", "xlsx")
    ok = [r for r in recs if r["error_type"] is None]
    print("files by kind:", {k: sum(r["kind"] == k for r in recs) for k in kinds})
    print("read ok by kind:", {k: sum(r["kind"] == k for r in ok) for k in kinds})
    crash = [r for r in recs if r["error_type"] not in (None, "ValueError")]
    print(f"\nH1 crashes (non-ValueError): {len(crash)}")
    for r in crash:
        print(f"  {r['path']}: {r['error_type']}: {r['error'][:160]}")
    acct = [(r["path"], e) for r in ok for e in r["truth"]["account_emails"] if e in r["dump_emails"]]
    ident = [(r["path"], r["ident_emails"]) for r in ok if r["ident_emails"]]
    print(f"\nH2a account emails in output: {len(acct)}  (files with account emails in parts: "
          f"{sum(bool(r['truth']['account_emails']) for r in recs)})")
    for a in acct:
        print("  ", a[0])
    print(f"H2b files with an email in an identity field: {len(ident)}  (files with any metadata email: "
          f"{sum(bool(r['truth']['meta_emails']) for r in recs)})")
    for a in ident:
        print("  ", a[0], len(a[1]), "address(es)")
    for feat, field in (("comments", "n_comments"), ("tracked", "n_revisions")):
        flagged = [r for r in recs if r["truth"][feat]]
        fl_ok = [r for r in flagged if r["error_type"] is None]
        miss = [r for r in fl_ok if not r[field]]
        print(f"\nH3 {feat}: flagged {len(flagged)}, readable {len(fl_ok)}, reader returned >=1 in "
              f"{len(fl_ok) - len(miss)}; misses {len(miss)}")
        for r in miss:
            print("  miss", r["path"])
    secs = sorted(r.get("seconds", 0) for r in recs)
    slow = [r for r in recs if r.get("seconds", 0) > LIMIT_S]
    print(f"\nH4 runtime: median {secs[len(secs) // 2]:.3f}s, p95 {secs[int(len(secs) * .95)]:.3f}s, "
          f"max {secs[-1]:.3f}s; over {LIMIT_S}s: {len(slow)}")
    for r in slow:
        print(f"  {r['path']}: {r.get('seconds')}s")
    bad = [r for r in ok if r.get("diff_error") or r.get("self_diff")]
    print(f"\nH5 self-diff non-empty or raising: {len(bad)}")
    for r in bad:
        print(f"  {r['path']}: {r.get('diff_error') or r['self_diff']}")
    print("\nE1 readable files with >=1 non-empty unit:", {k: f"{sum(r['kind'] == k and r['n_text_units'] > 0 for r in ok)}"
                                                        f"/{sum(r['kind'] == k for r in ok)}" for k in kinds})
    errs = {}
    for r in recs:
        if r["error_type"] == "ValueError":
            key = re.sub(r"^not a readable \.\w+: .*?: ", "", r["error"])[:60]
            errs[key] = errs.get(key, 0) + 1
    print("E2 ValueError causes:", sorted(errs.items(), key=lambda x: -x[1])[:15])


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    {"manifest": manifest, "run": run, "summary": summary, "one": one}[cmd](*args)
