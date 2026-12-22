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


_PROJ_HEAD = re.compile(r"(?i)prospective financial information|projected financial information|projections|forecasts")
_CANON = re.compile(r"(?i)prospective financial information|projected financial information|^certain\b|"
                    r"financial (projections|forecasts)")
_PROJ_END = re.compile(r"(?i)^(opinions? of|interests of|background of|reasons for|financing\b|material u\.s\.|regulatory "
                       r"approvals|appraisal rights|the merger agreement|recommendation of|summary of .*financial analys|"
                       r"[A-Z][\w ,&’'/()-]{0,80}\b(Analysis|Analyses)$)")
_CELL = re.compile(r"(?i)^(\$|—|–|-|n\.?[am]\.?|nm|[$€£]?\s?\(?[$€£]?-?\d[\d,]*(\.\d+)?\)?\s?(%|x|bps|k|mm|m|bn)?|(fy|cy|q[1-4])?\s?"
                   r"20\d\d\s?[eapb]?(\(\d+\))?|year \d{1,2})$")


_YEAR = re.compile(r"(?i)^(((fy|cy|h[12]|q[1-4])\s?)?20\d\d\s?[eapb]?(\(\d+\))?|year \d{1,2})$")


def _head(ln):
    return next((t.strip() for t in ln.split("\t") if t.strip()), "")


def _tokens(lines):
    for ln in lines:
        for tok in ln.split("\t"):
            if tok.strip():
                yield tok.strip()


def _titled(h):  # a heading, not a sentence that mentions projections: most longer words are capitalised
    words = [w for w in re.findall(r"[A-Za-z][\w’'-]*", h) if len(w) > 3]
    return sum(w[0].isupper() for w in words) * 2 >= len(words)


def _rows(lines):
    """Re-joins a table that html_to_text split into one cell per line: a text token opens a row, cells extend it."""
    rows = []
    for tok in _tokens(lines):
        if tok == ")" and rows and len(rows[-1]) > 1:  # "(249" and ")" split over two lines
            rows[-1][-1] += ")"
        elif _CELL.match(tok) and rows:
            if tok != "$":
                rows[-1].append(tok)
        else:
            rows.append([tok])
    return rows


def _section(lines, i):
    out, cells, quiet = [_head(lines[i])], 0, 0
    for ln in lines[i + 1:]:
        h = _head(ln)
        if len(h) <= 90 and not h.endswith((".", ",", ";")) and _titled(h) and _PROJ_END.match(h):  # heading, not prose
            break
        n = sum(1 for t in _tokens([ln]) if _CELL.match(t) and t != "$")
        cells, quiet = cells + n, 0 if n else quiet + 1
        if quiet > (250 if cells else 400):
            break
        out.append(ln)
    return out

def _score(sec):  # numeric cells in tables whose header row runs across years; analysis tables score nothing
    got, in_years = 0, False
    for r in _rows(sec[1:]):
        years = sum(bool(_YEAR.match(c)) for c in r)
        if years >= 3:
            in_years = True
        elif len(r) == 1 and len(r[0]) > 100:
            in_years = False
        elif in_years:
            got += len(r) - 1
    return got


def projections(text: str, limit: int = 12000) -> str:
    """The management projections section ("Certain Unaudited Prospective Financial Information", "Financial
    Projections", "Forecasts", ...) with its tables rebuilt as "label | cell | cell" rows, at most `limit` characters.
    Of all heading lines that name it, the one followed by the most table cells wins, so the table of contents loses.
    Empty string when no such section has a table."""
    lines = text.splitlines()
    heads = [i for i, ln in enumerate(lines) if (h := _head(ln)) and len(h) <= 90
             and _PROJ_HEAD.search(h) and h[0].isupper() and not re.search(r"[.;,:“”\"]$|^[“\"]", h) and _titled(h)]

    best, best_key = None, (0, False)
    for i in heads:  # ties go to the standard caption over a table label that happens to name projections
        sec = _section(lines, i)
        if (key := (_score(sec), bool(_CANON.search(sec[0])))) > best_key:
            best, best_key = sec, key
    best_cells = best_key[0]
    if not best or best_cells < 6:
        return ""
    out, size = [], 0
    for r in _rows(best[1:]):
        if len(r) == 1 and len(r[0]) > 100:  # prose: drop boilerplate, keep the start of lines that carry figures
            if not re.search(r"\$\s?\d|\d\s?%", r[0]):
                continue
            if len(r[0]) > 300:
                r = [r[0][:300].rsplit(" ", 1)[0] + " …"]
        row = " | ".join(r)
        if size + len(row) + 1 > limit - len(best[0]) - 1:
            break
        out.append(row)
        size += len(row) + 1
    return "\n".join([_head(best[0])] + out)
