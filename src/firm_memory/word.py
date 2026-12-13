"""Native .docx reader in the deck shape: each heading starts a section, which plays the role of a slide.

Text is read as if every tracked change were accepted; each paragraph with tracked changes is also returned in
`revisions` (before = original, after = accepted), so a reviewer's edits count even when only one version was saved.
Comments keep threads (commentsExtended.xml, keyed by w14:paraId) and resolved status. word/people.xml holds
account emails and is never opened.
"""
import re

from .office import who as _who

WN = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
W14 = "{http://schemas.microsoft.com/office/word/2010/wordml}"
W15 = "{http://schemas.microsoft.com/office/word/2012/wordml}"
_ON = lambda v: v is None or v.lower() in ("1", "true", "on")
_DEL, _INS = {WN + "del", WN + "moveFrom"}, {WN + "ins", WN + "moveTo"}


def _headings(zf, rels):
    """styleIds that are headings: named "heading N" or "Title", or carrying an outline level."""
    st = next((zf.opt(t) for k, t in rels.values() if k == "styles"), None)
    out = set()
    for s in st.iter(WN + "style") if st is not None else []:
        name = (s.find(WN + "name").get(WN + "val") if s.find(WN + "name") is not None else "").lower()
        if re.fullmatch(r"heading \d|title", name) or s.find(f"{WN}pPr/{WN}outlineLvl") is not None:
            out.add(s.get(WN + "styleId"))
    return out


def _walk(el, ins=False, dele=False):
    """Yields (run element, inserted, deleted) in document order, through hyperlinks, smart tags and revisions."""
    for ch in el:
        if ch.tag == WN + "r":
            yield ch, ins, dele
        elif ch.tag not in (WN + "pPr", WN + "rPr"):
            yield from _walk(ch, ins or ch.tag in _INS, dele or ch.tag in _DEL)


def _rtext(r, tag):
    return "".join({WN + "t": t.text or "", WN + "delText": t.text or "", WN + "tab": "\t"}.get(t.tag, "")
                   for t in r if t.tag in (WN + tag, WN + "tab"))


def _run(r):
    pr = r.find(WN + "rPr")
    g = lambda tag, attr="val": (pr.find(WN + tag).get(WN + attr) if pr is not None and pr.find(WN + tag) is not None else None)
    sz, b = g("sz"), pr.find(WN + "b") if pr is not None else None
    return {"text": _rtext(r, "t"), "size": int(sz) / 2 if sz and sz.isdigit() else None,
            "bold": None if b is None else _ON(b.get(WN + "val")), "color": g("color"), "font": g("rFonts", "ascii")}


def _para(p):
    """(accepted text, original text, runs, has revision, revision author, revision date)."""
    acc, orig, runs, who = [], [], [], None
    for r, ins, dele in _walk(p):
        if not dele:
            t = _rtext(r, "t")
            acc.append(t)
            runs.append(_run(r))
        if not ins:
            orig.append(_rtext(r, "delText" if dele else "t"))
    for rv in p.iter():
        if rv.tag in _INS | _DEL:
            who = who or (rv.get(WN + "author"), rv.get(WN + "date"))
    return "".join(acc), "".join(orig), [x for x in runs if x["text"]], who


