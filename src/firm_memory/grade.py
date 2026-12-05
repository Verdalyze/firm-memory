"""Client-text-free edit patterns and 5-factor edit grades (works on plain dicts)."""
import re
from datetime import date, timedelta

from firm_memory.versions import _body

ROLE_WEIGHTS = {"partner": 1.0, "md": 0.9, "director": 0.8, "vp": 0.7, "associate": 0.5, "analyst": 0.4}
_CHARTS = {"areaChart", "area3DChart", "barChart", "bar3DChart", "bubbleChart", "doughnutChart", "lineChart",
           "line3DChart", "ofPieChart", "pieChart", "pie3DChart", "radarChart", "scatterChart", "stockChart",
           "surfaceChart", "surface3DChart"}
_VERBS = {"is", "are", "was", "were", "has", "have", "will", "can", "drives", "grows", "shows", "remains"}


def _words(s):
    return (s or "").split()


def _norm(s):
    return " ".join((s or "").lower().split())


def _num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


# generic review vocabulary only: patterns must never carry client text
_SOURCE = re.compile(r"\b(sources?|notes?)\s*:", re.I)
_SUMMARY = re.compile(r"\b(key (takeaways?|messages?|points)|summary|highlights|conclusions?)\b", re.I)


def pattern(edit):
    k, b, a = edit["kind"], edit.get("before"), edit.get("after")
    if k == "title":
        w = _words(a)
        verbish = any(t.lower().strip(".,") in _VERBS or t.lower().endswith(("ed", "ing")) for t in w)
        if len(_words(b)) <= 5 and len(w) >= 6 and (verbish or (a or "").rstrip().endswith(".")):
            return "title: topic → sentence"
        return "title: lengthened" if len(w) > len(_words(b)) else "title: shortened"
    if k == "text":
        if _SOURCE.search(a or "") and not _SOURCE.search(b or ""):  # shape text arrives flattened, so search, not lines
            return "text: source line added"
        if _SUMMARY.search(b or "") and not _SUMMARY.search(a or ""):
            return "text: summary box removed"
        lb, la = len(b or ""), len(a or "")
        if lb and la < 0.8 * lb:
            return "text: cut >20%"
        if lb and la > 1.2 * lb:
            return "text: expanded >20%"
        digits = lambda s: re.sub(r"\D", "", s or "")
        if digits(b) and digits(b) == digits(a):
            return "text: numbers reformatted"
        return "text: reworded"
    if k == "font":  # versions emits "size=14.0" / "bold=True" / "font=Arial"; bare values also accepted
        attr = next((m.group(1) for x in (b, a) if (m := re.match(r"(\w+)=", x or ""))), None)
        b, a = (re.sub(r"^\w+=", "", x or "") for x in (b, a))
        nb, na = _num(b), _num(a)
        if attr == "font":
            return "font: typeface changed"
        if attr == "size" and (nb is None or na is None):
            return "font: size set" if nb is None else "font: size removed"
        if nb is not None and na is not None:
            return "font: size down" if na < nb else "font: size up"
        return "font: bold on" if _norm(a) in ("true", "bold", "1") else "font: bold off"
    if k == "color":
        return "color: changed"
    if k == "format":
        return "format: number format changed"
    if k == "shape":  # before/after as "x,y,w,h"
        nb, na = [_num(x) for x in (b or "").split(",")], [_num(x) for x in (a or "").split(",")]
        if len(nb) != 4 or len(na) != 4 or None in nb + na:
            return "shape: moved"
        if nb[2:] != na[2:]:  # size changed: say which way, by area
            return "shape: enlarged" if na[2] * na[3] > nb[2] * nb[3] else "shape: shrunk"
        dx, dy = na[0] - nb[0], na[1] - nb[1]
        if abs(dx) >= abs(dy):
            return "shape: moved right" if dx > 0 else "shape: moved left"
        return "shape: moved down" if dy > 0 else "shape: moved up"
    if k == "table":  # rows separated by newlines
        rb, ra = len(_words_lines(b)), len(_words_lines(a))
        return "table: rows added" if ra > rb else "table: rows removed" if ra < rb else "table: cells edited"
    if k == "chart":
        t = lambda s: ", ".join(x if x in _CHARTS else "other" for x in (s or "").split(", ") if x) or "none"
        return f"chart: {t(b)} → {t(a)}"
    return {"slide_added": "slide: added", "slide_removed": "slide: removed", "slide_moved": "slide: moved"}[k]


def _words_lines(s):
    return (s or "").splitlines()


def _survived(e, final):
    if final is None:
        return 1.0
    slides = final["slides"]
    titles = [_norm(s.get("title")) for s in slides]
    bodies = [_norm(_body({"title": s.get("title") or "", "text": s.get("text") or ""})) for s in slides]
    if e["kind"] == "text":
        return 1.0 if any(_norm(e.get("after")) in b for b in bodies) else 0.3
    if e["kind"] == "title":
        return 1.0 if _norm(e.get("after")) in titles else 0.3
    if e["kind"] == "slide_removed":
        return 0.3 if _norm(e.get("before")) and _norm(e["before"]) in titles else 1.0
    return 1.0 if any(s["index"] == e["slide"] for s in slides) else 0.3


def _explained(e, older):
    if older is None:
        return 0.6
    ed = _day(e.get("date"))
    for c in older["comments"]:
        if e.get("from_slide") is not None and c["slide"] == e["from_slide"]:
            return 1.0
        cd = _day(c.get("date"))
        if (c.get("author") or "").lower() == (e.get("author") or "").lower() and ed and cd \
                and ed - timedelta(days=14) <= cd <= ed:
            return 1.0
    return 0.6


def _day(s):
    return date.fromisoformat(s[:10]) if s else None


def grade_edits(edits, versions_by_path, finals, roles, now):
    pats = [pattern(e) for e in edits]
    seen = {}
    for e, p in zip(edits, pats):
        seen.setdefault(p, set()).add((e["matter"], e["deliverable"]))
    rl = {k.lower(): v.lower() for k, v in roles.items()}
    out = []
    for e, p in zip(edits, pats):
        who = ROLE_WEIGHTS.get(rl.get((e.get("author") or "").lower()), 0.5)
        d = _day(e.get("date"))
        recency = 1.0 if d is None else 0.5 ** (max((now - d).days, 0) / 365)
        f = {"who": who,
             "survived": _survived(e, finals.get((e["matter"], e["deliverable"]))),
             "explained": _explained(e, versions_by_path.get(e["from_version"])),
             "recurrence": min(1.0, 0.4 + 0.2 * (len(seen[p]) - 1)),
             "recency": recency}
        g = 1.0
        for v in f.values():
            g *= v
        out.append({**e, "pattern": p, "factors": f, "grade": g})
    return out
