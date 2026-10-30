"""Native .xlsx reader in the deck shape: each worksheet plays the role of a slide.

Values are the cached results Excel saved: formulas are never evaluated, macros and external links never followed.
Number formats are kept per cell, because a reviewer turning 8.5 into 8.5x changes the format, not the value.
Comments: legacy notes plus threaded comments, rebuilt as trees from parentId (file order is not guaranteed).
Excel's "tc={id}" placeholder notes for threads are skipped so nothing counts twice. Persons are read for their
display name only; their userId is an account email and is never read.
"""
import re

from .office import who

XN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
TC = "{http://schemas.microsoft.com/office/spreadsheetml/2018/threadedcomments}"
MAX_CELLS = 5000  # shortcut: a sheet's first 5,000 non-empty cells only; enough for decks' backing tables, not full models
MAX_CHARS = 1_000_000  # one shared string can be reused by every cell; cap the expansion per sheet
_BUILTIN = {1: "0", 2: "0.00", 3: "#,##0", 4: "#,##0.00", 9: "0%", 10: "0.00%", 11: "0.00E+00", 14: "m/d/yyyy",
            37: "#,##0 ;(#,##0)", 38: "#,##0 ;[Red](#,##0)", 39: "#,##0.00;(#,##0.00)", 40: "#,##0.00;[Red](#,##0.00)", 49: "@"}
_ON = lambda v: (v or "").lower() in ("1", "true")


def _text(el):
    """Visible text of a shared string or comment: plain <t> or rich runs <r><t>, never phonetic <rPh>."""
    if el is None:
        return ""
    return "".join(t.text or "" for t in el.iter(XN + "t") if not any(t in rp.iter() for rp in el.iter(XN + "rPh")))


def _formats(zf, wrels):
    st = next((zf.opt(t) for k, t in wrels.values() if k == "styles"), None)
    if st is None:
        return []
    custom = {int(f.get("numFmtId")): f.get("formatCode") for f in st.iter(XN + "numFmt")}
    xfs = st.find(XN + "cellXfs")
    out = []
    for xf in xfs if xfs is not None else []:
        n = int(xf.get("numFmtId") or 0)
        out.append(custom.get(n) or _BUILTIN.get(n) or (f"builtin:{n}" if n else None))
    return out


def _sheet(zf, index, name, part, sst, fmts):
    root = zf.xml(part)
    grid, formats, n, chars = {}, {}, 0, 0
    for c in root.iter(XN + "c"):
        t, v = c.get("t"), c.findtext(XN + "v")
        if t == "s" and v is not None and v.isdigit() and int(v) < len(sst):
            val = sst[int(v)]
        elif t == "inlineStr":
            val = _text(c.find(XN + "is"))
        elif t == "b":
            val = "TRUE" if v == "1" else "FALSE"
        else:
            val = v
        if val in (None, ""):
            continue
        n, chars = n + 1, chars + len(val)
        if n > MAX_CELLS or chars > MAX_CHARS:
            break
        ref = c.get("r") or ""
        m = re.fullmatch(r"([A-Z]+)(\d+)", ref)
        if not m:
            continue
        col = sum((ord(ch) - 64) * 26 ** i for i, ch in enumerate(reversed(m.group(1))))
        grid.setdefault(int(m.group(2)), {})[col] = val
        s = c.get("s")
        if s and s.isdigit() and int(s) < len(fmts) and fmts[int(s)]:
            formats[ref] = fmts[int(s)]
    rows = [[grid[r][k] for k in sorted(grid[r])] for r in sorted(grid)]
    return {"index": index, "title": name, "runs": [], "shapes": [], "tables": [rows] if rows else [], "charts": [],
            "notes": "", "text": "\n".join([name] + [" ".join(r) for r in rows]), "formats": formats}


def _comments(zf, srels, index, persons):
    out = []
    for kind, tgt in srels.values():
        if kind == "comments":
            root = zf.opt(tgt)
            if root is None:
                continue
            authors = [a.text or "" for a in root.iter(XN + "author")]
            for c in root.iter(XN + "comment"):
                a = int(c.get("authorId") or 0)
                name = authors[a] if a < len(authors) else ""
                if name.startswith("tc="):  # placeholder copy of a threaded comment, read below
                    continue
                out.append({"slide": index, "cell": c.get("ref"), "author": who(name) or "", "initials": None, "date": None,
                            "text": _text(c.find(XN + "text")).strip(), "id": None, "reply_to": None, "status": None})
    for kind, tgt in srels.values():
        if kind == "threadedComment":
            root = zf.opt(tgt)
            items = list(root.iter(TC + "threadedComment")) if root is not None else []
            node = lambda t: {"slide": index, "cell": t.get("ref"), "author": persons.get(t.get("personId"), ""),
                              "initials": None, "date": t.get("dT"), "text": (t.findtext(TC + "text") or "").strip(),
                              "id": t.get("id"), "reply_to": t.get("parentId"),
                              "status": None if t.get("parentId") else ("resolved" if _ON(t.get("done")) else "active")}
            ids = {t.get("id") for t in items}
            roots = sorted((t for t in items if not t.get("parentId") or t.get("parentId") not in ids),
                           key=lambda t: t.get("dT") or "")
            for r in roots:
                out.append(node(r))
                out += [node(t) for t in sorted((t for t in items if t.get("parentId") == r.get("id")),
                                                key=lambda t: t.get("dT") or "")]
    return out


def read(zf, path):
    wrels = zf.rels("xl/workbook.xml")
    wb = zf.xml("xl/workbook.xml")
    ss = next((zf.opt(t) for k, t in wrels.values() if k == "sharedStrings"), None)
    sst = [_text(si) for si in ss.iter(XN + "si")] if ss is not None else []
    fmts = _formats(zf, wrels)
    pl = next((zf.opt(t) for k, t in wrels.values() if k == "person"), None)
    persons = {p.get("id"): who(p.get("displayName")) or "" for p in pl.iter(TC + "person")} if pl is not None else {}
    sheets, comments = [], []
    for sh in wb.iter(XN + "sheet"):
        kind, part = wrels.get(sh.get(R + "id"), (None, None))
        if kind != "worksheet":  # chartsheets and dialog sheets hold no cells
            continue
        s = _sheet(zf, len(sheets) + 1, sh.get("name") or "", part, sst, fmts)
        sheets.append(s)
        comments += _comments(zf, zf.rels(part), s["index"], persons)
    return sheets, comments