def read(zf, path):
    rels = zf.rels("word/document.xml")
    heads = _headings(zf, rels)
    body = zf.xml("word/document.xml").find(WN + "body")
    secs, revisions, anchor = [], [], {}

    def new(title=""):
        secs.append({"index": len(secs) + 1, "title": title, "runs": [], "shapes": [], "tables": [], "charts": [],
                     "notes": "", "text": "", "lines": []})

    # cells: number of table cells around each element, counted in one pass (real files nest tables 5,000 deep)
    cells, stack = {}, [(body, 0)]
    while stack:
        el, d = stack.pop()
        d += el.tag == WN + "tc"
        cells[id(el)] = d
        stack += [(ch, d) for ch in el]
    in_cell = {k for k, d in cells.items() if d}  # table text is read once, as a table; a nested table counts as text of its outer cell
    new()
    for el in body.iter():
        if el.tag == WN + "tbl" and id(el) not in in_cell:
            rows = [[" ".join(_para(p)[0] for p in tc.iter(WN + "p")).strip()
                     for tc in tr.iter(WN + "tc") if cells[id(tc)] == 1] for tr in el.findall(WN + "tr")]
            secs[-1]["tables"].append(rows)
            secs[-1]["lines"] += [c for row in rows for c in row if c]
        if el.tag != WN + "p":
            continue
        acc, orig, runs, who = _para(el)
        ps = el.find(f"{WN}pPr/{WN}pStyle")
        lvl = el.find(f"{WN}pPr/{WN}outlineLvl")
        heading = (ps is not None and ps.get(WN + "val") in heads) or lvl is not None
        if heading and acc.strip():
            if secs[-1]["title"] or secs[-1]["lines"] or secs[-1]["tables"]:
                new(acc.strip())
            else:
                secs[-1]["title"] = acc.strip()
        elif acc.strip() and id(el) not in in_cell:
            secs[-1]["lines"].append(acc.strip())
        secs[-1]["runs"] += runs
        for m in el.iter():
            if m.tag in (WN + "commentRangeStart", WN + "commentReference"):
                anchor.setdefault(m.get(WN + "id"), secs[-1]["index"])
        if who and acc != orig:
            revisions.append({"slide": secs[-1]["index"], "heading": bool(heading), "author": _who(who[0]) or "unknown",
                              "date": who[1], "before": orig.strip(), "after": acc.strip()})
    for s in secs:
        s["text"] = "\n".join(([s["title"]] if s["title"] else []) + s.pop("lines"))
    if len(secs) > 1 and not (secs[0]["text"] or secs[0]["tables"]):  # empty preamble before the first heading
        secs.pop(0)
        for i, s in enumerate(secs, 1):
            s["index"] = i
        anchor = {k: v - 1 for k, v in anchor.items()}
        revisions = [{**r, "slide": r["slide"] - 1} for r in revisions]
    return secs, _comments(zf, rels, anchor), revisions


def _comments(zf, rels, anchor):
    cm = next((zf.opt(t) for k, t in rels.values() if k == "comments"), None)
    if cm is None:
        return []
    ext = next((zf.opt(t) for k, t in rels.values() if k == "commentsExtended"), None)
    info = {e.get(W15 + "paraId"): (e.get(W15 + "paraIdParent"), e.get(W15 + "done")) for e in
            (ext.iter(W15 + "commentEx") if ext is not None else [])}
    rows, by_para = [], {}
    for c in cm.iter(WN + "comment"):
        ps = c.findall(f".//{WN}p")
        pid = ps[-1].get(W14 + "paraId") if ps else None
        parent, done = info.get(pid, (None, None))
        cid = c.get(WN + "id")
        if pid:  # Word 2007 writes no paraId: such comments are roots
            by_para[pid] = cid
        rows.append({"id": cid, "author": _who(c.get(WN + "author")) or "", "initials": _who(c.get(WN + "initials")) or None,
                     "date": c.get(WN + "date"), "text": "\n".join(_para(p)[0] for p in ps).strip(),
                     "_parent": parent, "status": ("resolved" if done and _ON(done) else "active") if pid in info else None})
    ids = {r["id"]: r for r in rows}
    for r in rows:
        r["reply_to"] = by_para.get(r.pop("_parent"))
    for r in rows:
        root = r
        while root["reply_to"] in ids and root["reply_to"] != root["id"] and root is not ids[root["reply_to"]]:
            root = ids[root["reply_to"]]
            if root["reply_to"] is None:
                break
        r["slide"] = anchor.get(r["id"]) or anchor.get(root["id"]) or 1
        if r["reply_to"]:
            r["status"] = None  # resolution belongs to the thread, carried by its root
    return rows
