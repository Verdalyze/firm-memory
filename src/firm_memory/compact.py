"""Compaction ladder (opt-in; docs/research/protocols/AUTO-compaction.md): content moves, cheapest first, for a
frame that does not fit at the house type. Every rung is a pure function slide -> (slide, log); removed text goes
into a disclosed note line in `footnotes`, and no number token leaves the frame (`kept` checks it).

Rungs: abbreviate (house-convention short forms), qualify (parenthetical qualifiers of labels to a note),
columns (drop columns with no values, or one repeated value, with a note), heading (only when the heading is what
does not fit: subtitle to a note, then the title's tail to the subtitle)."""
import copy
import re
from collections import Counter

# (long form, short form, annotated EDGAR pages showing the short form). Entries need >= 5 pages (protocol);
# measured on the corpus 23 Dec 2026. Left out for too few pages: Unaff. (3), Amort. (4), Cos. (0), Term. (1).
ABBREV = [
    (r"Weighted Average Cost of Capital", "WACC", 226),
    (r"Unlevered Free Cash Flows?", "UFCF", 10),
    (r"Free Cash Flows?", "FCF", 66),
    (r"Depreciation (?:&|and) Amortization", "D&A", 64),
    (r"(?:Share|Stock)[- ]Based Compensation", "SBC", 104),
    (r"Net Working Capital", "NWC", 52),
    (r"Capital Expenditures?", "Capex", 49),
    (r"Discounted Cash Flows?", "DCF", 147),
    (r"Perpetuity Growth Rate", "PGR", 30),
    (r"Last Twelve Months", "LTM", 308),
    (r"Next Twelve Months", "NTM", 183),
    (r"Earnings Per Share", "EPS", 67),
    (r"Volume[- ]Weighted Average (?:Share |Stock )?Price", "VWAP", 152),
    (r"Compound Annual Growth Rate", "CAGR", 137),
    (r"Net Operating Losses", "NOLs", 28),
    (r"Enterprise Value", "EV", 227),
    (r"Fiscal Year", "FY", 147),
    (r"Calendar Year", "CY", 155),
    (r"Year[- ]over[- ]Year", "YoY", 57),
    (r"Basis Points", "bps", 45),
    (r"Market Capitali[sz]ation", "Mkt. Cap.", 6),
    (r"Management", "Mgmt.", 90),
    (r"Average", "Avg.", 40),
    (r"Adjusted", "Adj.", 434),
    (r"Revenues?", "Rev.", 20),
    (r"Premium", "Prem.", 9),
    (r"Number", "No.", 10),
    (r"Excluding", "excl.", 59),
    (r"Including", "incl.", 81),
    (r"\(\$ in millions\)", "($mm)", 24),
    (r"\$ in millions", "$mm", 32),
    (r"\(\$ in billions\)", "($bn)", 101),
    (r"millions?", "mm", 326),
    (r"billions?", "bn", 101),
    (r"and", "&", 1097),
]
_RX = [(re.compile((r"(?<![\w$])" if lf[0].isalpha() else "") + lf + r"(?![\w])", re.I), s)
       for lf, s, n in ABBREV if n >= 5]  # "(US$ in millions)" -> "(US$mm)"
NUM = re.compile(r"\d+(?:[.,]\d+)*")
_QUAL = re.compile(r"\s*\(([^()]*)\)")
_UNIT = re.compile(r"^\s*(?:US\$|[A-Z]{3}\$?|\$|€|£)?\s*(?:in\s+)?(?:mm|MM|bn|Bn|m|k|millions?|billions?|thousands?"
                   r"|x|%|per share)?\s*$")
_SIGN = re.compile(r"^\s*(?:less|plus|add|minus|deduct)\s*$", re.I)  # "Plus / (Less):" is a sign, not a qualifier


def _mm(slide):
    """The frame's own unit spelling: "MM" if it writes $887MM / 2.4MM and never "mm", else "mm"."""
    s = " ".join(strings(slide))
    return "MM" if re.search(r"\dMM\b|\bMM\b", s) and not re.search(r"\dmm\b|\bmm\b", s) else "mm"


def strings(o):
    if isinstance(o, str):
        return [o]
    if isinstance(o, dict):
        return [s for v in o.values() for s in strings(v)]
    if isinstance(o, list):
        return [s for v in o for s in strings(v)]
    return []


