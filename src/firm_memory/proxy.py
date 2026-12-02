"""Fetch the proxy statement (or tender circular) that holds each deal's facts, as plain text."""
import html as htmllib
import json
import re
import sys
from pathlib import Path
from typing import Callable

from .harvest import atomic_write

PROXY_FORMS = ("DEFM14A", "DEFM14C", "PRER14A", "PRER14C", "PREM14A", "PREM14C")
SUBMISSIONS = "https://data.sec.gov/submissions/CIK{cik:0>10}.json"
ARCHIVE = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}"


def pick_proxy(submissions: dict, after: str) -> tuple[str, str] | None:
    """(accession, primaryDocument) of the newest proxy filed on or after `after`; DEF beats PRER beats PREM on a tie."""
    r = submissions["filings"]["recent"]
    rows = [(d, -(PROXY_FORMS.index(f) // 2), a, p) for f, d, a, p in
            zip(r["form"], r["filingDate"], r["accessionNumber"], r["primaryDocument"])
            if f in PROXY_FORMS and d >= after]
    if not rows:  # a plain DEF 14A (e.g. Tile Shop) only counts when no merger-proxy form exists
        rows = [(d, 0, a, p) for f, d, a, p in zip(r["form"], r["filingDate"], r["accessionNumber"], r["primaryDocument"])
                if f == "DEF 14A" and d >= after]
        if rows:  # the merger proxy follows the deal; a later DEF 14A is an annual-meeting proxy
            _, _, acc, doc = min(rows)
            return acc, doc
    if not rows:
        return None
    _, _, acc, doc = max(rows)
    return acc, doc


def _decode(b: bytes) -> str:
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return b.decode("cp1252", errors="replace")


def html_to_text(html: str) -> str:
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", "", html)
    t = re.sub(r"(?i)</(p|div|tr)>|<br\s*/?>", "\n", t)
    t = re.sub(r"(?i)</td>", "\t", t)
    t = htmllib.unescape(re.sub(r"<[^>]+>", "", t))
    t = t.replace("\xa0", " ").replace("​", "")
    return re.sub(r"\n\s*\n+", "\n", t).strip()


def cut_section(text: str, start: str, end: str) -> str:
    """Longest span from a `start` to the next `end`; the table of contents gives a short one, the body the long one."""
    spans = []
    for m in re.finditer(re.escape(start), text):
        e = text.find(end, m.end())
        if e != -1:
            spans.append(text[m.start():e])
    if not spans:
        raise ValueError(f"section {start!r} .. {end!r} not found")
    return max(spans, key=len)


def _fallback(fetch: Callable[[str], bytes], cik: str, acc: str) -> tuple[str, bytes, str] | None:
    """Largest (a)(1)/(a)(2) exhibit of the filing, for deals with no separate proxy (tender offers)."""
    base = ARCHIVE.format(cik=cik, acc=acc.replace("-", ""))
    index = fetch(f"{base}/{acc}-index.htm").decode("latin1")
    # parse_filing_index only returns (c) exhibits, so read the same rows for (a)(1)/(a)(2) here.
    rows = re.findall(r'<td scope="row"><a href="([^"]+)">[^<]*</a></td>\s*<td scope="row">([^<]*)</td>', index, re.S)
    docs = [(f"{base}/{h.rsplit('/', 1)[-1]}", t) for h, t in rows if re.search(r"\(a\)\((1|2)\)", t, re.I)]
    got = [(u, fetch(u), t.strip()) for u, t in docs]
    return max(got, key=lambda g: len(g[1])) if got else None


def _fallback_13e3(fetch: Callable[[str], bytes], subs: dict, cik: str, acc: str, after: str) -> tuple[str, bytes, str] | None:
    """Foreign issuers: the proxy is an (a)(1)/(a)(2) exhibit of the latest SC 13E3[/A], else the largest such primary document."""
    r = subs["filings"]["recent"]
    cands = sorted(((d, a, p, f) for f, d, a, p in zip(r["form"], r["filingDate"], r["accessionNumber"], r["primaryDocument"])
                    if f.startswith("SC 13E3") and d >= after), reverse=True)
    if acc not in [c[1] for c in cands]:
        cands.append((after, acc, "", "SC 13E3"))
    for _, a, _, f in cands:
        found = _fallback(fetch, cik, a)
        if found:
            return found[0], found[1], f"{f} {found[2]}"
    docs = [(f"{ARCHIVE.format(cik=cik, acc=a.replace('-', ''))}/{p}", f) for _, a, p, f in cands if p]
    got = [(u, fetch(u), f) for u, f in docs]
    return max(got, key=lambda g: len(g[1])) if got else None


def fetch_proxy(root: Path, deals: int | None, fetch: Callable[[str], bytes]) -> int:
    out = Path(root) / "edgar"
    rows = {r["accession"]: r for r in map(json.loads, (out / "manifest.jsonl").read_text().splitlines())}
    newest = sorted(rows.values(), key=lambda r: r["date"], reverse=True)[:deals]
    saved = 0
    for r in newest:
        acc, folder = r["accession"], out / r["accession"]
        if (folder / "proxy.txt").exists():
            continue
        try:
            subs = json.loads(fetch(SUBMISSIONS.format(cik=r["cik"])))
            pick = pick_proxy(subs, r["date"])
            if pick:
                pacc, doc = pick
                url = f"{ARCHIVE.format(cik=r['cik'], acc=pacc.replace('-', ''))}/{doc}"
                body = fetch(url)
                form = next(f for f, a in zip(subs["filings"]["recent"]["form"], subs["filings"]["recent"]["accessionNumber"]) if a == pacc)
            else:
                found = _fallback_13e3(fetch, subs, r["cik"], acc, r["date"])
                if not found:
                    continue
                url, body, form = found
        except (OSError, ValueError) as e:  # HTTP/network error or bad submissions JSON for one deal must not stop the batch
            print(f"proxy: {acc}: {e}", file=sys.stderr)
            continue
        folder.mkdir(parents=True, exist_ok=True)
        atomic_write(folder / "proxy.txt", html_to_text(_decode(body)).encode())
        atomic_write(folder / "proxy.json", json.dumps({"url": url, "form": form, "accession": acc}).encode())
        saved += 1
    return saved
