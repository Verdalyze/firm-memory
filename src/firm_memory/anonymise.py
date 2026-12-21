"""Local, stdlib-only anonymiser. Fails closed: whatever is not known to be safe is redacted."""
import hashlib
import os
import re
import secrets
import unicodedata
from pathlib import Path

# Common words that start sentences and titles; they keep fail-closed redaction readable.
_COMMON = """mr mrs ms dr sir madam a an as at by for from in into of on to up with we our they it this that these those
there here when where while what which who why how if then than so but or nor not no yes all any each every both few many
more most other some such only own same too very can will would should could may might must shall do does did done has
have had having is are was were be been being get got make made take taken give given show shows shown use used using
add added adds remove removed cut cuts move moved change changed changes keep kept set put sold buy bought sell sells
increase increased decrease decreased grew grow grows fell rise rose higher lower strong weak new old key main next last
first second third final total net gross based assumes assumed includes including excludes excluding reflects reflecting
represents implied implies illustrative estimated expected proposed current prior please see refer note notes""".split()

FINANCE_WORDS = frozenset("""
a an and as at see all each by for from in into of on or the to via vs with we our their its this that these those is are was were be
revenue revenues sales margin margins board committee transaction transactions valuation analysis summary overview selected
precedent precedents premium consideration share shares price prices company companies management case cases projections
projection source sources note notes confidential draft preliminary appendix agenda contents section page slide slides
executive highlights key findings recommendation recommendations next steps discussion materials presentation update
strategic strategy financial financials performance results operating operational income net gross profit loss cost costs
expense expenses cash flow flows capital debt equity leverage liquidity balance sheet statement assets liabilities
enterprise value multiple multiples comparable comparables trading peers peer benchmark benchmarks market markets
industry sector growth historical forecast forecasts budget plan plans scenario scenarios sensitivity assumptions
discount rate terminal exit entry offer bid bidder buyer seller target acquirer acquisition merger divestiture disposal
sale purchase deal deals process timeline timetable milestones risk risks mitigation opportunity opportunities synergies
integration due diligence legal tax regulatory compliance governance shareholder shareholders stakeholders investor
investors sponsor sponsors lender lenders financing facility term loan notes bonds dividend dividends buyback
total average median mean high low base upside downside actual actuals estimate estimates budgeted year years quarter
quarters month months week weeks day days annual quarterly monthly ltm ntm ytd mtd fy cy
ebitda ebit ebita dcf wacc irr lbo cagr roi roic roe roa eps npv fcf capex opex sga gaap ifrs kpi kpis ipo pe ev
usd gbp eur ceo cfo coo cto cio ceos cfos uk us eu emea apac nda tbd tbc faq sow pmo q1 q2 q3 q4 h1 h2 ma m&a s&p
january february march april may june july august september october november december
jan feb mar apr jun jul aug sep sept oct nov dec
monday tuesday wednesday thursday friday saturday sunday mon tue tues wed thu thur thurs fri sat sun
million millions billion billions thousand mm bn m k x
approved approval approve review reviewed final version proposed proposal recommended current prior previous new
table chart figure exhibit graph illustration example examples definition definitions glossary reference references
purpose background objective objectives scope context approach methodology criteria rationale conclusion conclusions
product products service services customer customers client clients segment segments region regions geography
stockholder stockholders opinion opinions fairness
""".split()) | frozenset(_COMMON)

_ABBR = {"mr", "mrs", "ms", "dr", "prof", "inc", "ltd", "corp", "co", "eg", "ie", "vs", "st", "no", "jr", "sr", "etc"}
_TOKEN = r"[^\W\d_][\w&]*(?:'[\w&]+)*"  # Unicode letters; run after _norm, so apostrophes are already '
_PH = r"\[(?:CLIENT|PERSON|EMAIL|URL|PHONE|DATE|N|NAME\?|X[X.,]*)\]"
_SCAN = re.compile(_PH + "|(?P<w>" + _TOKEN + ")")
_MONTH = (r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|"
          r"Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?")
