"""Group a matter's decks into deliverables, order versions, align slides, extract edits.

Works on plain dicts in the Version/Slide shapes read by office.read_office (.pptx slides, .docx sections, .xlsx sheets).
"""
import re
from collections import Counter
from difflib import SequenceMatcher
from pathlib import PurePath

_MARK = (r"v\d+(?:\.\d+)*|\(autosaved\)|autosaved|rev\s?\d*|final|draft|\(\d+\)|-?\s*copy"
         r"|\d{4}-\d{2}-\d{2}|\d{8}|\d{1,2}\.\d{1,2}\.\d{2,4}")
_MARKER_RE = re.compile(rf"(?<![a-z0-9])(?:{_MARK})(?![a-z0-9])")
_NUMBER_RE = re.compile(r"(?<![a-z0-9])(?:v|rev\s?)(\d+(?:\.\d+)*)(?![a-z0-9])|\((\d+)\)")
SLIDE_W, SLIDE_H = 12192000, 6858000


def deliverable_key(filename: str) -> str:
    stem = PurePath(filename).stem
    if stem != stem.upper() and re.sub(r"[_-][A-Z]{2,3}$", "", stem).strip():  # initials as written, e.g. Oak_JD
        stem = re.sub(r"[_-][A-Z]{2,3}$", "", stem)
    name = stem.lower().replace("_", " ")
    name = _MARKER_RE.sub("\0", name)
    name = re.sub(r"\0(?:[\s-]+[a-z]{2,3})?(?=$)", "\0", name)  # trailing initials after a marker
    key = re.sub(r"[\s\-\0]+", " ", name.replace("\0", " ")).strip()
    ext = PurePath(filename).suffix.lower()
    return f"{key} ({ext[1:]})" if ext in (".docx", ".xlsx") else key  # a memo and a deck of the same name differ


def _marker(v) -> tuple | None:
    m = _NUMBER_RE.search(PurePath(v["path"]).stem.lower().replace("_", " "))
    return tuple(int(x) for x in (m.group(1) or m.group(2)).split(".")) if m else None


def version_order(versions: list) -> list:
    if versions and all(_marker(v) is not None for v in versions):
        return sorted(versions, key=lambda v: (_marker(v), v["path"]))
    # shortcut: no file mtime fallback, keeps ordering deterministic
    return sorted(versions, key=lambda v: ("final" in PurePath(v["path"]).stem.lower(),
                                           v["props"].get("modified") or "", PurePath(v["path"]).name))