def short(text, mm="mm"):
    """`text` with every dictionary long form replaced by its short form (units in the frame's spelling)."""
    for rx, s in _RX:
        text = rx.sub(s.replace("mm", mm), text)
    return text


def _panels(slide):
    return slide.get("panels", []) + [p for k in ("side", "below") for p in (slide.get(k) or {}).get("panels", [])]


def _labels(slide):
    """(getter, setter) for every label-like string the ladder may shorten (never the page title, values or prose)."""
    out = []

    def at(obj, key):
        if isinstance(obj.get(key), str) and obj[key]:
            out.append((obj, key))

    at(slide, "subtitle")
    for p in _panels(slide):
        at(p, "title")
        if p["kind"] == "table":
            for j in range(len(p["columns"])):
                out.append((p["columns"], j))
            for r in p["rows"]:
                if r["cells"]:
                    out.append((r["cells"], 0))
            for sp in p.get("spanners") or []:
                at(sp, "label")
        elif p["kind"] == "labelled":
            for r in p["rows"]:
                out.append((r["cells"], 0))
        elif p["kind"] == "grid":
            at(p, "row_header")
            at(p, "col_header")
    for g in slide.get("groups") or []:
        at(g, "name")
        for r in g.get("rows") or []:
            at(r, "label")
            at(r, "basis")
            if isinstance(r.get("alt"), dict):
                at(r["alt"], "label")
            for m in r.get("markers") or []:
                at(m, "label")
    for ln in slide.get("lines") or []:
        at(ln, "label")
    if isinstance(slide.get("strip"), dict):
        at(slide["strip"], "header")
        for r in slide["strip"].get("rows") or []:
            at(r, "label")
    return out


def abbreviate(slide):
    sl = copy.deepcopy(slide)
    mm, log = _mm(slide), []
    for obj, k in _labels(sl):
        new = short(obj[k], mm)
        if new != obj[k]:
            log.append((obj[k], new))
            obj[k] = new
    return sl, log


def _qualifiers(label):
    """Parenthetical qualifiers of a label: hold a letter, are not a unit and not a footnote marker."""
    return [m for m in _QUAL.finditer(label) if len(re.findall(r"[A-Za-z]", m.group(1))) >= 2
            and len(m.group(1)) >= 4 and not _UNIT.match(m.group(1)) and not _SIGN.match(m.group(1))]


def _strip(label):
    qs = _qualifiers(label)
    if not qs:
        return label, []
    out = label
    for m in reversed(qs):
        out = out[:m.start()] + out[m.end():]
    return re.sub(r"\s{2,}", " ", out).strip(), [m.group(1) for m in qs]


def qualify(slide):
    """Parenthetical qualifiers of labels and headers to one note line; a spanner that repeats the subtitle goes.
    A qualifier stays when removing it would make two labels of the same panel identical."""
    sl = copy.deepcopy(slide)
    log, notes = [], []
    norm = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())
    for p in _panels(sl):
        if p["kind"] not in ("table", "labelled"):
            continue
        groups = [[(r["cells"], 0) for r in p["rows"] if r["cells"]]]
        if p["kind"] == "table":
            groups.append([(p["columns"], j) for j in range(len(p["columns"]))])
        for grp in groups:
            before = [o[k] for o, k in grp]
            after = [_strip(t)[0] for t in before]
            for i, ((o, k), b, a) in enumerate(zip(grp, before, after)):
                if a == b or not a or a in after[:i] + after[i + 1:] + before[:i] + before[i + 1:]:
                    continue
                o[k] = a
                notes.append(f"{a}: {'; '.join(_strip(b)[1])}")
                log.append((b, a))
        if p["kind"] == "table" and sl.get("subtitle"):
            keep = [sp for sp in p.get("spanners") or [] if norm(sp["label"]) not in norm(sl["subtitle"])]
            for sp in p.get("spanners") or []:
                if sp not in keep:
                    log.append((sp["label"], ""))
            if p.get("spanners"):
                p["spanners"] = keep
    if notes:
        sl["footnotes"] = list(sl.get("footnotes") or []) + ["Label qualifications: " + "; ".join(notes) + "."]
    return sl, log


_EMPTY = re.compile(r"^\s*(?:|n\.?a\.?|n\.?m\.?|nm|na|--|–|—|-)\s*$", re.I)