_DATE = re.compile(
    r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)|(?<!\d)\d{1,2}[/.]\d{1,2}[/.]\d{2,4}(?!\d)"
    rf"|\b{_MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?\b|\b\d{{1,2}}(?:st|nd|rd|th)?\s+{_MONTH}(?:,?\s+\d{{4}})?\b"
    rf"|\b{_MONTH}(?:\s+|-|\s*')(?:\d{{4}}|\d{{2}})\b", re.I)  # "Mar 2026", "Mar-2026", "Mar-26", "Sept '25"
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URL = re.compile(r"(?:https?://|www\.)[^\s<>\"']*[^\s<>\"'.,;:)\]]"
                  r"|\b[\w-]+(?:\.[\w-]+)*\.(?:com|org|net|io|co|uk|de|fr|ai|gov|edu|biz|info)\b(?:/[^\s<>\"']*)?", re.I)
_PHONE = re.compile(r"(?<![\w.])(?:\+\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)\s?|\d{2,4}[\s.-])\d{3,4}[\s.-]\d{3,4}(?![\w])")
_FIG = re.compile(r"(?:(?P<cur>[$€£])\s?)?(?<!\d)(?P<num>\d+(?:,\d{3})*(?:\.\d+)?)(?P<suf>%|[xX]\b)?")


_NUMW = (r"(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen"
         r"|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand"
         r"|million|billion|trillion|half|quarter|dozen)")
_NUMWORDS = re.compile(rf"\b{_NUMW}(?:-{_NUMW})*(?:[\s-]+(?:and[\s-]+)?{_NUMW}(?:-{_NUMW})*)*\b", re.I)


def _norm(s: str) -> str:
    return re.sub(r"[’‘ʼ]", "'", unicodedata.normalize("NFKC", s))


def _name_re(name: str, tail: bool = True):
    toks = [t for t in re.split(r"[\s.\-_]+", _norm(name).strip()) if t]
    if not toks:
        return None
    body = r"[\s.\-_]*".join(re.escape(t) for t in toks)
    return re.compile(r"(?<!\w)" + body + r"(?:'s|es|s)?(?!\w)" + (r"(?:\.(?=\s*$))?" if tail else ""), re.I)


_CORP = {"inc", "corp", "corporation", "co", "ltd", "limited", "plc", "llc", "llp", "lp", "holdings", "holding", "group",
         "sa", "saa", "nv", "ag", "se", "gmbh", "company", "the", "&", "and"}


def _client_res(names, tail=True):
    # legal name, its core without corporate suffixes, and the core's first token: text says "Acme", not "Acme Holdings, Inc."
    variants = set()
    for n in names:
        toks = [t for t in re.split(r"[\s,]+", _norm(n)) if t]
        variants.add(n)
        while toks and toks[-1].lower().replace(".", "") in _CORP:
            toks.pop()
        while toks and toks[0].lower() == "the":
            toks.pop(0)
        if toks:
            variants.add(" ".join(toks))
            if len(toks) > 1 and len(re.sub(r"\W", "", toks[0])) >= 3 and toks[0].lower() not in FINANCE_WORDS:
                variants.add(toks[0])
    return [r for r in (_name_re(v, tail) for v in sorted(variants, key=len, reverse=True)) if r]


def _person_res(people):
    # full names first, then parts of 3+ letters: over-redacts common words, which is the safe side
    people = [_norm(p) for p in people]
    variants = {p.strip() for p in people if p.strip()}
    variants |= {t for p in people for t in re.split(r"[\s.\-_]+", p) if len(t) >= 3}
    return [r for r in (_name_re(v, False) for v in sorted(variants, key=len, reverse=True)) if r]


def _sub(text, rx, placeholder, kind, spans):
    def f(m):
        spans.append({"kind": kind, "placeholder": placeholder, "hash": None})
        return placeholder
    return rx.sub(f, text)


def _shape(num):
    return "[" + re.sub(r"\d", "X", re.sub(r"^\d+", "X", num)) + "]"


def _figs(text, spans):
    def f(m):
        cur, num, suf = m.group("cur"), m.group("num"), m.group("suf")
        a, b = m.start("num"), m.end("num")
        while a > 0 and text[a - 1].isalnum():
            a -= 1
        while b < len(text) and text[b].isalnum():
            b += 1
        if text[a:b].lower() in FINANCE_WORDS:  # Q3, H1
            return m.group(0)
        after = text[m.end("num"):m.end("num") + 2]
        if (not cur and not suf and re.fullmatch(r"199\d|20[0-4]\d", num) and text[m.start("num") - 1:m.start("num")] not in ".,"
                and not re.match(r"\w|[.,]\d", after)):  # standalone year; FY2025 ok, fy2025e or 2025.5 not
            return m.group(0)
        kind = "percent" if suf == "%" else "multiple" if suf else "money" if cur else "number"
        out = (cur or "") + _shape(num) + (suf or "")
        spans.append({"kind": kind, "placeholder": out, "hash": None})
        return out
    return _FIG.sub(f, text)


