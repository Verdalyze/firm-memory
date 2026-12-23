"""Space allocation for autonomous pages (opt-in; AUTO-space arm, docs/research/protocols/AUTO-space.md).

Pure helpers: the pixel space penalty against real bank pages, and pairing two short panel frames on one page.
Rendering and the bench hooks live in scripts/auto_space.py."""
import copy
import re

# Real bank analysis pages, EDGAR fit half (240 pages, first by sha1 of path), measured with the benchmark's pixel
# code (scripts/auto_bench.space at 400 px): `scripts/auto_space.py learn`. The check half stays the evaluation
# reference. Learned 23 Dec 2026 (firm-memory-auto/space/learned.json): fill median 0.870 (p25 0.724), cover median
# 0.643, band p75 0.060.
TARGET = {"fill": 0.870, "cover": 0.643, "band": 0.060, "fill_p25": 0.724}
MID_GAP_COST = 0.05
TITLE_MAX, SUBTITLE_MAX = 70, 120
MAX_PANELS = 4  # Amendment 2: compose.distinct on 5-6 merged panels did not finish in 50 min


def penalty(sp, target=None):
    """Shortfall of a page's pixel space against the bank target: fill and cover below the median, the largest
    empty band above p75, and 0.05 per mid-page gap."""
    t = target or TARGET
    return (max(0.0, t["fill"] - sp["fill"]) + max(0.0, t["cover"] - sp["cover"]) + max(0.0, sp["band"] - t["band"])
            + MID_GAP_COST * sp["mid_gaps"])


# a footnote marker: "(digit)" after a word and a space, or opening a footnote before its text; a bare "(2)" cell is a
# negative number
_MARK = re.compile(r"(?<=\S )\(([1-9])\)(?=$|[\s,.;:])|^\(([1-9])\)(?= )")


def relabel(text):
    """Numbered footnote markers as letters: (1) -> (a)."""
    return _MARK.sub(lambda m: f"({'abcdefghi'[int(m.group(1) or m.group(2)) - 1]})", text) if isinstance(text, str) else text


def _deep(o, f):
    if isinstance(o, str):
        return f(o)
    if isinstance(o, list):
        return [_deep(x, f) for x in o]
    if isinstance(o, dict):
        return {k: _deep(v, f) for k, v in o.items()}
    return o


def _has_marks(sl):
    found = []
    _deep({"p": sl.get("panels"), "f": sl.get("footnotes")}, lambda s: found.append(bool(_MARK.search(s))) or s)
    return any(found)


def pair(a, b):
    """Two panel frames as one page (a's panels, then b's), or None if they cannot share one: not both plain panel
    pages, merged title over TITLE_MAX or joined subtitles over SUBTITLE_MAX. b's numbered markers become letters
    when both carry numbered markers. Inputs are not changed."""
    plain = lambda s: s.get("layout") == "tables" and s.get("panels") and not any(s.get(k) for k in ("side", "strip", "below"))
    if not (plain(a) and plain(b)):
        return None
    ta, tb = a.get("title", ""), b.get("title", "")
    title = ta if ta == tb else f"{ta} and {tb}"
    sa, sb = a.get("subtitle") or "", b.get("subtitle") or ""
    sub = sa if sa == sb or not sb else sb if not sa else f"{sa}; {sb}"
    if len(title) > TITLE_MAX or len(sub) > SUBTITLE_MAX or len(a["panels"]) + len(b["panels"]) > MAX_PANELS:
        return None
    b = copy.deepcopy(b)
    if _has_marks(a) and _has_marks(b):
        b["panels"], b["footnotes"] = _deep(b["panels"], relabel), _deep(b.get("footnotes", []), relabel)
    m = copy.deepcopy(a)
    strip = lambda p: {k: v for k, v in p.items() if k not in ("row", "width")}
    m.update(title=title, subtitle=sub, panels=[strip(p) for p in m["panels"]] + [strip(p) for p in b["panels"]])
    notes = list(m.get("footnotes", []))
    m["footnotes"] = notes + [n for n in b.get("footnotes", []) if n not in notes]
    ra, rb = a.get("source") or "", b.get("source") or ""
    if rb and rb != ra:
        m["source"] = f"{ra}; {re.sub(r'^Source[s]?:\s*', '', rb)}" if ra else rb
    return m


def greedy_pairs(n, ok):
    """Adjacent pairs (i, i + 1), left to right, each taken when ok(i); a refused slot moves on by one."""
    out, i = [], 0
    while i < n - 1:
        if ok(i):
            out.append((i, i + 1))
            i += 2
        else:
            i += 1
    return out