def _sim(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def align(old: list, new: list) -> list:
    """Pairs (old_index, new_index); unmatched are (i, None) removed / (None, j) added."""
    matched: dict[int, int] = {}  # new position -> old position
    used: set[int] = set()
    eq = lambda a, b: float(bool(a) and a == b)
    passes = [(lambda o, n: eq(o["title"], n["title"]), 1.0),
              (lambda o, n: _sim(o["title"], n["title"]) if o["title"] else 0.0, 0.8),
              (lambda o, n: _sim(o["text"], n["text"]), 0.6),
              (lambda o, n: float(o["index"] == n["index"]), 1.0)]
    for score, floor in passes:
        for j, n in enumerate(new):
            if j in matched:
                continue
            # ties (e.g. repeated titles like "Comparables (cont'd)") go to the nearest position, not the first
            best = max(((score(o, n), -abs(i - j), -i) for i, o in enumerate(old) if i not in used), default=(0, 0, 0))
            if best[0] >= floor:
                matched[j] = -best[2]
                used.add(-best[2])
    pairs = [(old[matched[j]]["index"], n["index"]) if j in matched else (None, n["index"])
             for j, n in enumerate(new)]
    return pairs + [(o["index"], None) for i, o in enumerate(old) if i not in used]


def _moved(pairs: list) -> set:
    """New indexes of matched slides outside the longest in-order run."""
    seq = [(i, j) for i, j in pairs if i is not None and j is not None]
    best: list[list] = []
    for k, p in enumerate(seq):  # O(n^2) LIS is fine for decks
        best.append(max((b for b in best[:k] if b[-1][0] < p[0]), key=len, default=[]) + [p])
    keep = set(max(best, key=len, default=[]))
    return {j for i, j in seq if (i, j) not in keep}


def _body(slide: dict) -> str:
    lines = [ln.strip() for ln in slide["text"].splitlines() if ln.strip() and ln.strip() != slide["title"].strip()]
    return " ".join(" ".join(lines).split())


def _box(s: dict) -> str:
    return f'{s["x"]},{s["y"]},{s["w"]},{s["h"]}'


def _slide_edits(o: dict, n: dict) -> list:
    """(kind, before, after) for one aligned slide pair."""
    out = []
    if o["title"] != n["title"]:
        out.append(("title", o["title"], n["title"]))
    if _body(o) != _body(n):
        out.append(("text", _body(o), _body(n)))
    ot, nt = [r["text"] for r in o["runs"]], [r["text"] for r in n["runs"]]
    for tag, i1, i2, j1, _ in SequenceMatcher(None, ot, nt, autojunk=False).get_opcodes():
        if tag != "equal":
            continue
        for k in range(i2 - i1):
            p, r = o["runs"][i1 + k], n["runs"][j1 + k]
            for attr in ("size", "bold", "font"):
                if p[attr] != r[attr]:
                    out.append(("font", f"{attr}={p[attr]}", f"{attr}={r[attr]}"))
            if p["color"] != r["color"]:
                out.append(("color", p["color"], r["color"]))
    key = lambda shapes: [(s["name"], sum(1 for t in shapes[:k] if t["name"] == s["name"]))
                          for k, s in enumerate(shapes)]  # (name, occurrence): duplicate names stay distinct
    old_shapes = dict(zip(key(o["shapes"]), o["shapes"]))
    for k, s in zip(key(n["shapes"]), n["shapes"]):
        p = old_shapes.get(k)
        if p and any(abs(p[k] - s[k]) > tol for k, tol in
                     (("x", SLIDE_W * .01), ("w", SLIDE_W * .01), ("y", SLIDE_H * .01), ("h", SLIDE_H * .01))):
            out.append(("shape", _box(p), _box(s)))
    if o["tables"] != n["tables"]:
        rows = lambda ts: "\n".join(" | ".join(r) for t in ts for r in t)  # grade.pattern counts rows by line
        out.append(("table", rows(o["tables"]), rows(n["tables"])))
    of, nf = o.get("formats") or {}, n.get("formats") or {}
    for pair in sorted({(of.get(r), nf.get(r)) for r in set(of) & set(nf) if of.get(r) != nf.get(r)}):
        out.append(("format", *pair))  # one edit per distinct change on a sheet, not per cell
    if o["charts"] != n["charts"]:
        out.append(("chart", ", ".join(o["charts"]) or None, ", ".join(n["charts"]) or None))
    return out


def _revisions(version):
    counts = Counter()
    for r in version.get("revisions", []):
        key = (r["author"], r["date"], r["before"], r["after"])
        counts[key] += 1
        yield (key, counts[key]), r


def _without_new_revisions(old: dict, new: dict) -> list:
    """New's slides with tracked changes that first appear in new undone. Revisions already pending in old,
    or accepted since, are left as they are: either way the accepted texts of old and new already agree."""
    seen = {key for key, _ in _revisions(old)}
    fresh = []
    positions = Counter()
    for key, r in _revisions(new):
        line = (r["slide"], r["after"])
        if key not in seen:
            fresh.append((r, positions[line]))
        positions[line] += 1
    if not fresh:
        return new["slides"]
    out = []
    for s in new["slides"]:
        s = {**s}
        for r, position in reversed(fresh):
            if r["slide"] != s["index"]:
                continue
            if r["heading"] and s["title"] == r["after"]:
                s["title"] = r["before"]
            lines = s["text"].split("\n")
            matches = [i for i, line in enumerate(lines) if line == r["after"]]
            if position < len(matches):
                lines[matches[position]] = r["before"]
                s["text"] = "\n".join(lines)
        out.append(s)
    return out


def diff_versions(old: dict, new: dict, matter: str, deliverable: str) -> list:
    props = new["props"]
    who = {"matter": matter, "deliverable": deliverable, "from_version": old["path"], "to_version": new["path"],
           "author": props.get("last_modified_by") or props.get("creator") or "unknown", "date": props.get("modified")}
    olds = {s["index"]: s for s in old["slides"]}
    view = _without_new_revisions(old, new)  # those count once, as revisions (edits_for)
    news = {s["index"]: s for s in view}
    pairs = align(old["slides"], view)
    moved = _moved(pairs)
    edits = []
    for i, j in pairs:
        if i is None:
            found = [("slide_added", None, news[j]["title"])]
        elif j is None:
            found = [("slide_removed", olds[i]["title"], None)]
        else:
            found = _slide_edits(olds[i], news[j]) + ([("slide_moved", str(i), str(j))] if j in moved else [])
        context = dict(who, slide=i if j is None else j, from_slide=i)
        if olds.get(i, {}).get("hidden") or news.get(j, {}).get("hidden"):
            context["hidden"] = True
        # Equal changes on separate runs must survive exact-record replay filtering.
        counts = Counter()
        for k, b, a in found:
            counts[k, b, a] += 1
            edit = dict(context, kind=k, before=b, after=a)
            if counts[k, b, a] > 1:
                edit["occurrence"] = counts[k, b, a]
            edits.append(edit)
    return edits


def edits_for(matter: str, versions: list) -> list:
    groups: dict[str, list] = {}
    for v in versions:
        groups.setdefault(deliverable_key(PurePath(v["path"]).name), []).append(v)
    edits = []
    for key, vs in groups.items():
        vs = version_order(vs)
        for old, new in zip(vs, vs[1:]):
            edits += diff_versions(old, new, matter, key)
        seen = set()
        for v in vs:  # Word tracked changes: the reviewer's own edits, with author and date, once per deliverable
            for k, r in _revisions(v):
                if k in seen:
                    continue
                seen.add(k)
                edits.append({"matter": matter, "deliverable": key, "from_version": v["path"], "to_version": v["path"],
                              "author": r["author"], "date": r["date"], "slide": r["slide"], "from_slide": r["slide"],
                              "kind": "title" if r["heading"] else "text", "before": r["before"], "after": r["after"]})
                if k[1] > 1:
                    edits[-1]["occurrence"] = k[1]
    return edits