def _starts_sentence(text, i):
    j = i
    while j > 0 and text[j - 1] in " \t \n\r•*-–—\"'“‘(#>":
        j -= 1
    if j == 0 or "\n" in text[j:i]:
        return True
    if text[j - 1] in ".!?":
        m = re.search(r"([A-Za-z]+)\.$", text[:j])
        return not (m and (len(m.group(1)) == 1 or m.group(1).lower() in _ABBR))
    return False


def _capped(tok):  # "Ivoire" in "d'Ivoire" is a name behind a lowercase elision
    return tok[0].isupper() or re.search(r"'[A-Z]", tok) is not None


def _hash(tok, salt):
    return hashlib.sha256((salt + tok.lower()).encode()).hexdigest()[:16]


def _uncertain(text, allow, salt, spans):
    allowed = {t.lower() for a in allow for t in re.findall(_TOKEN, _norm(a))}
    ok = FINANCE_WORDS | allowed
    ws = [m for m in _SCAN.finditer(text) if m.group("w")]

    def cand(tok):
        if not tok.isascii():  # non-ASCII letters: no vocabulary to vouch for them
            return tok.lower() not in allowed
        if not _capped(tok):
            return False
        return not (tok.lower() in ok or (re.sub(r"\d|'s$", "", tok.lower()) in ok))

    def forced(tok):  # all-caps (2+ letters) or capitalised with digits: never kept on position alone
        letters = re.sub(r"[^A-Za-z]", "", tok)
        return (len(letters) >= 2 and letters.isupper()) or any(c.isdigit() for c in tok)

    c = [cand(m.group("w")) for m in ws]
    u = []
    for i, m in enumerate(ws):
        if not c[i]:
            u.append(False)
        else:  # fail closed: sentence position never makes an unknown capitalised word safe
            u.append(True)
    runs = []
    for i, m in enumerate(ws):
        if not u[i]:
            continue
        spans.append({"kind": "uncertain", "placeholder": "[NAME?]", "hash": _hash(m.group("w"), salt)})
        if runs and re.fullmatch(r"[ \t]+", text[runs[-1][1]:m.start()]):
            runs[-1][1] = m.end()
        else:
            runs.append([m.start(), m.end()])
    for a, b in reversed(runs):
        text = text[:a] + "[NAME?]" + text[b:]
    return text


def anonymise(text, names, people, allow=frozenset(), salt="", uncertain=True):
    text, spans = _norm(text), []
    # addresses first: a name matched inside one would leave the rest of it ("zed@[CLIENT].com")
    text = _sub(text, _EMAIL, "[EMAIL]", "email", spans)
    text = _sub(text, _URL, "[URL]", "url", spans)
    for rx in _client_res(names):
        text = _sub(text, rx, "[CLIENT]", "client", spans)
    for rx in _person_res(people):
        text = _sub(text, rx, "[PERSON]", "person", spans)
    text = _sub(text, _PHONE, "[PHONE]", "phone", spans)
    text = _sub(text, _DATE, "[DATE]", "date", spans)  # before figures so "12/31/2025" is not shredded
    text = _figs(text, spans)
    text = _sub(text, _NUMWORDS, "[N]", "number", spans)
    return (_uncertain(text, allow, salt, spans) if uncertain else text), spans


def leak_check(text, names, people, uncertain_hashes, salt):
    """Return the KINDS found, never the matched text."""
    kinds, text = set(), _norm(text)
    if any(rx.search(text) for rx in _client_res(names, False)):
        kinds.add("client")
    if any(rx.search(text) for rx in _person_res(people)):
        kinds.add("person")
    if any(_capped(t) and _hash(t, salt) in uncertain_hashes for t in re.findall(_TOKEN, text)):
        kinds.add("uncertain")
    return sorted(kinds)


def load_salt(store: Path) -> str:
    p = Path(store) / ".salt"
    if not p.exists():
        p.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            pass
        else:
            with os.fdopen(fd, "w") as f:
                f.write(secrets.token_hex(16))
    return p.read_text().strip()