def columns(slide):
    """Drop table columns that hold no value (no digit in any body cell), or one repeated value (noted)."""
    sl = copy.deepcopy(slide)
    log, notes = [], []
    for p in _panels(sl):
        if p["kind"] != "table" or p.get("marks"):
            continue
        body = [r for r in p["rows"] if r.get("style") != "section"]
        drop = []
        for j in range(1, len(p["columns"])):
            vals = [r["cells"][j] for r in body if j < len(r["cells"])]
            if not vals:
                continue
            if all(_EMPTY.match(v) for v in vals):
                drop.append((j, f"Not shown (no values): {p['columns'][j]}"))
            elif len(set(vals)) == 1 and len(vals) > 1:
                drop.append((j, f"{p['columns'][j]}: {vals[0]} for all rows"))
        drop = drop[:max(len(p["columns"]) - 2, 0)]  # at least two columns stay
        if not drop:
            continue
        notes += [n for _, n in drop]
        drop = [j for j, _ in drop]
        keep = [j for j in range(len(p["columns"])) if j not in drop]
        log.append((p.get("title", ""), [p["columns"][j] for j in drop]))
        p["columns"] = [p["columns"][j] for j in keep]
        if p.get("align"):
            p["align"] = [p["align"][j] for j in keep if j < len(p["align"])]
        for r in p["rows"]:
            r["cells"] = [r["cells"][j] for j in keep if j < len(r["cells"])]
        spans = []
        for sp in p.get("spanners") or []:
            idx = [n for n, j in enumerate(keep) if sp["from"] <= j <= sp["to"]]
            if idx:
                spans.append(dict(sp, **{"from": idx[0], "to": idx[-1]}))
        if p.get("spanners"):
            p["spanners"] = spans
    if notes:
        sl["footnotes"] = list(sl.get("footnotes") or []) + ["; ".join(notes) + "."]
    return sl, log


def heading(slide, err):
    """Only when `err` (a renderer error) names the heading: the subtitle to a note line; then, if the title is what
    does not fit, its tail after " – " or ": " becomes the subtitle."""
    sl = copy.deepcopy(slide)
    log = []
    err = err or ""
    sub, title = sl.get("subtitle") or "", sl.get("title") or ""
    if sub and sub[:30] in err:
        sl["footnotes"] = list(sl.get("footnotes") or []) + [f"Basis: {sub}"]
        sl["subtitle"] = ""
        log.append((sub, ""))
    if title and title[:30] in err:
        parts = re.split(r"\s+[–—-]\s+|:\s+", title, maxsplit=1)
        if len(parts) == 2:
            if sl.get("subtitle"):
                sl["footnotes"] = list(sl.get("footnotes") or []) + [f"Basis: {sl['subtitle']}"]
            sl["title"], sl["subtitle"] = parts[0], parts[1]
            log.append((title, parts[0]))
    return sl, log


RUNGS = ("abbreviate", "qualify", "columns", "heading")


def ladder(slide, err_of=lambda s: None):
    """Yield (rung, slide, log) cumulatively, cheapest first. `err_of(slide)` returns the renderer error of a frame
    (or None); the heading rung runs only on a heading error."""
    cur = slide
    for name in RUNGS:
        if name == "heading":
            nxt, log = heading(cur, err_of(cur))
        else:
            nxt, log = globals()[name](cur)
        if log:
            cur = nxt
            yield name, cur, log


def kept(src, out):
    """Every distinct number value of `src` is still in `out`, and every word of `src` (2+ letters) is in `out` or is
    a long form whose short form `out` shows. Returns (ok, lost multiset, missing words): the multiset may fall
    short only where a disclosed move collapsed repeats (a constant column's note, a spanner repeating the subtitle;
    protocol Amendment 1)."""
    a = Counter(t for s in strings(src) for t in NUM.findall(s))
    b = Counter(t for s in strings(out) for t in NUM.findall(s))
    text = " ".join(strings(out))
    expanded = text
    for lf, s, n in ABBREV:
        if n >= 5 and (s in text or s.replace("mm", "MM") in text):
            expanded += " " + re.sub(r"\\.|[^A-Za-z ]", " ", lf)
    have = {w.lower() for w in re.findall(r"[A-Za-z]+", expanded)}
    have |= {w[:-1] for w in have if w.endswith("s")}
    words = {w.lower() for s in strings(src) for w in re.findall(r"[A-Za-z]{2,}", s)} - have
    return not (set(a) - set(b)) and not words, dict(a - b), sorted(words)
